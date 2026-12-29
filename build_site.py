"""Build the public website's data file from the real data. Only reads the output folder.

  python build_site.py
"""
import json

import agent

SITE_DATA = agent.ROOT / "site" / "data.json"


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


def main():
    data = public_data()
    agent.write_text(SITE_DATA, json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    print(f"Saved site/data.json: {len(data['approved'])} approved hooks, top {len(data['top'])}")


if __name__ == "__main__":
    try:
        main()
    except agent.AgentError as e:
        raise SystemExit(f"Stopped: {e}")
