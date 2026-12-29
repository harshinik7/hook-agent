# Hook Agent

You give an offer. Hook Agent finds the competitors, learns from their ads and writes 15 new ads. A person picks the ones to use.

It works for any field, like AI courses or skincare. The first example is AI coaching in Hyderabad.

## The 5 steps

1. **Your offer.** Fill in a short form, or paste an offer sheet and check what Claude filled in. If something is missing, the page asks. It never guesses.
2. **Your competitors.** Claude looks for up to 8 real brands with web search, and each one it finds has a source link. You can add or remove brands. Then get their live ads with Apify, or paste ads yourself.
3. **What works.** The 3 to 5 clearest patterns in those ads, each with a real example.
4. **Your 15 ads.** Each has a hook, a body and a CTA. The hook is the first line. The CTA tells people what to do next.
5. **You choose.** Yes, Edit or No, with Undo. Then pick your top 3 and download the approved ads as a CSV file.

## Run it on your Mac

You need Python 3.9 or newer, and [Claude Code](https://code.claude.com/docs/en/overview). Run `claude` once and log in.

```bash
git clone https://github.com/harshinik7/hook-agent
cd hook-agent
python3 agent.py
```

The page opens by itself. It opens only on your computer, not on your network. Press Control and C in Terminal to stop it.

Each client is saved in `projects/<client-name>/`. That folder stays out of Git. If a step fails, press **Try again**. Your work is kept.

### Get live ads with Apify (optional)

Set your token in Terminal, in the same window, before you start the app. Paste it when it asks. It stays hidden, and it is not saved in any file.

```bash
read -s APIFY_TOKEN && export APIFY_TOKEN
python3 agent.py
```

- The page shows the expected cost first. Nothing starts until you press **Get ads**.
- One run can never cost more than $0.25. Apify is told to stop at the cost you saw.
- At most 15 ads for each brand and 100 for each client. The same brand is not looked up twice in one day.
- It uses the Actor `curious_coder/facebook-ads-library-scraper`.
- No token or no credit? Press **See their ads** next to a brand, copy the ads you like and paste them into the box.

**Not tested yet:** the Apify part was tested with made-up replies only. Check the first real pull against Meta Ad Library.

### What we never do

- We never call an ad "winning". Meta does not show sales. **A long-running ad is a clue, not proof.**
- We never invent a brand, an ad or a customer result. Missing parts stay empty.
- An ad that is too close to a real competitor ad cannot get a Yes until you edit it.

## The public example

The website is the same page with the finished AI coaching example. It has no keys, no Claude calls and no live ads. It does not save what visitors do.

- We saved 53 hooks from 31 brands from Meta Ad Library on 29 December 2026. They are in `data/competitor_ads.json`, with a link to each real ad. The example uses 24 of them, from 8 brands.
- Each saved hook is the first line of the ad text. Some are shortened. The saved bodies are short summaries, not the full ad text.
- **Kabir Mehta is an invented coach.** His course, AI at Work, is invented too. He has no student results, so we show none. Do not run these ads as real ads for him.

### Approve, then update the example

Only what a person approved goes public. The first 10 hooks are approved. The 5 new hooks and all 15 bodies and CTAs wait for you.

1. Run `python3 agent.py` and open the client **AI at Work (example)**.
2. In step 5, press Yes, Edit or No for each ad.
3. Run `python3 build_site.py`. It copies the approved ads to the website folder.

### Put it online

It uses Cloudflare Workers, on the free plan. Only the `site/` folder is uploaded. The settings are in `wrangler.jsonc`. There are no keys in it. You need [Node.js](https://nodejs.org).

```bash
npx wrangler@4.177.0 dev      # test it on your computer first
npx wrangler@4.177.0 deploy   # put it online
```

## Other commands

| Command | What it does |
|---|---|
| `python3 agent.py old` | Opens the older app, with 73 coach ads and 15 hooks for a speaking coach. |
| `python3 agent.py demo` | Tries the older app with a made-up coach. No Claude needed. |
| `python3 agent.py check` | Checks the older app's data and asks Claude one test question. |
| `python3 agent.py label` | Asks Claude to label the 73 ads and find the lessons again. This replaces the saved ones. |
| `python3 tests.py` | Runs the tests. They never call Claude and never spend money. |
| `python3 build_site.py` | Updates the public example. |
| `python3 pick_ads.py` | Shows the top 3 competitor hooks. |
| `python3 profit.py 10000 100 30 10 12999` | Works out profit from ad spend, cost per lead, % who attend, % of those who buy, and price. |

On Windows, type `python` instead of `python3`.

The older app can also use an API key in place of Claude Code. Set `ANTHROPIC_API_KEY` on your computer, then run `python3 -m venv .venv`, `source .venv/bin/activate` and `pip install -r requirements.txt`. Never save a key in a project file. The new app needs Claude Code to search the web for brands.

## The older app

Open it with `python3 agent.py old`. It has its own ads, hooks and approvals in `output/`. The two sets are never mixed.

### 1. Learn from real ads

Start with the **Learn** section.

- Review the collected coach advertisements.
- Explore the original hooks.
- See how Claude labels each hook.
- Identify recurring patterns across the ads.

Each hook is analyzed for:

| Attribute | What it identifies |
|---|---|
| Pain | The problem or frustration addressed |
| Promise | The result or transformation offered |
| Number | Numbers, statistics, or specific figures |
| Curiosity | Elements that create interest or a knowledge gap |
| Target audience | The people the hook speaks to |

### 2. Set up the coach offer

Go to the **Offer** section.

The project includes a sample coach profile and offer sheet, including synthetic student results.

These details give Claude context about:
- The coach and their audience
- The problem the offer solves
- The transformation being promised
- The offer's key benefits
- Supporting student results

The sample coach information and student results are synthetic and are used only for this demonstration.

### 3. Generate new hooks

Use the hook generation option in the Offer section to create 15 new hooks.

Claude uses:
- Patterns identified from the real advertisements
- The sample coach's offer
- The target audience and problems
- The promise and supporting details

The goal is to learn from real ads without copying them. The patterns are clues, not proof.

Writing a new set replaces the hooks on the page. The old set is kept in `output/history/`.

### 4. Review and approve

Go to the **Approve** section.

Each generated hook can be:

- **Yes:** Approve the hook.
- **Edit:** Make changes before deciding.
- **No:** Reject the hook.

Approved hooks are saved so they can be accessed later.

### 5. See the top 3 hooks

Open the **Top 3** section. Pick three hooks, write why you chose each one, and press Save.

`output/report.md` then shows:
- Your top 3 and your reasons
- The real ads each one learned from
- The lessons from the ads
- How many hooks were approved, edited and rejected

## Research & Findings

The research examines coach advertisements from India using Meta Ad Library.

**Research snapshot**

- 73 real coach advertisements reviewed.
- 49 advertisements started within the last 90 days.
- 24 older advertisements were still running.

The research explored the relationship between hook characteristics and observable advertising patterns.

### Patterns observed

These counts cover all 73 ads.

| The hook | Strong hooks | Other hooks |
|---|---:|---:|
| Makes a promise | 12 of 24 | 15 of 49 |
| Leaves a question open | 13 of 24 | 20 of 49 |
| Names the audience | 9 of 24 | 15 of 49 |
| Names a problem | 12 of 24 | 25 of 49 |

Promises show the widest gap. Naming a problem is about even, so a problem alone is not enough.

For this analysis, a hook was classified as strong when the associated ad had been running for 180+ days or the hook appeared in 4+ live advertisements.

**Important:** Meta Ad Library does not provide actual conversion rates, revenue, or complete campaign performance. These observations are research signals, not proof that a particular hook caused better results.

## Tools Used

| Tool | Purpose |
|---|---|
| Python | Core application logic |
| HTML, CSS and JavaScript | Plain review page, served by Python |
| Claude | Hook analysis and generation |
| Claude Code | Development assistance |
| Meta Ad Library | Real advertisement research |
| Apify | Gets live ads, if you add a token |
| Cloudflare Workers | Hosts the public example |
| JSON | Stores the ads, labels, lessons and new hooks |
| CSV | Stores the approved hooks |

## Data & Research Integrity

This project keeps real research separate from synthetic demonstration data.

- **Real data:** Public ads from coaches and education brands, collected from Meta Ad Library.
- **Synthetic data:** Both sample coaches and their offers. The speaking coach also has invented student results.
- **AI-generated content:** New hooks generated using Claude.
- **Human decisions:** Every generated hook is reviewed before approval.

No advertisements were published or run as part of this project. Synthetic student results are not represented as real customer outcomes.

## Project Structure

```text
hook-agent/
│
├── agent.py          # Starts the app. Also holds the older app
├── studio.py         # The 5 steps for each client
├── apify.py          # Gets live ads, with cost limits
├── build_site.py     # Makes the data file for the public website
├── pick_ads.py       # Scores the competitor ads and picks the top 3
├── profit.py         # Works out if an ad made money
├── skills/           # Short guides: write a hook, write an ad, work out profit
├── tests.py          # Tests
├── requirements.txt  # Only needed with an API key
├── data/             # Real ads, labels, lessons, offer sheets and the AI hooks. Competitor ads are in their own file
├── projects/         # One folder for each client. Made by the app, never in Git
├── output/           # The older app's hooks, approved list and report
├── web/              # The older app's page
├── site/             # The page, for your Mac and for the website. Only this folder goes online
├── wrangler.jsonc    # Settings for Cloudflare
├── PROMPTS.md        # The prompts used to grow this project
└── README.md
```

## What's Next?

The next step is to connect actual campaign performance data, such as leads, cost per lead, and conversions.

This would allow Hook Agent to move beyond identifying promising patterns in advertisements and learn which hooks perform best in real campaigns.

---
