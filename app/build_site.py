"""Build the public example from the AI coaching client. Only what a person said Yes to goes in.

  python3 agent.py build
"""
import json

import agent
import studio

SITE_DATA = studio.SITE / "data.json"
FILES = agent.ROOT / "example"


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


def finished(data):
    return [a for a in data["written"] if a["body"] and a["cta"]]


def main():
    """Updates the website, example/ and the saved example together. It stops before it writes if ads would be lost."""
    state = current()
    data, now = public_data(state), agent.read_json(SITE_DATA) if SITE_DATA.exists() else {"written": [], "top": []}
    full, before = finished(data), finished(now)
    if len(full) < len(before):
        raise agent.AgentError(f"The website has {len(before)} finished ads, but this would leave only {len(full)}. Nothing was changed. Say Yes to the missing ads in the app, then run this again.")
    if len(data["top"]) < len(now["top"]):
        raise agent.AgentError("The website has a top 3, but this would remove it. Nothing was changed. Pick your top 3 in Launch, then run this again.")
    studio.write_file(SITE_DATA, json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    studio.write_file(studio.EXAMPLE_ADS, json.dumps({"written": [{k: a[k] for k in ("id", "hook", "body", "cta")} for a in full], "top": data["top"]}, ensure_ascii=False, indent=1) + "\n")
    studio.write_file(FILES / "approved_ads.csv", studio.ads_file(state))
    studio.write_file(FILES / "report.md", studio.report_file(state, True))
    print(f"Saved the public example: {len(data['written'])} ads ({len(full)} with a body and CTA) and a top {len(data['top'])}.")
    if len(full) < studio.HOW_MANY:
        print("Ads without your Yes stay on this Mac. Say Yes to them in the app, then run this again.")
