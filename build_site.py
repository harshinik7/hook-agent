"""Build the public example from the AI coaching client. Only what a person said Yes to goes in.

  python build_site.py
"""
import json

import agent
import studio

SITE_DATA = studio.SITE / "data.json"


def public_data(state=None):
    """Research and Strategy come from our saved files, never from a live pull. Create and Launch come from the choices made on this Mac."""
    seed = studio.example_state()
    if state is None:
        saved = studio.PROJECTS / studio.EXAMPLE / "project.json"
        state = agent.read_json(saved) if saved.exists() else seed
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


def main():
    data = public_data()
    agent.write_text(SITE_DATA, json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    full = sum(bool(a["body"]) for a in data["written"])
    print(f"Saved site/data.json: {len(data['written'])} ads ({full} with a body and CTA)")
    if full < studio.HOW_MANY:
        print("Ads without your Yes stay on this Mac. Say Yes to them in the app, then run this again.")


if __name__ == "__main__":
    try:
        main()
    except agent.AgentError as e:
        raise SystemExit(f"Stopped: {e}")
