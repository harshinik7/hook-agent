# Hook Agent

You give an offer. Hook Agent finds the competitors, learns from their ads and writes 15 new ads. A person picks the ones to use.

It works for any field, like AI courses or skincare. The first example is AI coaching in Hyderabad.

## The 4 steps

1. **Research.** Fill in a short form, or paste an offer sheet and check what Claude filled in. If something is missing, the page asks. It never guesses. Then a panel opens under the form with up to 8 real brands in your field. Claude finds them with web search, and each one has a source link. You can add or remove brands. Get their live ads with Apify, or paste ads yourself. Press **See their ads** to open the ads. Each studied ad shows their idea, what to learn and what to avoid.
2. **Strategy.** The page shows 3 to 5 patterns that work in your field, each with one real ad. Then it shows our plan: 3 to 5 different ideas, who each idea speaks to, and why it fits your offer.
3. **Create.** 15 ads that cover all the ideas. Each has a hook, a body and a CTA. The hook is the first line. The CTA tells people what to do next. Press Yes, Edit or No. You can undo. Each ad shows its idea, how long the hook takes to say, and a fact check.
4. **Launch.** It opens when every ad has a Yes or a No. Claude suggests your first 3 ads, with one reason for each. They come from 3 different ideas where possible. You can swap an ad or change a reason. These are best guesses, not results. You can copy the ads, download them or print the page. Hook Agent does not publish or run ads.

Everything saves by itself.

### The timing and the fact check

- **Timing.** We count 2.5 words a second. This is an estimate. Over 5 seconds means more than 12 words, and the page suggests how many words to cut.
- **Fact check.** Every price, date, time, number, name and promise in an ad is compared with your offer sheet. The page says "Facts match your offer", or says exactly what does not match.
- An ad with a wrong fact cannot get a Yes until you fix it. We check again after every edit, also on the client link.
- If the fact is right but not in your offer, add it to your offer, or press **This is right**.
- If you change your offer later, a saved Yes is never taken away. The page shows a warning.
- **It has limits.** It is a simple word check, not Claude. It cannot tell if a sentence is true. It also misses some names, such as a place name at the start of a sentence. Names it is not sure about are only shown, so please read them.

## Run it on your Mac

You need Python 3.9 or newer, and [Claude Code](https://code.claude.com/docs/en/overview). Run `claude` once and log in.

```bash
git clone https://github.com/harshinik7/hook-agent
cd hook-agent
python3 agent.py
```

The page opens by itself. It opens only on your computer, not on your network. Press Control and C in Terminal to stop it.

If a step fails, press **Try again**. Your work is kept.

### Your files

Each client has a folder, `projects/<client-name>/`. The app keeps two files there up to date:

- `approved_ads.csv`: all approved ads, with your first 3 first. It opens in Excel or Google Sheets.
- `report.md`: your first 3 ads and why, in plain words.

The `projects/` folder stays out of Git. Only the AI at Work example is also copied to [`example/`](example/), so you can see both files on GitHub.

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
- No token or no credit? Open **Paste ads yourself**, press **Open Meta Ad Library**, copy the ads you like and paste them into the box.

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

Only what a person approved goes public. All 15 ads are approved now. If you change one, do this again.

1. Run `python3 agent.py` and open the client **AI at Work (example)**.
2. In **Create**, press Yes, Edit or No for each ad. In **Launch**, check your first 3 ads.
3. Run `python3 build_site.py`. It copies the approved ads and the first 3 to the website folder.

## Private client links

Your client needs no app, no Terminal and no login. They open a private link on any phone or laptop and choose their ads.

1. In **Create**, press **Share with client**. The page shows every word that will go online. Nothing is shared until you press **Put these ads online**.
2. Send the link to your client. They choose Yes, Edit or No. Then they see Launch on the same page and pick their first 3 ads. Every change saves by itself.
3. Press **See their choices** to bring them back into the app. This also updates your two files. If you both changed an ad, or you each chose a first 3, you see both and pick one.
4. You can turn the link off or delete it at any time. It stops by itself after 30 days.

**Good to know**

- Anyone who has the link can open it and change those ads. Send it only to your client.
- The link shows only Create and Launch, with hook, body and CTA. Not the offer sheet, competitors, strategy, costs, notes, or your own choices and first 3.
- For the fact check, the numbers, days, names and promises from your offer are also kept in the database. The page never sends that list to your client.
- An ad with a wrong fact cannot be shared. Fix it first.
- Links made before the fact check still work, but without the check.
- If the internet drops, the change stays on their device and is sent later. If two devices changed the same ad, the page asks which one to keep.
- We store no names, emails, phone numbers or visitor addresses. The database holds only a one-way fingerprint of the link.
- The link itself is saved on your Mac in `projects/`, so you can copy it again. That folder stays out of Git.
- A link that is off or past 30 days stays in the database until you press **Delete**.
- To write new ads for a client, delete their link first.

## Put it online

It uses Cloudflare Workers with a D1 database, on the free plan. You need [Node.js](https://nodejs.org) and a free Cloudflare account. Wrangler is Cloudflare's own tool. It uses your login, so there are no keys here.

```bash
npx wrangler@4.177.0 login    # once, if you are not logged in
python3 links.py setup        # makes the database, once
python3 links.py live         # puts the page, the links and the API online
```

Run the last command again each time you change the page or the public example. It also adds new tables to the database, and does not change saved links. Use it in place of `wrangler deploy`, because it also remembers your web address for client links.

`setup` writes the database id in `wrangler.jsonc`. The id is not a secret. It works only with your Cloudflare login.

Only the files in `site/` can be opened by visitors. `worker.js` runs the links and the API.

## The API

Anyone can read the approved example ads. No key is needed, and nothing can be changed. Client ads are never in it.

| Address | What you get |
|---|---|
| `/api` | A short page that explains it |
| `/api/hooks` | All approved example ads |
| `/api/hooks/3` | One ad |
| `/api/hooks?word=email` | Ads with that word |
| `/api/hooks?move=fear` | Ads that use that move |

## Other commands

| Command | What it does |
|---|---|
| `python3 agent.py old` | Opens the older app, with 73 coach ads and 15 hooks for a speaking coach. |
| `python3 agent.py demo` | Tries the older app with a made-up coach. No Claude needed. |
| `python3 agent.py check` | Checks the older app's data and asks Claude one test question. |
| `python3 agent.py label` | Asks Claude to label the 73 ads and find the lessons again. This replaces the saved ones. |
| `python3 tests.py` | Runs the tests. They never call Claude and never spend money. |
| `python3 tests_links.py` | Tests client links and the API with a database on your Mac only. Needs Node.js. |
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
| Cloudflare Workers and D1 | Hosts the public example, the client links and the API |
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
├── studio.py         # The 4 steps for each client
├── facts.py          # The fact check and the timing. site/facts.js does the same on the website
├── apify.py          # Gets live ads, with cost limits
├── links.py          # Client links: makes them and brings choices back
├── worker.js         # Runs on Cloudflare: client links and the API
├── schema.sql        # The database for client links
├── build_site.py     # Makes the data file for the public website
├── pick_ads.py       # Scores the competitor ads and picks the top 3
├── profit.py         # Works out if an ad made money
├── skills/           # Short guides: write a hook, write an ad, work out profit
├── tests.py          # Tests
├── tests_links.py    # Tests for client links and the API
├── requirements.txt  # Only needed with an API key
├── data/             # Real ads, labels, lessons, offer sheets and the AI hooks. Competitor ads are in their own file
├── projects/         # One folder for each client. Made by the app, never in Git
├── example/          # The approved ads and report of the AI at Work example
├── output/           # The older app's hooks, approved list and report
├── web/              # The older app's page
├── site/             # The page, for your Mac and for the website. Only this folder goes online
├── wrangler.jsonc    # Settings for Cloudflare
├── PROMPTS.md        # The prompts used to grow this project
└── README.md
```

## What's Next?

The next step is to connect actual campaign performance data, such as leads, cost per lead, and conversions.

That is not built yet. It would allow Hook Agent to move beyond identifying promising patterns in advertisements and learn which hooks perform best in real campaigns.

---
