"""Build the two public examples: AI at Work and Speak Up at Work. Only what a person said Yes to goes in.

  python3 agent.py build
"""
import json

import agent
import apify
import studio

SITE_DATA = studio.SITE / "data.json"
FILES = agent.ROOT / "example"
COACH_SITE = studio.SITE / "speak-up.json"
COACH_ADS, COACH_HOOKS = agent.DATA / "speak_up_ads.json", agent.ROOT / "output" / "new_hooks.json"   # "build" only reads these two
INVENTED = "The coach and the students are invented. Please do not run these ads."
STARTS = {"story": "Tell a short story", "number_statement": "Start with a number", "empathy_statement": "Show that you understand", "timely_question": "Ask about this time of year", "curiosity_statement": "Leave one thing open",
          "callout": "Call out one person", "pain_question": "Ask about the problem", "what_if": "Ask \"what if\""}


def current():
    """The example with the choices made on this Mac, or the saved one in a fresh copy."""
    path = studio.PROJECTS / studio.EXAMPLE / "project.json"
    return studio.Client(studio.EXAMPLE).state() if path.exists() else studio.saved_example()


def public_data(state=None):
    """Research and Strategy come from our saved files, never from a live pull. Create and Launch come from the choices made on this Mac."""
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
    return {**{k: view[k] for k in ("offer", "field", "brands", "ads", "patterns", "ideas")}, "written": ads,
            # the top 3 a person saved, shown when a visitor reaches Launch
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
    for n in agent.read_json(agent.DATA / "insights.json"):
        shown = next((i for i in n["examples"] if i not in {p["example"] for p in patterns}), n["examples"][0])
        patterns.append({"title": n["title"], "text": n["finding"], "tip": n["use"], "ids": n["examples"], "example": shown})
    used = {i for h in hooks.values() for i in h["based_on"]} | {i for p in patterns for i in p["ids"]}
    seen = [{"key": i, "brand": real[i]["advertiser"], "hook": real[i]["hook"], "started": real[i]["start_date"], "seen_on": pulled["collected_on"], "copies": real[i]["live_ads"], "link": real[i]["ad_url"]} for i in sorted(used)]
    strong = sum(h["strong"] for h in agent.load_hooks())
    return {"note": INVENTED, "compared": f"We compared {strong} strong hooks with {len(real) - strong} others. Strong means the ad ran for {agent.STRONG_DAYS} days or more, or had {agent.STRONG_LIVE} or more live ads. It is a clue, not proof.",
            "offer": {k: saved["offer"].get(k, "") for k in studio.OFFER_KEYS}, "field": "Spoken English coaching for work",
            "brands": [{"name": b, "about": ", ".join(sorted({h["niche"] for i, h in real.items() if i in used and h["advertiser"] == b}))} for b in dict.fromkeys(a["brand"] for a in apify.order(seen))],
            "ads": [{"key": a["key"], "brand": a["brand"], "hook": a["hook"], "days": apify.days(a), "copies": a["copies"], "link": a["link"]} for a in apify.order(seen)],
            "patterns": patterns, "ideas": [],
            "written": [{**{k: ads[i][k] for k in ("id", "hook", "body", "cta")}, "move": STARTS[h["opener"]], "from": h["based_on"], "status": "waiting"} for i, h in hooks.items()],
            "top": [{"id": t["id"], "why": t["why"]} for t in chosen["top"]]}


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


def main():
    """Updates the website, example/ and the saved example together. It checks both examples before it writes anything."""
    state = current()
    data, coach = public_data(state), coach_data()
    protect(SITE_DATA, data, "Say Yes to the missing ads in the app, then run this again.")
    protect(COACH_SITE, coach, "Check data/speak_up_ads.json.")
    full = finished(data)
    studio.write_file(SITE_DATA, json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    studio.write_file(COACH_SITE, json.dumps(coach, ensure_ascii=False, indent=1) + "\n")
    studio.write_file(studio.EXAMPLE_ADS, json.dumps({"written": [{k: a[k] for k in ("id", "hook", "body", "cta")} for a in full], "top": data["top"]}, ensure_ascii=False, indent=1) + "\n")
    studio.write_file(FILES / "approved_ads.csv", studio.ads_file(state))
    studio.write_file(FILES / "report.md", studio.report_file(state, True))
    print(f"Saved AI at Work: {len(data['written'])} ads ({len(full)} with a body and CTA) and a top {len(data['top'])}.")
    print(f"Saved Speak Up at Work: {len(coach['written'])} ads and a top {len(coach['top'])}.")
    if len(full) < studio.HOW_MANY:
        print("Ads without your Yes stay on this Mac. Say Yes to them in the app, then run this again.")
