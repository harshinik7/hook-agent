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
    approved = [{"id": r["id"], "text": r["text"], "opener": r["opener"]}
                for r in state["hooks"] if r["status"] == "approved"]
    return {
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
