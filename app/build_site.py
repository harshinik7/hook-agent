"""Build the public example, AI at Work, and the ads of Speak Up at Work for the API and MCP. Only what a person said Yes to goes in.

  python3 agent.py build
"""
import json
import re

import agent
import apify
import studio

SITE_DATA = studio.SITE / "data.json"
FILES = agent.ROOT / "example"
COACH_SITE = agent.ROOT / "cloudflare" / "speak_up.json"   # only for the API and MCP. The website shows AI at Work
SAVED_LIST = agent.ROOT / "cloudflare" / "saved_ads.json"
D2C_ADS = agent.DATA / "d2c_ads.json"
COACH_ADS, COACH_HOOKS = agent.DATA / "speak_up_ads.json", agent.ROOT / "output" / "new_hooks.json"   # "build" only reads these two
INVENTED = "The coach and the students are invented. Please do not run these ads."
STARTS = {"story": "Tell a short story", "number_statement": "Start with a number", "empathy_statement": "Show that you understand", "timely_question": "Ask about this time of year", "curiosity_statement": "Leave one thing open",
          "callout": "Call out one person", "pain_question": "Ask about the problem", "what_if": "Ask \"what if\""}


def current():
    """The example with the choices made on this Mac, or the saved one in a fresh copy."""
    path = studio.PROJECTS / studio.EXAMPLE / "project.json"
    return studio.Client(studio.EXAMPLE).state() if path.exists() else studio.saved_example()


def public_data(state=None):
    """The research comes from our saved files, never from a live pull. The ads and the top 3 come from the choices made on this Mac."""
    seed = studio.example_state()
    if state is None:
        state = current()
    seed_ideas = {a["id"]: a["idea"] for a in seed["written"]}
    ads = []
    for ad in state["written"]:
        if ad["status"] == "no" or not (ad["status"] == "yes" or ad["hook_ok"]):
            continue
        full = ad["status"] == "yes"  # a body and a CTA need their own Yes
        ads.append({"id": ad["id"], "hook": ad["hook"], "body": ad["body"] if full else "", "cta": ad["cta"] if full else "",
                    "move": ad["move"], "idea": ad.get("idea", seed_ideas.get(ad["id"])), "status": "waiting"})
    if len(ads) < 3:
        raise agent.AgentError("Say Yes to at least 3 ads in the app first.")
    view = studio.public_view(seed)
    view["written"] = ads
    view = studio.explain(view)
    return {**{k: view[k] for k in ("offer", "field", "brands", "ads", "learned", "patterns", "ideas", "written", "sources")},
            # the top 3 a person saved, shown in the closed part of the Top 3 step
            "top": [t for t in state["top"] if any(a["id"] == t["id"] and a["body"] for a in ads)] if len(state["top"]) == 3 else []}


def coach_data():
    """Speak Up at Work: the approved ads, the saved top 3 and the real ads each hook learned from. It stops if anything approved is missing."""
    saved, chosen, pulled = agent.read_json(COACH_ADS), agent.read_json(COACH_HOOKS), agent.read_json(agent.DATA / "hooks.json")
    hooks = {h["id"]: h for h in chosen["hooks"] if h["status"] == "approved"}
    ads = {a["id"]: a for a in saved["written"] if a["status"] == "approved" and a["body"] and a["cta"]}
    if {i: h["text"] for i, h in hooks.items()} != {i: a["hook"] for i, a in ads.items()}:
        raise agent.AgentError("Speak Up at Work: every approved hook needs its own approved ad, with the same words. Nothing was changed. Check data/speak_up_ads.json.")
    if len(chosen["top"]) != 3 or not all(t["id"] in ads and t["why"].strip() for t in chosen["top"]):
        raise agent.AgentError("Speak Up at Work: the top 3 or a reason is missing in output/new_hooks.json. Nothing was changed.")
    real, patterns = {h["id"]: h for h in pulled["hooks"]}, []
    notes, everyone = agent.read_json(studio.NOTES)["speak-up"], agent.load_hooks()
    labels = agent.load_labels(everyone)
    found = agent.find_patterns(everyone, labels)
    rows, few, rest = {r["name"]: r for r in found["rows"]}, found["strong_total"], found["other_total"]
    for n in agent.read_json(agent.DATA / "insights.json"):
        more = notes["patterns"].get(n["title"])
        if not more:
            raise agent.AgentError(f"Speak Up at Work: data/pattern_notes.json has nothing about \"{n['title']}\". Nothing was changed.")
        row = rows[more["row"]]
        patterns.append({"title": n["title"], "text": n["finding"], "tip": n["use"], "ids": list(dict.fromkeys([more["example"], more["second"], *n["examples"]])),
                         "count": row["strong"] + row["other"], **{k: v for k, v in more.items() if k != "row"}})
    learned = [re.sub(r"\{(.+?)\}", lambda m: f"{rows[m[1]]['strong']} of {few} strong ads and {rows[m[1]]['other']} of {rest}", t) for t in notes["learned"]]
    source = {int(i): ids for i, ids in notes["sources"].items()}   # checked by a person. "based_on" in output/ is what Claude noted at the start
    if set(source) != set(hooks):
        raise agent.AgentError("Speak Up at Work: every hook needs a line in \"sources\" in data/pattern_notes.json. Nothing was changed.")
    used = {i for ids in source.values() for i in ids} | {i for p in patterns for i in p["ids"]}
    seen = [{"key": i, "brand": real[i]["advertiser"], "hook": real[i]["hook"], "started": real[i]["start_date"], "seen_on": pulled["collected_on"], "copies": real[i]["live_ads"], "link": real[i]["ad_url"]} for i in sorted(used)]
    return {"note": INVENTED, "compared": f"We compared {few} strong ads with {rest} others. \"Strong\" only means {agent.STRONG_DAYS} or more days running, or {agent.STRONG_LIVE} or more live copies. The ads are from many different fields. This is a clue, not proof.",
            "total": few + rest, "learned": learned,
            "offer": {k: saved["offer"].get(k, "") for k in studio.OFFER_KEYS}, "field": "Spoken English coaching for work",
            "brands": [{"name": b, "about": ", ".join(sorted({h["niche"] for i, h in real.items() if i in used and h["advertiser"] == b}))} for b in dict.fromkeys(a["brand"] for a in apify.order(seen))],
            "ads": [{"key": a["key"], "brand": a["brand"], "hook": a["hook"], "days": apify.days(a), "copies": a["copies"], "link": a["link"], "labels": studio.filled({**labels[a["key"]], "who": labels[a["key"]]["target"]})} for a in apify.order(seen)],
            "patterns": patterns, "ideas": [],
            "written": [{**{k: ads[i][k] for k in ("id", "hook", "body", "cta")}, "move": STARTS[h["opener"]], "from": source[i], "status": "waiting"} for i, h in hooks.items()],
            "top": [{"id": t["id"], "why": t["why"]} for t in chosen["top"]]}


def ad_list():
    """All saved real ads, for the API and MCP. A missing part is None, never a guess. Full bodies are never in it."""
    known, rows = studio.education_labels(), []
    seen = lambda words: None if not words or words.lower() == "not seen" else words
    for a in agent.read_json(studio.RIVAL_ADS):
        first = min(a["ads"], key=lambda x: x["started"])
        rows.append({"id": a["id"], "kind": "education", "brand": a["brand"], "field": "education", "language": a["language"], "hook": a["hook"], "summary": seen(a["body_summary"]),
                     "cta": seen(a["cta_text"]) or seen(a["cta_button"]), "labels": known[a["id"]], "started": first["started"], "saved_on": a["seen_on"],
                     "copies": sum(x["copies"] for x in a["ads"]), "link": first["link"]})
    saved, hooks = agent.read_json(agent.DATA / "hooks.json"), agent.load_hooks()
    labels = agent.load_labels(hooks)
    for h in hooks:
        rows.append({"id": h["id"], "kind": "coach", "brand": h["advertiser"], "field": h["niche"], "language": h["language"], "hook": h["hook"], "summary": None,
                     "cta": None, "labels": studio.filled({**labels[h["id"]], "who": labels[h["id"]]["target"]}), "started": h["start_date"], "saved_on": saved["collected_on"],
                     "copies": h["live_ads"], "link": h["ad_url"]})
    rows += [{"kind": "d2c", **a} for a in agent.read_json(D2C_ADS)]
    for r in rows:
        r["days"] = apify.days({"seen_on": r["saved_on"], "started": r["started"]})
    return {"ads": rows}


def finished(data):
    return [a for a in data["written"] if a["body"] and a["cta"]]


def protect(path, data, fix):
    """Stops when an ad or a top 3 that is on the website now would be lost."""
    now = agent.read_json(path) if path.exists() else {"written": [], "top": []}
    before, kept = finished(now), {a["id"] for a in finished(data)}
    left = sum(a["id"] in kept for a in before)
    if left < len(before):
        raise agent.AgentError(f"The website has {len(before)} finished ads, but this would leave only {left}. Nothing was changed. {fix}")
    if sum(bool(t["why"].strip()) for t in data["top"]) < sum(bool(t["why"].strip()) for t in now["top"]):
        raise agent.AgentError("The website has a top 3, but this would remove it or a reason. Nothing was changed. Pick your top 3 and say why, then run this again.")


def differences(now, data):
    """Which ads and which top 3 on the website would get other words."""
    old, new, out = {a["id"]: a for a in now["written"]}, {a["id"]: a for a in data["written"]}, []
    for i in sorted(old.keys() & new.keys()):
        for k, name in (("hook", "hook"), ("body", "body"), ("cta", "CTA"), ("move", "label")):
            if old[i][k] != new[i][k]:
                out.append(f"Ad {i}, {name}\n   website now: {old[i][k]}\n   your saved words: {new[i][k]}")
    out += [f"Ad {i} is new: {new[i]['hook']}" for i in sorted(new.keys() - old.keys())]
    if now["top"] != data["top"]:
        show = lambda d: "; ".join(f"ad {t['id']} ({t['why']})" for t in d["top"]) or "none"
        out.append(f"Top 3\n   website now: {show(now)}\n   your saved top 3: {show(data)}")
    return out


def main(yes=False):
    """Updates the website, example/ and the saved example together. It checks both examples before it writes anything."""
    state = current()
    data, coach, others = public_data(state), coach_data(), ad_list()
    protect(SITE_DATA, data, "Say Yes to the missing ads in the app, then run this again.")
    protect(COACH_SITE, coach, "Check data/speak_up_ads.json.")
    mine = (studio.PROJECTS / studio.EXAMPLE / "project.json").exists()
    changes = differences(agent.read_json(SITE_DATA), data) if mine and not yes and SITE_DATA.exists() else []
    if changes:
        raise agent.AgentError("Your saved AI at Work example is different from the website. Nothing was changed.\n\n" + "\n".join(changes)
                               + "\n\nTo put your saved words on the website, run: python3 agent.py build --yes\nIf the website is newer, do not do that.")
    full = finished(data)
    studio.write_file(SITE_DATA, json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    studio.write_file(COACH_SITE, json.dumps(coach, ensure_ascii=False, indent=1) + "\n")
    studio.write_file(SAVED_LIST, "{\"ads\": [\n" + ",\n".join(json.dumps(a, ensure_ascii=False) for a in others["ads"]) + "\n]}\n")
    studio.write_file(studio.EXAMPLE_ADS, json.dumps({"written": [{k: a[k] for k in ("id", "hook", "body", "cta")} for a in full], "top": data["top"]}, ensure_ascii=False, indent=1) + "\n")
    studio.write_file(FILES / "approved_ads.csv", studio.ads_file(state))
    studio.write_file(FILES / "report.md", studio.report_file(state, True))
    print(f"Saved AI at Work: {len(data['written'])} ads ({len(full)} with a body and CTA) and a top {len(data['top'])}.")
    print(f"Saved Speak Up at Work for the API and MCP: {len(coach['written'])} ads and a top {len(coach['top'])}.")
    print(f"Saved the list of {len(others['ads'])} saved ads for the website, the API and MCP.")
    if len(full) < studio.HOW_MANY:
        print("Ads without your Yes stay on this Mac. Say Yes to them in the app, then run this again.")
