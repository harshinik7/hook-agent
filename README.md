# Hook Agent

You tell Hook Agent what you sell. It studies real ads from your competitors and writes 15 new ads for you.
You say Yes or No to each ad, then pick your best 3.

## Try it

**[Open the website](https://hook-agent.pt-adhooks.workers.dev)**

It shows two finished examples that you can click through: **AI at Work** and **Speak Up at Work** (a spoken English coach). Nothing you do there is saved.

[![The Create step, where you say Yes, Edit or No to each ad](site/app.webp)](https://hook-agent.pt-adhooks.workers.dev)

This is the Create step. The yellow note is the fact check. It asks you to look at anything that is not in your offer.

## How it works

1. **Research:** you fill in a short form about your product. Claude (an AI) finds your competitors. You paste in their ads, or get them with Apify (see [Good to know](#good-to-know)).
2. **Strategy:** you see what those ads have in common, and 3 to 5 ideas for your own ads.
3. **Create:** you get 15 ads. Press Yes, Edit or No for each one.
4. **Launch:** you pick your top 3, say why, and copy or download your ads. Hook Agent does not publish them.

Each ad has 3 parts: a **hook** (the first line), a **body** (the main text) and a **CTA** (what to do next).

## Run it on your computer

You need:

- A Mac, and its Terminal app. This is where you type commands. (On Windows, type `python` in place of `python3`.)
- [Python](https://www.python.org/downloads/) 3.9 or newer. It runs the app.
- [Claude Code](https://code.claude.com/docs/en/overview). It finds the brands and writes the ads. Type `claude` once and log in.

Then copy these lines into Terminal:

```bash
git clone https://github.com/harshinik7/hook-agent
cd hook-agent
python3 agent.py
```

The app opens in your browser. Only you can see it. To stop it, press Control and C in Terminal.

## What is in each folder

| Folder | What is inside |
|---|---|
| [`app/`](app) | The code for the 4 steps |
| [`cloudflare/`](cloudflare) | The code that runs online. Cloudflare is the company that hosts the website |
| [`data/`](data) | Real competitor ads, and the example offer |
| [`docs/`](docs) | The full guide |
| [`example/`](example) | The AI at Work example: 15 approved ads and the top 3 |
| [`output/`](output) | Hooks from the older app |
| [`site/`](site) | The web page |
| [`skills/`](skills) | 3 short guides, explained below |
| [`tests/`](tests) | Checks that everything still works |
| [`web/`](web) | The page of the older app |

[`agent.py`](agent.py) starts everything. [`PROMPTS.md`](PROMPTS.md) has every prompt used to build this.
Your own clients are saved in `projects/`. The app makes that folder on your computer. It never goes to GitHub.

## The 3 skills

- [`hook.md`](skills/hook.md) and [`ad.md`](skills/ad.md) are the rules Claude follows when it writes the 15 ads.
- [`profit.md`](skills/profit.md) works out if an ad made money, after it has run. It is not in the 4 steps yet.

## Commands

| Command | What it does |
|---|---|
| `python3 agent.py` | Opens the app |
| `python3 agent.py ads` | Shows the 15 example ads |
| `python3 agent.py top3` | Shows the top 3 and why |
| `python3 agent.py search "AI"` | Finds a word in the competitor hooks |
| `python3 agent.py profit 10000 100 30 10 12999` | Works out profit from ad spend, cost per sign-up, % who come, % who buy, and price |
| `python3 agent.py test` | Runs all tests. Needs [Node.js](https://nodejs.org) |
| `python3 agent.py help` | Shows every command |

## API and MCP

- **API:** a web link that gives the example ads to other programs. Try [one ad](https://hook-agent.pt-adhooks.workers.dev/api/hooks/3), [both examples](https://hook-agent.pt-adhooks.workers.dev/api/examples), or read [how it works](https://hook-agent.pt-adhooks.workers.dev/api).
- **MCP:** a way for Claude to read the example ads by itself. Run this once in Terminal, then ask Claude for the top 3:

  `claude mcp add --transport http hook-agent https://hook-agent.pt-adhooks.workers.dev/mcp`

## Good to know

- The courses, the coach and the students in the examples are invented. Please do not run these ads.
- An ad that has run for a long time is a clue, not proof. Nobody outside the brand can see its sales.
- Our ads have not run yet, so we have no results.
- Live ads come through Apify, an outside service that collects public ads. It is optional and can cost money. One real pull brought 26 ads.

More details: [client links, Apify, the fact check, putting it online and the older app](docs/guide.md).

## What I would build next

- A results step after Launch that uses `profit.md`, to show which ads made money.
- A website version where you can use your own offer. It is planned, but not built, because each run costs money. For now, [run the free app on your computer](#run-it-on-your-computer).
