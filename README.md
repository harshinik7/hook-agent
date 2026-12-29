
# Hook Agent

Turn real advertising research into better hooks, with AI and human approval.

Hook Agent studies real coach advertisements, finds what long-running or widely used ads have in common, and generates new hooks for a sample coaching offer.

Instead of accepting AI-generated copy blindly, every hook goes through a human review process: **Yes, Edit, or No.**

## What It Does

- **Research:** Collected real coach advertising hooks from Meta Ad Library.
- **Analyze:** Uses Claude to identify the patterns in each hook.
- **Generate:** Creates 15 new hooks based on the research and a sample coach offer.
- **Review:** Lets a human approve, edit, or reject every generated hook.
- **Save:** Stores approved hooks for future use.
- **Top 3:** The app suggests three hooks. You pick your own three and say why.

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/harshinik7/hook-agent
cd hook-agent
```

You need Python 3.9 or newer. On Windows, type `python` instead of `python3`.

### 2. Open the app

```bash
python3 agent.py
```

The page opens by itself. This shows the finished hooks without a Claude login. There is nothing to install.

### 3. Connect Claude (only to write new hooks or label the ads again)

Pick one:

- **Claude Code:** [install it](https://code.claude.com/docs/en/overview), run `claude` and log in.
- **API key:** set `ANTHROPIC_API_KEY` on your computer, then install the Claude library:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows, the second line is `.venv\Scripts\activate`. Never save your key in a project file. If a key is set, the app uses it instead of Claude Code.

### Other commands

| Command | What it does |
|---|---|
| `python3 agent.py demo` | Tries the app with a made-up coach. No Claude needed. |
| `python3 agent.py check` | Checks the data and asks Claude one test question. |
| `python3 agent.py label` | Asks Claude to label the ads and find the lessons again. This replaces the saved ones. |
| `python3 tests.py` | Runs the tests. No Claude needed. |
| `python3 build_site.py` | Updates the data for the new public website. |
| `python3 pick_ads.py` | Shows the top 3 competitor hooks. |
| `python3 profit.py 10000 100 30 10 12999` | Works out profit from ad spend, cost per lead, % who attend, % of those who buy, and price. |

## How to Use Hook Agent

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
| JSON | Stores the ads, labels, lessons and new hooks |
| CSV | Stores the approved hooks |

## Data & Research Integrity

This project keeps real research separate from synthetic demonstration data.

- **Real data:** Publicly available coach advertisements collected from Meta Ad Library.
- **Synthetic data:** Sample coach profile, offer details, and student results created for this challenge.
- **AI-generated content:** New hooks generated using Claude.
- **Human decisions:** Every generated hook is reviewed before approval.

No advertisements were published or run as part of this project. Synthetic student results are not represented as real customer outcomes.

## Project Structure

```text
hook-agent/
│
├── agent.py          # The app
├── build_site.py     # Makes the data file for the public website
├── pick_ads.py       # Scores the competitor ads and picks the top 3
├── profit.py         # Works out if an ad made money
├── skills/           # Short guides: write a hook, write an ad, work out profit
├── tests.py          # Tests
├── requirements.txt  # Only needed with an API key
├── data/             # Real ads, labels, lessons and the offer sheet. Competitor ads are in their own file
├── output/           # Your hooks, approved list and report
├── web/              # The app's page
├── site/             # The new public website (not finished, not online yet)
├── PROMPTS.md        # The prompts used to grow this project
└── README.md
```

## What's Next?

The next step is to connect actual campaign performance data, such as leads, cost per lead, and conversions.

This would allow Hook Agent to move beyond identifying promising patterns in advertisements and learn which hooks perform best in real campaigns.

---
