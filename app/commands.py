"""Small commands for Terminal: ads, top3, search and help. They only read files."""
import ast
import json
import re

import agent

HELP = """python3 agent.py                 Open the app: from your offer to 15 ads.
python3 agent.py ads             Show the approved example ads, top 3 first.
python3 agent.py top3            Show the saved top 3 and why.
python3 agent.py search "AI"     Find a word in the competitor hooks.
python3 agent.py help            Show every command.
python3 agent.py old             Open the older app for the coach hooks.
python3 agent.py demo            Try the older app with a made-up coach.
python3 agent.py check           Check the older app's data and the Claude connection.
python3 agent.py label           Label the 73 coach hooks again with Claude. This replaces the saved labels.
python3 agent.py profit 10000 100 30 10 12999   Work out profit from ad spend, cost per lead, % who come, % who buy and price.
python3 agent.py build           Update the public example. It stops and shows you when words would change. Add --yes to change them.
python3 agent.py setup           Make the online database, once.
python3 agent.py live            Put the page, the links, the API and MCP online.
python3 agent.py test            Run all tests.

Add --json to ads, top3 or search to get JSON."""


def example():
    """The approved example ads, top 3 first, and the top 3 with reasons. From this Mac, or from the public file in a fresh copy."""
    import studio
    saved = studio.PROJECTS / studio.EXAMPLE / "project.json"
    if saved.exists():
        state = studio.Client(studio.EXAMPLE).state()
        ads = studio.approved(state)
    else:
        state = agent.read_json(studio.SITE / "data.json")
        first = [t["id"] for t in state["top"]]
        ads = sorted((a for a in state["written"] if a["body"]), key=lambda a: first.index(a["id"]) if a["id"] in first else len(first))
    ads = [{k: a[k] for k in ("id", "hook", "body", "cta")} for a in ads]
    by_id = {a["id"]: a for a in ads}
    return ads, [{**by_id[t["id"]], "why": t["why"]} for t in state["top"] if t["id"] in by_id]


def search(word):
    word = " ".join(str(word or "").split())
    if not word:
        raise agent.AgentError('Type a word to look for, like this: python3 agent.py search "AI"')
    if len(word) > 100:
        raise agent.AgentError("Please use 100 letters or fewer.")
    find = re.compile(r"(?<!\w)" + re.escape(word), re.I)   # the start of a word, so "ai" does not find "said"
    import studio
    known, coach = studio.education_labels(), agent.load_labels(agent.load_hooks())
    rows = [{"brand": a["brand"], "hook": a["hook"], "source": a["ads"][0]["link"], "labels": known[a["id"]]} for a in agent.read_json(agent.DATA / "competitor_ads.json")]
    rows += [{"brand": h["advertiser"], "hook": h["hook"], "source": h["ad_url"], "labels": studio.filled({**coach[h["id"]], "who": coach[h["id"]]["target"]})} for h in agent.read_json(agent.DATA / "hooks.json")["hooks"]]
    return [r for r in rows if find.search(r["hook"])]


def show(ad, n):
    return "\n".join([f"{n}. {ad['hook']}", f"   {ad['body']}", f"   CTA: {ad['cta']}"] + ([f"   Why: {ad['why'] or 'No reason yet.'}"] if "why" in ad else [])) + "\n"


def run(step, word="", as_json=False):
    if step == "help":
        return HELP
    if step == "search":
        rows = search(word)
        names = {"pain": "Pain", "promise": "Promise", "number": "Number", "curiosity": "Curiosity", "who": "Target"}
        lines = ["\n".join([r["brand"], f"   {r['hook']}", *(f"   {names[k]}: {v}" for k, v in r["labels"].items()), f"   {r['source']}", ""]) for r in rows]
        none = "No competitor hook has that word."
    else:
        ads, top = example()
        rows = top if step == "top3" else ads
        lines, none = [show(a, n) for n, a in enumerate(rows, 1)], "There is no saved top 3 yet." if step == "top3" else "There are no approved ads yet."
    return json.dumps(rows, ensure_ascii=False, indent=1) if as_json else "\n".join(lines).rstrip() or none


# ---------- the prompts inside the app, for PROMPTS.md ----------

WHERE = [("app/studio.py", "read_sheet", "Read a pasted offer sheet"), ("app/studio.py", "work_out_field", "Name the field"), ("app/studio.py", "find_brands", "Find competitors"),
         ("app/studio.py", "paste_ads", "Split pasted ads"), ("app/studio.py", "break_down", "Study each competitor ad"), ("app/studio.py", "study_ads", "Find what works in the field"),
         ("app/studio.py", "make_plan", "Plan the ideas, and match ads to them"), ("app/studio.py", "write", "Write 15 ads, and fix problems"),
         ("app/mix.py", "how_to", "Local details, the mix of hooks and the CTAs. The website uses the same words"),
         ("app/studio.py", "ask_list", "Ask again when an answer cannot be used"),
         ("agent.py", "label", "Older app: label the hooks and find patterns"), ("agent.py", "ask_for_hooks", "Older app: write, pick and fix hooks"), ("agent.py", "ask_for_list", "Older app: ask again when an answer cannot be used"),
         ("agent.py", "check", "Older app: test question")]


def prompts():
    """Every prompt exactly as it is in the code. The parts in { } are filled in when the app runs."""
    out = []
    for file, name, title in WHERE:
        source = (agent.ROOT / file).read_text(encoding="utf-8")
        found = []
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.FunctionDef) and node.name == name:
                inside = [n for n in ast.walk(node) if isinstance(n, (ast.JoinedStr, ast.Constant)) and (isinstance(n, ast.JoinedStr) or isinstance(n.value, str))]
                doc = ast.get_docstring(node, clean=False)
                for n in inside:
                    code = ast.get_source_segment(source, n) or ""
                    text = re.sub(r'^[rf]*("""|"|\')|("""|"|\')$', "", code)
                    if isinstance(n, ast.Constant) and (n.value == doc or not code[:1] in "\"'"):
                        continue
                    if '"""' in code or re.search(r"Reply with only|Your last reply", text):
                        found.append((n.lineno, text))
        if found:
            out.append((f"{title} ({file}, {name})", [t for _, t in sorted(set(found))]))
    live = (agent.ROOT / "cloudflare" / "live.js").read_text(encoding="utf-8")   # the website asks Claude in fewer, shorter steps
    out.append(("The website: every prompt (cloudflare/live.js)", [t for pair in re.findall(r'const RULE = "(.*?)";|(?:\bask: |const rules = |, sheet = )`(.*?)`', live, re.S) for t in pair if t]))
    return out
