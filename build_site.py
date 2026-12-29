"""Build the public website's data file from the AI hooks a person approved. Reads only data/ai_hooks.json.

  python build_site.py
"""
import json

import agent

AI_HOOKS = agent.DATA / "ai_hooks.json"
SITE_DATA = agent.ROOT / "site" / "data.json"
# The four moves in the "Learn" scene, in the order they appear
SHOWN = ["Call out one exact person", "Remove the fear first", "Not this, but that", "Ask the painful why"]


def public_data(hooks=None):
    """Only what visitors may see: approved hooks and their moves. No advertiser, no rejected hook, no offer sheet."""
    hooks = agent.read_json(AI_HOOKS) if hooks is None else hooks
    approved = [{"id": h["id"], "text": h["text"], "move": h["move"]} for h in hooks if h["status"] == "approved"]
    if not approved:
        raise agent.AgentError("No AI hooks are approved yet.")
    # One hook for each move. If its hook was not approved, another approved hook takes the place, with its own move.
    by_move = {h["move"]: h["id"] for h in approved}
    spare = [h["id"] for h in approved if h["move"] not in SHOWN]
    write = [by_move[m] if m in by_move else spare.pop(0) if spare else None for m in SHOWN]
    return {"moves": SHOWN, "approved": approved, "write": [i for i in write if i is not None]}


def main():
    data = public_data()
    agent.write_text(SITE_DATA, json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    print(f"Saved site/data.json: {len(data['approved'])} approved AI hooks")


if __name__ == "__main__":
    try:
        main()
    except agent.AgentError as e:
        raise SystemExit(f"Stopped: {e}")
