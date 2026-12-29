"""Build the public website's two data files from the real data. Only reads the output folder.

  python build_site.py
"""
import json

import agent
import pick_ads

SITE_DATA = agent.ROOT / "site" / "data.json"
COMPETITORS = agent.ROOT / "site" / "competitors.json"  # kept apart from the coach ads on purpose


def public_data():
    """Only what visitors may see: no offer sheet, no rejected hooks."""
    real = agent.load_hooks()
    source = agent.read_json(agent.DATA / "hooks.json")
    state = agent.Project().saved()
    if not state:
        raise agent.AgentError("There are no hooks in the output folder yet.")
    # Claude's own notes are left out: some call the invented student results "real".
    approved = [{"id": r["id"], "text": r["text"], "opener": r["opener"], "edited": r["text"] != r["original"]}
                for r in state["hooks"] if r["status"] == "approved"]
    labels = agent.load_labels(real)
    shown = {"Makes a promise": "promise", "Leaves a question open": "curiosity", "Names a pain": "pain"}
    every = state["hooks"] + state["replaced"]
    return {
        "strong_rule": {"days": agent.STRONG_DAYS, "live": agent.STRONG_LIVE},
        "patterns": [r for name in shown for r in agent.find_patterns(real, labels)["rows"] if r["name"] == name],
        # One entry per real ad: is it strong, and which patterns does it show?
        "ads_seen": [{"strong": h["strong"], "shows": [bool(labels[h["id"]][k]) for k in shown.values()]} for h in real],
        "review": {"written": len(every), "rejected": sum(r["status"] == "rejected" for r in every),
                   "edited": sum(r["status"] == "approved" and r["text"] != r["original"] for r in every)},
        "source": {"name": "Meta Ad Library", "country": source["country"], "collected_on": source["collected_on"],
                   "ads": len(real), "advertisers": len({h["advertiser"] for h in real})},
        "synthetic_offer": "synthetic data" in state["offer"].lower(),
        "approved": approved,
        "top": agent.Project.top3(state),
        "top_picked_by_person": len(state["top"]) == 3,
    }


def public_competitors():
    """Competitor ads as they were saved. Days, copies and scores come from pick_ads.py."""
    saved = agent.read_json(pick_ads.DATA)
    ads = []
    for ad in pick_ads.rank(saved):
        for a in ad["ads"]:
            if not a["link"].startswith("https://www.facebook.com/ads/library/?id="):
                raise agent.AgentError(f"{ad['id']} has a link that is not from Meta Ad Library")
        shown = ("id", "brand", "page", "hook", "body_summary", "cta_text", "cta_button", "language", "seen_on", "days", "copies")
        ads.append({**{k: ad[k] for k in shown}, "links": [{k: a[k] for k in ("link", "started", "copies")}
                                                          for a in sorted(ad["ads"], key=lambda a: a["started"])]})
    return {"full_marks": pick_ads.WEIGHTS, "ads": ads,
            "top": [{"id": ad["id"], "score": ad["score"], "why": ad["why"]} for ad in pick_ads.pick(saved)]}


def main():
    data = public_data()
    agent.write_text(SITE_DATA, json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    rivals = public_competitors()
    agent.write_text(COMPETITORS, json.dumps(rivals, ensure_ascii=False, indent=1) + "\n")
    print(f"Saved site/competitors.json: {len(rivals['ads'])} competitor hooks")
    print(f"Saved site/data.json: {len(data['approved'])} approved hooks, top {len(data['top'])}")


if __name__ == "__main__":
    try:
        main()
    except agent.AgentError as e:
        raise SystemExit(f"Stopped: {e}")
