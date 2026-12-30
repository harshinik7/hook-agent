"""Get a brand's live ads from Meta Ad Library, through one Apify Actor. Used by studio.py and search.py.

Docs read on 2026-12-29: https://apify.com/curious_coder/facebook-ads-library-scraper
The token is read from the APIFY_TOKEN environment variable each time. It is never saved, printed or put in an error message.
"""
import json
import math
import os
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone

from agent import AgentError

API = "https://api.apify.com/v2"
ACTOR = "curious_coder~facebook-ads-library-scraper"
LIBRARY = "https://www.facebook.com/ads/library/?id="
MAX_USD = 0.25      # for one run
PER_BRAND = 15
PER_CLIENT = 100
WAIT_SECONDS = 300  # how long to wait for one run before giving the page back
DONE = ("SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT")


class Unsure(AgentError):
    """The connection broke, so we cannot tell if Apify got the request."""


def token():
    return os.environ.get("APIFY_TOKEN", "").strip()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):  # a redirect could carry the token to another website
        return None


def secure():
    context = ssl.create_default_context()
    if not context.cert_store_stats()["x509_ca"] and os.path.exists("/etc/ssl/cert.pem"):
        context.load_verify_locations("/etc/ssl/cert.pem")  # Python from python.org comes without certificates on a Mac
    return context


def call(path, body=None, private=True):
    """One request to Apify. Errors are our own words, so nothing secret can leak into them."""
    headers = {"Content-Type": "application/json"}
    if private:
        if not re.fullmatch(r"[\w-]{10,200}", token()):
            raise AgentError("The Apify token is missing or looks wrong. Set APIFY_TOKEN, then start the app again.")
        headers["Authorization"] = f"Bearer {token()}"
    request = urllib.request.Request(API + path, None if body is None else json.dumps(body).encode(), headers)
    opener = urllib.request.build_opener(NoRedirect, urllib.request.HTTPSHandler(context=secure()))
    try:
        with opener.open(request, timeout=90) as reply:
            return json.loads(reply.read())
    except urllib.error.HTTPError as e:
        code = e.code
        e.close()
        if code == 401:
            raise AgentError("Apify did not accept the token. Check APIFY_TOKEN, then start the app again.") from None
        if code == 402:
            raise AgentError("Your Apify account has no credit left, or it reached its limit.") from None
        if code == 403:
            raise AgentError("This Apify token is not allowed to run the ad tool.") from None
        if code == 429:
            raise AgentError("Apify is busy. Wait a minute, then try again.") from None
        if code >= 500 and body is not None:
            raise Unsure("Apify had a problem. Try again.") from None
        raise AgentError(f"Apify could not do this (error {code}).") from None
    except (OSError, ValueError):
        raise Unsure("Could not reach Apify. Check your internet, then try again.") from None


# ---------- cost ----------

def price():
    """The Actor's price today, from Apify's public page. No token needed."""
    try:
        now = datetime.now(timezone.utc).isoformat()
        infos = [p for p in call(f"/acts/{ACTOR}", private=False)["data"]["pricingInfos"] if p["startedAt"] <= now]
        latest = max(infos, key=lambda p: p["startedAt"])
        events = latest["pricingPerEvent"]["actorChargeEvents"]
        ad = events["apify-default-dataset-item"]["eventPriceUsd"]
        start = sum(e["eventPriceUsd"] for name, e in events.items() if name != "apify-default-dataset-item")
        if latest["pricingModel"] != "PAY_PER_EVENT" or not ad > 0 or start < 0:
            raise ValueError
        return {"ad": float(ad), "start": float(start)}
    except (KeyError, TypeError, ValueError):
        raise AgentError("Could not read today's price from Apify, so nothing was started.") from None


def plan(brands, cost, room=PER_CLIENT):
    """How many ads to ask for, and the most it can cost."""
    each = min(PER_BRAND, room // len(brands)) if brands else 0
    if not each:
        raise AgentError("There are no brands to look up.")
    ads = each * len(brands)
    usd = math.ceil((cost["start"] + ads * cost["ad"]) * 100 - 1e-9) / 100
    if usd > MAX_USD:
        raise AgentError(f"This would cost up to ${usd:.2f}. The limit is ${MAX_USD:.2f}, so nothing was started. Remove some brands.")
    return {"brands": len(brands), "each": each, "ads": ads, "usd": usd}


# ---------- where to look ----------

def library_search(name):
    """The Meta Ad Library page a person can open to see this brand's live ads in India."""
    return "https://www.facebook.com/ads/library/?" + urllib.parse.urlencode({
        "active_status": "active", "ad_type": "all", "country": "IN", "media_type": "all",
        "q": f'"{name}"', "search_type": "keyword_exact_phrase"})


def library_page(page_id):
    return "https://www.facebook.com/ads/library/?" + urllib.parse.urlencode({
        "active_status": "active", "ad_type": "all", "country": "IN", "media_type": "all", "view_all_page_id": page_id})


def source_for(brand):
    """The exact page if we know it, else a search for the name."""
    if brand.get("page_id"):
        return library_page(brand["page_id"])
    return brand.get("page") or library_search(brand["name"])


def clean_page(link):
    """A Facebook page link in one form, or "" when it is not one."""
    parts = urllib.parse.urlsplit(str(link).strip())
    host = (parts.hostname or "").lower()
    path = parts.path.strip("/")
    if parts.scheme not in ("http", "https") or not (host == "facebook.com" or host.endswith(".facebook.com")):
        return ""
    if path == "profile.php":
        found = urllib.parse.parse_qs(parts.query).get("id", [""])[0]
        return f"https://www.facebook.com/profile.php?id={found}" if found.isdigit() else ""
    first = path.split("/")[0]
    if first in ("p", "people", "pages") and re.fullmatch(r"[\w.%/-]+", path):
        return f"https://www.facebook.com/{path}"
    if not re.fullmatch(r"[\w.-]{2,100}", first) or first.lower() in (
            "ads", "groups", "watch", "reel", "events", "share", "sharer", "login", "photo", "story.php", "permalink.php", "hashtag", "marketplace"):
        return ""
    return f"https://www.facebook.com/{first}"


# ---------- one run ----------

def start(brands, planned):
    wanted = {"urls": [{"url": source_for(b)} for b in brands], "count": planned["ads"], "limitPerSource": planned["each"],
              "scrapeAdDetails": False, "scrapePageAds.period": "", "scrapePageAds.activeStatus": "active",
              "scrapePageAds.sortBy": "impressions_desc", "scrapePageAds.countryCode": "IN"}
    # Apify itself stops charging at this amount, even if the Actor finds more ads than we asked for.
    cap = urllib.parse.urlencode({"maxTotalChargeUsd": f"{planned['usd']:.2f}", "timeout": 600})
    return call(f"/acts/{ACTOR}/runs?{cap}", wanted)["data"]["id"]


def started_after(moment):
    """Look for a run we may have started just before the connection broke."""
    for run in call(f"/acts/{ACTOR}/runs?desc=1&limit=5")["data"]["items"]:
        when = datetime.fromisoformat(run["startedAt"].replace("Z", "+00:00")).timestamp()
        if when >= moment - 5:
            return run["id"]
    return ""


def collect(run_id):
    """Wait for the run, then read its ads. Safe to call again: reading costs nothing more."""
    if not re.fullmatch(r"\w+", str(run_id)):
        raise AgentError("The saved Apify run is damaged.")
    until = time.monotonic() + WAIT_SECONDS
    while True:
        run = call(f"/actor-runs/{run_id}?waitForFinish=20")["data"]
        if run["status"] in DONE:
            break
        if time.monotonic() > until:
            raise AgentError("Apify is still working. Press Get ads again in a minute. You will not pay twice.")
        time.sleep(1)
    items = call(f"/datasets/{run['defaultDatasetId']}/items?clean=1&limit=500")
    return run["status"], items if isinstance(items, list) else []


# ---------- read one ad ----------

def words(value):
    """Text from Meta, or "" when there is none. Unfilled product templates count as none."""
    if isinstance(value, dict):
        value = value.get("text")
    value = value.strip() if isinstance(value, str) else ""
    return "" if "{{" in value else value


def split_text(text):
    """The first line is the hook. The rest is the body."""
    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line]
    if not lines:
        return "", ""
    hook, rest = lines[0], lines[1:]
    if len(hook) > 160:  # one long paragraph: take its first sentence
        cut = re.search(r"[.!?।]\s", hook)
        if cut:
            hook, rest = hook[:cut.end()].strip(), [hook[cut.end():].strip()] + rest
    return hook, "\n".join(rest)


def read_ad(item, zone=None):
    """Our own short copy of one Apify item, or None if it is not a live ad. Missing parts stay empty."""
    if not isinstance(item, dict) or item.get("error") or item.get("is_active") is False:
        return None
    number = str(item.get("ad_archive_id") or "")
    if not number.isdigit():
        return None
    shot = item.get("snapshot") if isinstance(item.get("snapshot"), dict) else {}
    cards = [c for c in shot.get("cards") or [] if isinstance(c, dict)]
    first = lambda key: words(shot.get(key)) or next((words(c.get(key)) for c in cards if words(c.get(key))), "")
    hook, body = split_text(first("body"))
    if not hook:
        hook = first("title")
    stamp, copies = item.get("start_date"), item.get("collation_count")
    started = ""
    if isinstance(stamp, (int, float)) and not isinstance(stamp, bool) and stamp > 0:
        started = datetime.fromtimestamp(stamp, zone).date().isoformat()
    elif re.match(r"\d{4}-\d\d-\d\d", str(item.get("start_date_formatted") or "")):
        started = item["start_date_formatted"][:10]
    return {"ids": [number], "hook": hook[:500], "body": body, "cta": first("cta_text"), "started": started,
            "copies": copies if isinstance(copies, int) and not isinstance(copies, bool) and copies > 0 else None,
            "link": LIBRARY + number, "group": str(item.get("collation_id") or ""), "from": "apify", "seen_on": date.today().isoformat(),
            "page_name": words(item.get("page_name")) or words(shot.get("page_name")), "page_id": str(item.get("page_id") or ""),
            "page_link": clean_page(shot.get("page_profile_uri") or ""), "source": str(item.get("url") or "")}


# ---------- the right brand ----------

EXTRA = {"official", "india", "in", "com", "co", "pvt", "private", "ltd", "limited", "llp", "inc", "the"}


def plain(name):
    """A name without spaces, marks and words like "Official" or "Pvt Ltd"."""
    found = re.findall(r"\w+", str(name).lower())
    return "".join(w for w in found if w not in EXTRA) or "".join(found)


def belongs(ad, brand):
    """"yes" for the brand's own page, "maybe" for a similar name, "no" for anyone else."""
    if ad["page_id"] and ad["page_id"] == brand.get("page_id"):
        return "yes"
    if brand.get("page") and brand["page"].lower() in (ad["page_link"].lower(), clean_page(ad["source"]).lower()):
        return "yes"
    if brand.get("page_id"):  # we know the exact page, so a different page is a different company
        return "no"
    page = plain(ad["page_name"])
    if page and page in {plain(n) for n in [brand["name"], *brand.get("pages", [])]}:
        return "yes"
    return "maybe" if plain(brand["name"]) in page else "no"


def merge(ads):
    """Remove duplicates: the same ad twice, or the same words from the same brand."""
    kept, by_id, by_text = [], {}, {}
    for ad in ads:
        text = (ad["brand"], " ".join(f"{ad['hook']} {ad['body']}".lower().split())) if ad["hook"] else None
        same = next((by_id[i] for i in ad["ids"] if i in by_id), None) or by_text.get(text)
        if same is None:
            same = {**ad, "ids": list(ad["ids"]), "groups": {ad.get("group") or f"ad {ad['ids']}": ad["copies"]}}
            kept.append(same)
        elif not set(ad["ids"]) <= set(same["ids"]):
            group = ad.get("group") or f"ad {ad['ids']}"
            # Ads in one Meta group all report the size of the whole group, so a group is counted once.
            same["groups"][group] = max(filter(None, (same["groups"].get(group), ad["copies"])), default=None)
            same["ids"] += [i for i in ad["ids"] if i not in same["ids"]]
            if ad["started"] and (not same["started"] or ad["started"] < same["started"]):
                same["started"], same["link"] = ad["started"], ad["link"] or same["link"]
        for i in same["ids"]:
            by_id[i] = same
        if text:
            by_text[text] = same
    for ad in kept:
        ad["copies"] = sum(filter(None, ad.pop("groups").values())) or None
        ad.pop("group", None)
    return kept


def sort_out(items, brands):
    """Give each ad to its brand. Similar names are kept apart, for a person to decide."""
    own, unsure = [], []
    for ad in filter(None, map(read_ad, items)):
        if not (ad["hook"] or ad["body"]):
            continue
        answers = {b["name"]: belongs(ad, b) for b in brands}
        name = next((n for n, a in answers.items() if a == "yes"), None)
        if name:
            own.append({**ad, "brand": name})
        else:
            name = next((n for n, a in answers.items() if a == "maybe"), None)
            if name:
                unsure.append({**ad, "brand": name})
    result = []
    for b in brands:
        result += order(merge([a for a in own if a["brand"] == b["name"]]))[:PER_BRAND]
    return result[:PER_CLIENT], merge(unsure)[:PER_CLIENT]


# ---------- order ----------

def days(ad):
    """Days from its start to the day we saw it, or None when the start date is missing."""
    try:
        return max(0, (date.fromisoformat(ad["seen_on"]) - date.fromisoformat(ad["started"])).days)
    except (ValueError, KeyError, TypeError):
        return None


def order(ads):
    """Longest running or most copies first. The same weights as pick_ads.py."""
    return sorted(ads, key=lambda a: -(min(days(a) or 0, 90) / 90 + min(a.get("copies") or 1, 10) / 10))
