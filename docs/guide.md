# Hook Agent: the full guide

The [README](../README.md) is the short version. This page has the details.

- [The 4 steps](#the-4-steps)
- [The timing and the fact check](#the-timing-and-the-fact-check)
- [Your files](#your-files)
- [Live ads with Apify](#get-live-ads-with-apify-optional)
- [What we never do](#what-we-never-do)
- [The public example](#the-public-example)
- [Private client links](#private-client-links)
- [Put it online](#put-it-online)
- [The API](#the-api)
- [Start with my offer on the website](#start-with-my-offer-on-the-website)
- [Search live ads in the app](#search-live-ads-in-the-app)
- [The saved ads](#the-saved-ads)
- [MCP](#mcp)
- [All commands](#all-commands)
- [The older app](#the-older-app)
- [What is in each folder](#what-is-in-each-folder)
- [The 3 skills](#the-3-skills)
- [What each code file does](#what-each-code-file-does)

## The 4 steps

1. **Offer.** Paste your offer sheet, and Claude fills in the details. You check them. No sheet? Fill in a short form, or press **Use a sample offer**. If something is missing, the page asks. It never guesses. Claude also names your field: "Your field looks like: ...". You can change it. Then press **Find my competitors**.
2. **Research.** Up to 8 real brands in your field. Claude finds them with web search, and each one has a source link. You can add or remove brands. Get their ads with Apify, or paste ads yourself. **What each ad does** is a table with the hook and its labels: pain, promise, number, curiosity and who it is for. A label is empty when the ad does not have it. **What works in your field** shows the 3 to 5 clearest patterns, how many ads use each one, and a real example. An ad counts 1 point more if it ran for 60 days or more, and 1 more if it has 3 or more live copies. This is a clue, not proof, because Meta does not show sales. Then press **Write my 15 ads**.
3. **Approve.** 15 ads, each with a hook, a body and a CTA. The hook is the first line. The CTA tells people what to do next. Each ad shows the pattern it uses, how long the hook takes to say, and a fact check. You see one ad at a time, and the next one comes by itself. Press Yes, Edit or No, or use the keys Y, E and N. U is undo. Press **List** to see all the ads together.
4. **Top 3.** It opens when 3 ads have a Yes. You can do the other ads later. Pick your top 3 and write why you picked each one. You can change the order, swap or remove. When 3 ads have a reason, you see your report. You can copy the ads, download them or print the page. In the example, **See our top 3 and why** shows our saved picks. Claude does not pick for you. Hook Agent does not publish or run ads.

In the app, everything saves by itself.

**If your field or product changes,** the old brands, ads and ideas do not fit any more. The page hides them and asks: "Your field changed. Find new competitors?" Ads you approved are not deleted. The page asks if you want to keep them.

**AI at Work is a saved example.** Its offer and field are locked. Press **Start with my offer** to make your own.

## The timing and the fact check

- **Timing.** We count 2.5 words a second. This is an estimate. Claude writes hooks of 12 words or fewer, about 5 seconds. A longer hook is sent back once to be fixed. If you write a longer hook yourself, you see only a calm note with the time. It is never blocked.
- **Fact check.** Every price, date, time, number, name and promise in an ad is compared with your offer sheet. The page says "Facts match your offer", or says exactly what does not match.
- **Red blocks a Yes.** Something about the offer does not match: a price, a discount, a class day or time, the course length, a customer result, a guarantee, a certificate, a job promise, limited seats or a competitor's name. Fix it first. We check again after every edit, also on the client link.
- **Yellow is only a warning.** A day, time or number that may be about the reader's life, such as "Every Monday", or a name we do not know. You can still say Yes.
- **How it decides.** It looks at the words next to the number, such as "class", "course" or "join". Everything in the CTA is about the offer. If it is not clear, it is yellow. A price or a promise is always red.
- If a red fact is right but not in your offer, add it to your offer, or press **This is right**.
- If you change your offer later, a saved Yes is never taken away. The page shows a warning.
- **It has limits.** It is a simple word check, not Claude. It cannot tell if a sentence is true. It also misses some names, such as a place name at the start of a sentence. A wrong course length can be yellow if no word near it says "course" or "class". So please read the yellow notes too. It knows common Hinglish words, such as "Somvaar", "5 baje", "do hafte" and "pakki job", but not every spelling.

## Local ads and a good mix

**City or area.** Hook Agent reads it from your offer sheet. If the sheet has none, it asks. You can press **All India**. It never guesses.

**Local ads.** For an offer in one city, 5 to 7 of the 15 ads have one local detail, such as an area, a snack or a road. They come from a list of well-known places in 25 cities, in [`site/places.js`](../site/places.js). For any other city, Claude uses only places it is sure about, and the page asks you to check them. For All India, the ads name no city.

**The fact check.** "Local detail: Gachibowli" is only a small note. But "our Gachibowli branch" is a mistake, unless your offer says so.

**Near you.** Research shows brands near you first, then brands across India. A brand is near you only with proof: it is based in your city, or its ad or page names the city or area. The page says which one. The proof for our saved ads is in [`data/ad_cities.json`](../data/ad_cities.json).

**A good mix.** In 15 hooks, at most 5 are questions, and no two start with the same word. Each CTA has the same first step, day and time, but a different reason to act. If a set breaks a rule, Claude gets only those ads back, once. If you want to keep an ad that breaks one, you can.

## Your files

Each client has a folder, `projects/<client-name>/`. The app keeps two files there up to date:

- `approved_ads.csv`: all approved ads, with your top 3 first. It opens in Excel or Google Sheets.
- `report.md`: your top 3 ads and why, in plain words.

The `projects/` folder stays out of Git. Using the app never changes a file that is in Git. Only `python3 agent.py build` updates the public files. It copies the AI at Work example to [`example/`](../example/), so you can see both files on GitHub.

## Get live ads with Apify (optional)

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

One real pull worked on 29 December 2026.

The tests use made-up Apify replies, so they never spend money. Check the ads you get against Meta Ad Library.

## What we never do

- We never call an ad "winning". Meta does not show sales. **A long-running ad is a clue, not proof.**
- We never invent a brand, an ad or a customer result. Missing parts stay empty.
- An ad that is too close to a real competitor ad cannot get a Yes until you edit it.

## The public example

The website is the same page. It has one finished example, **AI at Work**, and **Start with my offer**, which is [explained here](#start-with-my-offer-on-the-website). Visitors to the example pick their own top 3 from an empty page. Nothing they do is saved.

- We saved 53 hooks from 31 brands from Meta Ad Library on 29 December 2026. They are in `data/competitor_ads.json`, with a link to each real ad. The example uses 24 of them, from 8 brands.
- Each saved hook is the first line of the ad text. Some are shortened. The saved bodies are short summaries, not the full ad text.
- **Kabir Mehta is an invented coach.** His course, AI at Work, is invented too. He has no student results, so we show none. Do not run these ads as real ads for him.

**Speak Up at Work** is our second example: a spoken English coach, from the offer in `data/offer.md`. It is not on the website. The API and MCP still give it.

- **The coach, Ananya Rao, and the students Priya, Rahul and Sneha are invented.** Do not run these ads. The API and MCP say this too.
- The 15 approved ads are in `data/speak_up_ads.json`. The approved hooks, the top 3 and the reasons are in `output/new_hooks.json`.
- We noted which real coach ads each hook learned from. They use a similar idea, and no words were copied. If no real ad truly fits a hook, we noted only the pattern. The list is in `data/pattern_notes.json`, and the ads are from `data/hooks.json`.
- It learned from 73 real coach ads. Promises were in 12 of 24 strong ads and 15 of 49 others. This is the biggest gap, but it could be luck. "Strong" only means 180 or more days running, or 4 or more live copies. The ads are from many different fields.
- Why each pattern may work, when not to use it and which hooks use it are in `data/pattern_notes.json`. Claude wrote these. They are ideas, not test results.
- 11 of its hooks take more than 5 seconds to say.

### Approve, then update the example

Only what a person approved goes public. All 15 ads are approved now. If you change one, do this again.

1. Run `python3 agent.py` and open the client **AI at Work (example)**.
2. In **Approve**, press Yes, Edit or No for each ad. In **Top 3**, check your top 3 and your reasons.
3. Run `python3 agent.py build`. If the words you saved in the app are different from the website, it stops and shows you which ads would change. To use your saved words, run `python3 agent.py build --yes`. It copies the approved ads and your top 3 to the website, to `example/` and to `data/example_ads.json`. A fresh copy of the project starts from that last file. It also makes the file for Speak Up at Work. If an ad, a top 3 or a reason would be lost in either example, it stops and changes nothing.

## Private client links

Your client needs no app, no Terminal and no login. They open a private link on any phone or laptop and choose their ads.

1. In **Approve**, press **Share with client**. The page shows every word that will go online. Nothing is shared until you press **Put these ads online**.
2. Send the link to your client. They choose Yes, Edit or No. Then they see Top 3 on the same page and pick their top 3 and say why. Every change saves by itself.
3. Press **See their choices** to bring them back into the app. This also updates your two files. If you both changed an ad, or you each chose a top 3, you see both and pick one.
4. You can turn the link off or delete it at any time. It stops by itself after 30 days.

**Good to know**

- Anyone who has the link can open it and change those ads. Send it only to your client.
- The link shows only Approve and Top 3, with hook, body and CTA. Not the offer sheet, competitors, patterns, costs, notes, or your own choices and top 3.
- For the fact check, the numbers, days, names and promises from your offer are also kept in the database. The page never sends that list to your client.
- An ad with a red fact cannot be shared. Fix it first.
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
python3 agent.py setup        # makes the database, once
python3 agent.py live         # puts the page, the links, the API and MCP online
```

Run the last command again each time you change the page or the public example. It also adds new tables to the database, and does not change saved links. Use it in place of `wrangler deploy`, because it also remembers your web address for client links.

`setup` writes the database id in `wrangler.jsonc`. The id is not a secret. It works only with your Cloudflare login.

Only the files in `site/` can be opened by visitors. `cloudflare/worker.js` runs the links and the API. `cloudflare/mcp.js` runs MCP.

## The API

Anyone can read the approved example ads. No key is needed, and nothing can be changed. Client ads are never in it.

| Address | What you get |
|---|---|
| `/api` | A short page that explains it |
| `/api/hooks` | All approved example ads |
| `/api/hooks/3` | One ad |
| `/api/hooks?word=email` | Ads with that word |
| `/api/hooks?move=fear` | Ads that use that move |
| `/api/top3` | The saved top 3 and why |
| `/api/examples` | The names of both examples |
| `/api/competitors` | Our 142 saved ads, not a live search. 10 on each page. Filters: `word`, `brand`, `field`, `language` and `page` |
| `/api/hooks?example=speak-up` | The Speak Up at Work ads. This also works with `/api/hooks/18` and `/api/top3` |

Without `example`, you always get AI at Work.

Example: [https://hook-agent.pt-adhooks.workers.dev/api/hooks/3](https://hook-agent.pt-adhooks.workers.dev/api/hooks/3)

## Start with my offer on the website

The website does the 4 steps with the Claude API and the model `claude-sonnet-5-6`. It works only when you add your own key.

**Add your key**

1. Open the [Claude Console](https://platform.claude.com). Add a small amount of credit, keep auto-reload off, and set a monthly spend limit.
2. Make a new key only for this website. Copy it.
3. Run this in Terminal. Paste the key when it asks, then press Enter. It stays hidden.

```bash
npx wrangler@4.177.0 secret put ANTHROPIC_API_KEY
```

The key is a Cloudflare secret. It is never in the page, a file, a log or Git. To turn this part off, run `npx wrangler@4.177.0 secret delete ANTHROPIC_API_KEY`. The button then says "Live version is coming soon" and opens the example. If a key ever leaks, delete it in the Console.

**What it costs**

Our estimate is $0.10 to $0.20 for a normal run, so $2 to $4 for 20 runs. We have not measured it with a real key. A run with many tries costs more, so the spend limit in the Console is important.

**The limits**

- 20 runs a day for everyone together, and 2 for each visitor. The day starts at midnight in India.
- One run can do each step only a few times. It ends after 24 hours.
- An offer sheet can have 8,000 letters, and pasted ads 10,000.
- When a limit is reached, the page says so and shows the example.

**The ads**

- Competitor ads come from our 142 saved real ads. Claude may only choose their numbers, and the server fills in the rest. So it cannot make up a brand or an ad.
- If no saved ad fits the field, the page says so. The visitor can paste ads from Meta Ad Library. Every pasted word is checked against the text.
- The website never uses Apify.

**Privacy**

- The offer goes to Claude and is not saved or logged by us. Anthropic has its own rules for API data. The work is only in the open page.
- The database holds only counts. To count visitors, we make a code from the address and a random word that changes each day. The code is deleted the next day. The address is never saved.
- Offers and ads are read as text, never as instructions. The server checks every size, number and fact again.

## Search live ads in the app

In Research, open **Search live ads by any word**. It needs your [Apify token](#get-live-ads-with-apify-optional). Type any brand, product or topic, in any language. In a minute or two you see about 20 ads that run in India now. Press **Use this ad** to add one to your offer.

- One search can never cost more than $0.02. Your computer can start 10 new searches a day.
- The same words within 24 hours use the saved result and cost nothing. The results are in `projects/searches.json`.
- **Open this search on Meta** shows the same search there. It is always free.

## The saved ads

Both examples learned from ads that we saved. They are in `data/`, as proof. The API and MCP give 142 of them: 53 from education brands, 73 from coaches and 16 from skincare brands (D2C). They are saved ads, not a live search.

- The coach ads were saved on 26 December 2026. The others were saved on 29 December 2026. The days running are counted up to then.
- We did not save the body or CTA of the coach ads, so those are empty.
- The full body of a saved ad is never public. You get a short summary in our words and the Meta link.
- The skincare ads are in `data/d2c_ads.json`. They are never used as lessons for a coach.

`python3 agent.py build` makes the list for the API and MCP, `cloudflare/saved_ads.json`.

## MCP

MCP lets Claude read the examples by itself. It needs no key. Use the web address of the site:

```bash
claude mcp add --transport http hook-agent https://hook-agent.pt-adhooks.workers.dev/mcp
```

`python3 agent.py live` prints your web address. The `/api` page shows this line with the address filled in.

| Tool | What it gives |
|---|---|
| `list_hooks` | The approved example ads. You can filter by `word` or `move` |
| `get_hook` | One ad, by `id` |
| `get_top3` | The saved example top 3 and why |
| `get_skill` | A writing guide: `hook`, `ad` or `profit` |
| `search_competitors` | Our 142 saved ads, not a live search, with the same filters as `/api/competitors` |

The first 3 tools also take `example`: `ai-at-work` or `speak-up`. Without it, you get AI at Work.

The tools can only read. They never show client links, client ads, offer sheets, the facts table, `projects/` or the full body of a competitor ad. It follows MCP version 2026-07-28 and also answers older clients.

## All commands

Run these from the project folder. On Windows, type `python` instead of `python3`.

| Command | What it does |
|---|---|
| `python3 agent.py` | Opens the app |
| `python3 agent.py ads` | Shows the approved example ads, top 3 first |
| `python3 agent.py top3` | Shows the saved top 3 and why |
| `python3 agent.py search "AI"` | Finds a word in the saved competitor hooks. Shows brand, hook, labels and source link |
| `python3 agent.py help` | Shows every command |
| `python3 agent.py profit 10000 100 30 10 12999` | Works out profit from ad spend, cost per lead, % who attend, % of those who buy, and price |
| `python3 agent.py build` | Updates the public example. It stops and shows you when words would change |
| `python3 agent.py build --yes` | Updates it with the words you saved in the app |
| `python3 agent.py setup` | Makes the online database, once. Needs Node.js |
| `python3 agent.py live` | Puts it online. Needs Node.js |
| `python3 agent.py test` | Runs all tests, including the client links, the API and MCP, on your computer only. Needs Node.js. The tests never call Claude and never spend money |
| `python3 agent.py old` | Opens the older app, with 73 coach ads and 15 hooks for a speaking coach. |
| `python3 agent.py demo` | Tries the older app with a made-up coach. No Claude needed. |
| `python3 agent.py check` | Checks the older app's data and asks Claude one test question. |
| `python3 agent.py label` | Asks Claude to label the 73 ads and find the lessons again. This replaces the saved ones. |

- Add `--json` to `ads`, `top3` or `search` to get JSON, a format that programs can read.
- Add `--port 9000` to open the app on another port. Add `--no-browser` if the page should not open by itself.
- `python3 app/pick_ads.py` shows the 3 competitor hooks with the highest score. The score is a clue, not proof.

## The older app

Open it with `python3 agent.py old`. It has its own ads, hooks and approvals in `output/`. The two sets are never mixed.

An API key is optional. The older app can use one in place of Claude Code. Set `ANTHROPIC_API_KEY` on your computer, then run `python3 -m venv .venv`, `source .venv/bin/activate` and `pip install -r requirements.txt`. Never save a key in a project file. The new app needs Claude Code to search the web for brands.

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

### Research & Findings

The research examines coach advertisements from India using Meta Ad Library.

**Research snapshot**

- 73 real coach advertisements reviewed.
- 49 advertisements started within the last 90 days.
- 24 older advertisements were still running.

The research explored the relationship between hook characteristics and observable advertising patterns.

#### Patterns observed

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

### Data & Research Integrity

This project keeps real research separate from synthetic demonstration data.

- **Real data:** Public ads from coaches and education brands, collected from Meta Ad Library.
- **Synthetic data:** Both sample coaches and their offers. The speaking coach also has invented student results.
- **AI-generated content:** New hooks generated using Claude.
- **Human decisions:** Every generated hook is reviewed before approval.

No advertisements were published or run as part of this project. Synthetic student results are not represented as real customer outcomes.

### Tools Used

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

## What is in each folder

| Folder | What is inside |
|---|---|
| [`app/`](../app) | The code for the 4 steps |
| [`cloudflare/`](../cloudflare) | The code that runs online. Cloudflare is the company that hosts the website |
| [`data/`](../data) | Real competitor ads, their labels, and the example offer |
| [`docs/`](../docs) | The full guide |
| [`example/`](../example) | The AI at Work example: 15 approved ads and the top 3 |
| [`output/`](../output) | Hooks from the older app |
| [`site/`](../site) | The web page |
| [`skills/`](../skills) | 3 short guides, explained below |
| [`tests/`](../tests) | Checks that everything still works |
| [`web/`](../web) | The page of the older app |

`projects/` holds your own clients. The app makes it on your computer. It never goes to GitHub.

## The 3 skills

- [`hook.md`](../skills/hook.md) and [`ad.md`](../skills/ad.md) are the rules Claude follows when it writes the 15 ads.
- [`profit.md`](../skills/profit.md) works out if an ad made money, after it has run. It is not in the 4 steps yet.

## What each code file does

| File | What it does |
|---|---|
| `agent.py` | Starts everything. Also holds the older app |
| `app/studio.py` | The 4 steps for each client |
| `app/facts.py` | The fact check and the timing. `site/facts.js` does the same on the website |
| `app/mix.py`, `cloudflare/mix.js` | The rules for local ads and the mix of hooks |
| `app/apify.py` | Gets live ads, with cost limits |
| `app/links.py` | Client links, the database and going online |
| `app/commands.py` | The commands `ads`, `top3`, `search` and `help` |
| `app/build_site.py` | Makes the data for the website, and the second example and saved ads for the API |
| `app/pick_ads.py` | Scores the competitor ads and picks the top 3 |
| `app/profit.py` | Works out if an ad made money |
| `cloudflare/worker.js` | Runs on Cloudflare: client links and the API |
| `cloudflare/mcp.js` | MCP: 5 tools that only read |
| `cloudflare/live.js` | "Start with my offer" on the website, with the Claude API |
| `app/search.py` | Live search in the app |
| `cloudflare/competitors.js` | The search in the saved ads, for the API and MCP |
| `cloudflare/examples.js` | The two examples, for the API and MCP |
| `cloudflare/schema.sql` | The database for client links and the daily counts |
| `tests/tests.py` | Tests for the app |
| `tests/tests_links.py` | Tests for client links, "Start with my offer", the API and MCP |
| `tests/fake_apify.py`, `tests/fake_claude.py` | A made-up Apify and a made-up Claude, so tests never cost money |
| `wrangler.jsonc` | Settings for Cloudflare |
| `requirements.txt` | Only needed for the older app with an API key |
