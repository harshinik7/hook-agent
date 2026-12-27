# The Hook Agent

It learns from real coach ads, writes 15 new hooks for a coach, and lets a person approve each one.

## Try it (no Claude needed)

Python 3.9 or newer is enough.

```
python agent.py demo
```

A page opens with a **made-up** coach. If `python` is not found, use `python3`.

## Run it for a real coach

1. Log in to Claude Code. Or run `pip install -r requirements.txt` and set `ANTHROPIC_API_KEY`.
2. Check that everything is ready: `python agent.py check`
3. Open the app: `python agent.py`

The page guides you through four steps:

| Step | What you do |
|---|---|
| 1. Learn | See what strong real hooks have in common |
| 2. Offer | Check or paste the offer sheet and press the button |
| 3. Approve | Press Yes, Edit or No on each hook |
| 4. Top 3 | Pick your best three and say why |

Results:
- `output/approved_hooks.csv`: approved hooks, ready for ads
- `output/report.md`: top 3 and the reasons

The offer sheet in `data/offer.md` is **synthetic**: the coach, students and results are invented for this challenge. The app opens with it filled in. Paste a real sheet to replace it, and do not run hooks built on invented results.

## How it writes hooks

1. Claude drafts more hooks than it needs, using the offer sheet and the patterns.
2. A second pass acts as a strict editor and keeps the best 15.
3. Code checks each hook. Problems go back to Claude once to be fixed. Any that remain are shown to the reviewer.

The checks look for numbers that are not in the offer sheet, guarantees, health or money call-outs, copies of real ads, repeats and long lines. They cannot judge everything, so a person always decides.

When you replace rejected hooks, Claude sees what you approved, edited and rejected.

## What the real ads showed

73 first lines from ads that were live in India on 26 Dec 2026, from coaches, trainers and mentors who teach through a live class. 49 of the ads started in the last 90 days. The other 24 are older ads still running, kept to show what lasts.

- Strong hooks more often promise a clear result (12 of 24, against 15 of 49).
- They more often leave a question open (13 of 24, against 20 of 49).
- Naming a pain is just as common in both groups, so pain alone is not enough.

**How they were found:** searches of the public Ad Library site, sorted by most views. We searched for free webinars, masterclasses and workshops by coaches and mentors, plus business, stock market, weight loss, English speaking, digital marketing and relationships. Two searches were in Hindi and Hinglish. Ads that were not for a coach-style class were left out.

**Limits:** "Strong" means running 180+ days or used in 4+ of the live ads we saw. Meta does not publish clicks or lead cost, so this is a clue, not proof. The gaps are small and so is the sample. We read the top results of each search, not all of them. Some classes are low-priced, not free. Hooks are the first line of ad text, not the words in the video.

The included labels and insights were made with Claude. `python agent.py label` makes them again.

## Tests

`python tests.py` covers bad replies, failed logins, damaged files, double clicks and wrong input. It does not call Claude.

## What I would build next

Bring in our own hook rate and cost per lead for each approved hook. Then the agent learns from what worked for us, not only from how long other ads ran.
