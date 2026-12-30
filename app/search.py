"""Live search in the app: any word, about 20 live ads from Meta Ad Library in India. cloudflare/search.js follows the same rules on the website.

20 ads for each search, at most $0.02 for each run, 10 new searches a day. The same word within 24 hours uses the saved result.
Results are kept in projects/searches.json on this Mac, which is not in Git.
"""
import re
import threading
import time
import unicodedata
import urllib.parse
from datetime import date, datetime, timedelta, timezone

import agent
import apify

ADS = 20
PER_DAY = 10
MAX_USD = 0.02
BODY = 1500         # the page shows this much. "Use this ad" adds the full text
DAY = 86400
STUCK = 120
INDIA = timezone(timedelta(hours=5, minutes=30))
FIELDS = "ad_archive_id,is_active,start_date,start_date_formatted,collation_count,page_name,page_id,url,error,snapshot"
ADDRESS = re.compile(r"://|^www\.|(^|[^A-Za-z0-9_])[A-Za-z0-9-]+\.(com|in|org|net|co|io|ai|app|shop|store|me|info|xyz)($|[^A-Za-z0-9_])", re.I)


def clean_word(value):
    """The search word, or "" when we cannot use it."""
    if not isinstance(value, str) or len(value) > 500 or any(unicodedata.category(c) == "Cs" for c in value):
        return ""
    word = unicodedata.normalize("NFKC", value)
    word = "".join(" " if unicodedata.category(c) == "Cc" or c.isspace() else c for c in word if c in "\u200c\u200d" or unicodedata.category(c) != "Cf")
    word = " ".join(word.split())
    return word if 2 <= len(word) <= 80 and any(unicodedata.category(c)[0] in "LN" for c in word) and not ADDRESS.search(word) else ""


def meta_search(word):
    return "https://www.facebook.com/ads/library/?" + urllib.parse.urlencode({
        "active_status": "active", "ad_type": "all", "country": "IN", "media_type": "all", "q": word, "search_type": "keyword_unordered"})


def today():
    return datetime.now(INDIA).date().isoformat()


def read_ads(items, day):
    """Our own copies of the ads, with the full body. The same ad, or the same words from the same brand, is kept once."""
    seen, out = set(), []
    for item in items if isinstance(items, list) else []:
        ad = apify.read_ad(item, INDIA)
        if not ad or not (ad["hook"] or ad["body"]):
            continue
        same = (ad["page_name"], ad["hook"], ad["body"][:BODY])
        if ad["ids"][0] in seen or same in seen:
            continue
        seen |= {ad["ids"][0], same}
        out.append({**ad, "seen_on": day})
    return out[:ADS]


def show(ad):
    """What the page gets. A missing part is None, never a guess."""
    body = ad["body"] if len(ad["body"]) <= BODY else ad["body"][:BODY].rstrip() + "\u2026"
    days = None
    if ad["started"]:
        n = (date.fromisoformat(ad["seen_on"]) - date.fromisoformat(ad["started"])).days
        days = n if n >= 0 else None
    return {"id": ad["ids"][0], "brand": ad["page_name"] or None, "hook": ad["hook"] or None, "body": body or None, "cta": ad["cta"][:200] or None,
            "started": ad["started"] or None, "days": days, "copies": ad["copies"], "link": ad["link"]}


class LiveSearch:
    def __init__(self, path):
        self.path, self.lock = path, threading.Lock()

    def change(self, edit):
        """Read, change and save in one go, so two presses can never both start."""
        with self.lock:
            data = agent.read_json(self.path) if self.path.exists() else {"days": {}, "words": {}}
            now = time.time()
            data["words"] = {k: w for k, w in data["words"].items() if w["made"] > now - DAY and not (w["state"] == "starting" and w["made"] <= now - STUCK)}
            data["days"] = {d: n for d, n in data["days"].items() if d == today()}
            result = edit(data)
            self.path.parent.mkdir(exist_ok=True)
            agent.write_json(self.path, data)
            return result

    def ready(self):
        used = self.change(lambda d: d["days"].get(today(), 0))
        return {"state": "ready" if apify.token() else "off", "left": max(0, PER_DAY - used)}

    @staticmethod
    def answer(row):
        if row["state"] == "done":
            return {"state": "done", "made": int(row["made"] * 1000), "count": len(row["ads"]), "ads": [show(a) for a in row["ads"]]}
        return {"state": "failed", "why": row["why"]} if row["state"] == "failed" else {"state": "running"}

    def settle(self, key, claim, refund=False, **values):
        def edit(data):
            if data["words"].get(key, {}).get("made") == claim:
                data["words"][key].update(values)
                if refund and data["days"].get(today()):
                    data["days"][today()] -= 1
        self.change(edit)
        return self.answer({"why": "", **values})

    def start(self, text):
        word = clean_word(text)
        if not word:
            return {"state": "bad"}
        if not apify.token():
            return {"state": "off"}
        key, claim = word.lower(), time.time()

        def take(data):
            row, used = data["words"].get(key), data["days"].get(today(), 0)
            if row and row["state"] != "failed":
                return row, used
            if used >= PER_DAY:
                return None, used
            data["words"][key] = {"made": claim, "state": "starting", "run": "", "ads": [], "why": ""}
            data["days"][today()] = used + 1
            return "mine", used + 1
        row, used = self.change(take)
        left = {"left": max(0, PER_DAY - used)}
        if row is None:
            return {"state": "limit", **left}
        if row != "mine":
            return {**self.answer(row), **left}
        wanted = {"urls": [{"url": meta_search(word)}], "count": ADS, "limitPerSource": ADS, "scrapeAdDetails": False,
                  "scrapePageAds.activeStatus": "active", "scrapePageAds.countryCode": "IN"}
        try:
            run = apify.call(f"/acts/{apify.ACTOR}/runs?maxTotalChargeUsd={MAX_USD}&timeout=300", wanted)["data"]["id"]
        except apify.Unsure as e:       # we cannot tell if it started, so it counts
            return self.settle(key, claim, state="failed", why=str(e))
        except agent.AgentError as e:   # a clear no costs nothing, so it does not count
            return self.settle(key, claim, refund=True, state="failed", why=str(e))
        return {**self.settle(key, claim, state="running", run=run), **left}

    def look(self, text):
        """Never starts anything. Reading a finished run costs nothing."""
        word = clean_word(text)
        if not word:
            return {"state": "bad"}
        key = word.lower()
        row = self.change(lambda d: d["words"].get(key))
        if row is None:
            return {"state": "none"}
        if row["state"] != "running":
            return self.answer(row)
        try:
            run = apify.call(f"/actor-runs/{row['run']}")["data"]
            if run["status"] not in apify.DONE:
                return self.answer(row)
            ads = read_ads(apify.call(f"/datasets/{run['defaultDatasetId']}/items?clean=1&limit=30&fields={FIELDS}"), today())
        except apify.Unsure:
            return self.answer(row)     # the page asks again
        except agent.AgentError as e:
            return self.answer(row) if "busy" in str(e) else self.settle(key, row["made"], state="failed", why=str(e))
        if not ads and run["status"] != "SUCCEEDED":
            return self.settle(key, row["made"], state="failed", why="Apify could not finish this search.")
        return self.settle(key, row["made"], state="done", ads=ads, made=row["made"])

    def ad(self, text, number):
        """One saved result with its full text, for "Use this ad"."""
        row = self.change(lambda d: d["words"].get(clean_word(text).lower()))
        found = next((a for a in (row or {}).get("ads", []) if a["ids"][0] == str(number)), None)
        if found is None:
            raise ValueError("This result is not saved any more. Search again.")
        return found
