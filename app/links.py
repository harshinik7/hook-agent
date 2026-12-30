"""Private client links. The app talks to the Cloudflare database through Wrangler, with your own Cloudflare login.

  python3 agent.py setup   makes the database (once)
  python3 agent.py live    puts the page and the links online
"""
import copy
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import agent
from agent import AgentError

WRANGLER = "wrangler@4.177.0"
DATABASE = "hook-agent-links"
CONFIG = agent.ROOT / "wrangler.jsonc"
SCHEMA = agent.ROOT / "cloudflare" / "schema.sql"
DAYS = 30
WORDS = ("hook", "body", "cta")
SETUP_STEPS = [["Stop the app. In its Terminal window, press Control and C.", ""],
               ["Make the database. You do this once.", "python3 agent.py setup"],
               ["Put the page online.", "python3 agent.py live"],
               ["Start the app again.", "python3 agent.py"]]


# ---------- Wrangler ----------

def local():
    """A folder for a database on this Mac only, used for tests. Empty means the real one."""
    return os.environ.get("HOOK_LINKS_LOCAL", "")


def wrangler(*args, show=False, more_env=None):
    npx = shutil.which("npx")
    if not npx:
        raise AgentError("Node.js is missing. Install it from nodejs.org, then try again.")
    env = {k: v for k, v in os.environ.items() if k not in ("APIFY_TOKEN", "ANTHROPIC_API_KEY")} | (more_env or {})
    try:
        r = subprocess.run([npx, "--yes", WRANGLER, *args], cwd=agent.ROOT, env=env, timeout=None if show else 90,
                           **({} if show else {"stdin": subprocess.DEVNULL, "capture_output": True, "text": True, "encoding": "utf-8", "errors": "replace"}))
    except subprocess.TimeoutExpired:
        raise AgentError("Cloudflare took too long to answer. Try again.")
    if r.returncode:
        said = "" if show else (r.stdout or "") + (r.stderr or "")
        if re.search(r"not (logged in|authenticated)|wrangler login|CLOUDFLARE_API_TOKEN|Authentication error", said, re.I):
            raise AgentError(f"Log in to Cloudflare first. In Terminal, run: npx {WRANGLER} login")
        if "no such table" in said:
            raise AgentError("The database is not ready. In Terminal, run: python3 agent.py setup")
        raise AgentError("Cloudflare did not answer. Check your internet, then try again.")
    return "" if show else r.stdout


def sql(*commands):
    """Run commands and give back the rows of each one."""
    where = ["--local", "--persist-to", local()] if local() else ["--remote"]
    out = wrangler("d1", "execute", DATABASE, *where, "--yes", "--json", "--command", ";\n".join(commands) + ";")
    try:
        return [r["results"] for r in json.loads(out[out.index("["):])]
    except (ValueError, KeyError, TypeError):
        raise AgentError("Cloudflare sent an answer we could not read. Try again.")


def text(value):
    """Any text as safe SQL. It becomes only the characters 0-9 and A-F, so it can never be read as a command."""
    return f"CAST(X'{str(value).encode('utf-8', 'replace').hex()}' AS TEXT)"


# ---------- set up and go live ----------

def site_file():
    import studio
    return studio.PROJECTS / "site.json"


def site():
    """The web address of the page, or an empty string before it is online."""
    if local():
        return os.environ.get("HOOK_LINKS_SITE", "http://127.0.0.1:8787")
    if '"database_id": "not-made-yet"' in CONFIG.read_text(encoding="utf-8") or not site_file().exists():
        return ""
    return str(agent.read_json(site_file()).get("site") or "")


def setup():
    found = json.loads((lambda out: out[out.index("["):])(wrangler("d1", "list", "--json")))
    mine = next((d for d in found if d.get("name") == DATABASE), None)
    if not mine:
        print("Making the database on Cloudflare...", flush=True)
        wrangler("d1", "create", DATABASE, "--location", "apac")
        found = json.loads((lambda out: out[out.index("["):])(wrangler("d1", "list", "--json")))
        mine = next((d for d in found if d.get("name") == DATABASE), None)
    if not mine or not re.fullmatch(r"[0-9a-f-]{36}", str(mine.get("uuid"))):
        raise AgentError("Cloudflare did not make the database. Try again.")
    before = CONFIG.read_text(encoding="utf-8")
    after, n = re.subn(r'"database_id": "[^"]*"', f'"database_id": "{mine["uuid"]}"', before)
    if n != 1:
        raise AgentError("wrangler.jsonc looks different than expected. Nothing was changed in it.")
    if after != before:
        agent.write_text(CONFIG, after)
    tables()
    print("The database is ready. Next: python3 agent.py live")


def tables():
    lines = [l for l in SCHEMA.read_text(encoding="utf-8").splitlines() if not l.startswith("--")]
    sql(*[c.strip() for c in "\n".join(lines).split(";") if c.strip()])


def live():
    if '"database_id": "not-made-yet"' in CONFIG.read_text(encoding="utf-8"):
        raise AgentError("Make the database first: python3 agent.py setup")
    tables()  # adds what is new. It never removes or changes a saved link
    with tempfile.TemporaryDirectory() as folder:
        report = Path(folder) / "report"
        wrangler("deploy", show=True, more_env={"WRANGLER_OUTPUT_FILE_PATH": str(report)})
        targets = [t for l in report.read_text(encoding="utf-8").splitlines() if l.strip() for t in (json.loads(l).get("targets") or [])]
    url = next((m[0] for t in targets if (m := re.match(r"https://[a-z0-9.-]+\.workers\.dev", str(t)))), "")
    if not url:
        raise AgentError("The page is online, but we could not read its address. Run it again.")
    site_file().parent.mkdir(exist_ok=True)
    agent.write_json(site_file(), {"site": url})
    print(f'\nYour page is online: {url}\nThe API: {url}/api\nMCP: claude mcp add --transport http hook-agent {url}/mcp\nNow you can use "Share with client" in the app.')


def live_search(word=""):
    """The on/off switch of live search on the website. It works at once, without going online again."""
    if word not in ("", "on", "off"):
        raise AgentError("Type on or off, like this: python3 agent.py live-search off")
    if word:
        sql(f"INSERT INTO settings (name, value) VALUES ('live-search', '{word}') ON CONFLICT(name) DO UPDATE SET value = excluded.value")
    value, days, bad = sql("SELECT value FROM settings WHERE name = 'live-search'", "SELECT day, used FROM search_days ORDER BY day DESC LIMIT 1",
                           "SELECT run FROM searches WHERE state = 'failed' ORDER BY made DESC LIMIT 1")
    print(f"Live search on the website is {value[0]['value'] if value else 'off'}.")
    if days:
        print(f"New searches on {days[0]['day']}: {days[0]['used']} of 10.")
    if bad:
        print(f"The last problem: {bad[0]['run']}. Error 401 or 403 means the token is wrong. Error 402 means no Apify credit.")


# ---------- one client's link ----------

def share(state):
    """Exactly what a client link shows: every ad you did not say No to."""
    return [{"id": a["id"], **{k: a[k] for k in WORDS}} for a in state["written"] if a["status"] != "no" and a["body"] and a["cta"]]


def fingerprint(code):
    return hashlib.sha256(code.encode()).hexdigest()


def make(code, ads, expires, known):
    """known: the numbers, days and names of the offer, for the fact check. They stay in the database and the link never shows them."""
    link = text(fingerprint(code))
    rows = [f"INSERT INTO ads (link, id, hook, body, cta, art) VALUES ({link}, {int(a['id'])}, {', '.join(text(a[k]) for k in WORDS)}, '')" for a in ads]
    sql(f"DELETE FROM links WHERE link = {link}", f"DELETE FROM ads WHERE link = {link}", f"DELETE FROM facts WHERE link = {link}", *rows,
        f"INSERT INTO facts (link, facts) VALUES ({link}, {text(json.dumps(known))})",
        f"INSERT INTO links (link, expires) SELECT {link}, {int(expires)} WHERE (SELECT count(*) FROM ads WHERE link = {link}) = {len(ads)}")  # last, so a half-made link never opens
    if len(sql(f"SELECT 1 FROM links WHERE link = {link}")[0]) != 1:
        raise AgentError("The link was not made. Try again.")


def turn(code, off):
    sql(f"UPDATE links SET off = {1 if off else 0} WHERE link = {text(fingerprint(code))}")


def delete(code):
    link = text(fingerprint(code))
    sql(f"DELETE FROM links WHERE link = {link}", f"DELETE FROM ads WHERE link = {link}", f"DELETE FROM facts WHERE link = {link}")


def look(code):
    """What the client has chosen so far."""
    link = text(fingerprint(code))
    top, ads = sql(f"SELECT top FROM links WHERE link = {link}", f"SELECT id, hook, body, cta, status FROM ads WHERE link = {link} ORDER BY id")
    if not top:
        raise AgentError("This link is not in the database any more.")
    return {"ads": {str(a["id"]): {k: str(a[k]) for k in (*WORDS, "status")} for a in ads}, "top": json.loads(top[0]["top"])}


# ---------- bringing their choices in ----------

def new_code():
    return secrets.token_urlsafe(24)  # 32 characters, 192 random bits


def mine_now(ad):
    return {k: ad[k] for k in (*WORDS, "status")}


def start_link(state, code, ads, made, expires):
    by_id = {a["id"]: a for a in state["written"]}
    return {"code": code, "made": made, "expires": expires, "off": False, "ready": False, "looked": 0, "theirs": None, "both": [],
            # what each side looked like the last time they were the same
            "base": {str(a["id"]): {"theirs": {**{k: a[k] for k in WORDS}, "status": "waiting"}, "mine": mine_now(by_id[a["id"]])} for a in ads},
            "top_base": {"theirs": [], "mine": copy.deepcopy(state["top"])}}


def settle(state, copied):
    """Bring in what only the client changed. What you both changed waits for you."""
    link = state["link"]
    theirs, both = link["theirs"], []
    if not theirs:
        return
    for ad in state["written"]:
        base, new = link["base"].get(str(ad["id"])), theirs["ads"].get(str(ad["id"]))
        if not base or not new or new == base["theirs"]:
            continue
        me = mine_now(ad)
        if new != me and me != base["mine"]:
            both.append(ad["id"])
            continue
        if new != me:
            take(state, ad, new, copied)
        link["base"][str(ad["id"])] = {"theirs": new, "mine": mine_now(ad)}
    link["both"] = both
    yes = {a["id"] for a in state["written"] if a["status"] == "yes"}
    new, base = theirs["top"], link["top_base"]
    link["top_both"] = False
    if new != base["theirs"] and not both:
        good = [t for t in new if t["id"] in yes]
        now, before = ([t for t in top if t["id"] in yes] for top in (state["top"], base["mine"]))
        # a top 3 you wrote yourself is never replaced without asking
        if now and now != good and (now != before or state["top_by"] == "you"):
            link["top_both"] = True
        else:
            state["top"], state["top_by"] = good, "client"
            link["top_base"] = {"theirs": new, "mine": copy.deepcopy(good)}
    state["top"] = [t for t in state["top"] if t["id"] in yes]


def take(state, ad, new, copied):
    state["undo"] = (state["undo"] + [copy.deepcopy(ad)])[-100:]
    ad["hook_ok"] = ad["hook_ok"] and ad["hook"] == new["hook"]
    ad.update(new)
    ad.pop("draft", None)
    if ad["status"] == "yes" and copied(ad):
        ad["status"] = "waiting"  # too close to a real ad: you must look first


def keep(state, which, whose, copied):
    """You both changed it, and you chose one."""
    link = state["link"]
    if whose not in ("mine", "theirs") or not link["theirs"]:
        raise ValueError("Pick one of the two.")
    if which == "top":
        if not link.get("top_both"):
            raise ValueError("There is nothing to choose here any more.")
        new = link["theirs"]["top"]
        if whose == "theirs":
            state["top"] = [t for t in new if any(a["id"] == t["id"] and a["status"] == "yes" for a in state["written"])]
            state["top_by"] = "client"
        link["top_base"] = {"theirs": new, "mine": copy.deepcopy(state["top"])}
    else:
        ad = next((a for a in state["written"] if a["id"] == which), None)
        if ad is None or which not in link["both"]:
            raise ValueError("There is nothing to choose here any more.")
        new = link["theirs"]["ads"][str(which)]
        if whose == "theirs":
            take(state, ad, new, copied)
        link["base"][str(which)] = {"theirs": new, "mine": mine_now(ad)}
    settle(state, copied)


def view(state):
    """The parts the page needs."""
    link, ready = state.get("link"), site()
    out = {"online": bool(ready), "steps": [] if ready else SETUP_STEPS, "share": share(state), "days": DAYS}
    if link and link["ready"]:
        theirs = link["theirs"]
        out |= {"url": f"{ready or link.get('site', '')}/c/{link['code']}", "expires": link["expires"], "off": link["off"], "expired": link["expires"] <= time.time() * 1000,
                "looked": link["looked"], "chosen": sum(a["status"] != "waiting" for a in theirs["ads"].values()) if theirs else 0, "of": len(link["base"]),
                "both": [{"id": i, "mine": mine_now(next(a for a in state["written"] if a["id"] == i)), "theirs": theirs["ads"][str(i)]} for i in link["both"]],
                "top_both": {"mine": state["top"], "theirs": theirs["top"]} if link.get("top_both") else None}
    return out
