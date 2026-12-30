# Hook Agent

You tell Hook Agent what you sell. It studies real ads from other brands and writes 15 new ads for you.
You say Yes, Edit or No to each ad, then pick your best 3.

**[Open the website](https://hook-agent.pt-adhooks.workers.dev)** to try two finished examples: **AI at Work** (an AI course) and **Speak Up at Work** (a spoken English coach). Your choices there are not saved.


[![The Create step, where you say Yes, Edit or No to each ad](site/app.webp)](https://hook-agent.pt-adhooks.workers.dev)

## How it works

1. **Research:** fill in your offer and see who else is talking to your customers. You can also use **live search**: type any brand, product or topic and see ads that run in India now.
2. **Strategy:** see what we often see in those ads, and 3 to 5 ideas for your own.
3. **Create:** get 15 ads. Press Yes, Edit or No. A fact check looks for anything that is not in your offer.
4. **Launch:** pick your top 3, say why, then copy or download your ads. Hook Agent does not publish them.

Each ad has a **hook** (the first line), a **body** (the main text) and a **CTA** (what to do next).

## Run it on your computer

You need a Mac, [Python](https://www.python.org/downloads/) 3.9 or newer, and [Claude Code](https://code.claude.com/docs/en/overview) (type `claude` once and log in). Copy these lines into Terminal:

```bash
git clone https://github.com/harshinik7/hook-agent
cd hook-agent
python3 agent.py
```

The app opens in your browser. To stop it, press Control and C in Terminal. On Windows, type `python` in place of `python3`.

## Make ads for a new offer

1. In the app, press **Start with your own product** and type your brand name.
2. Fill in the form, or paste an offer sheet. Press **Find competitors**.
3. Add real ads. Search live ads and press **Use this ad**, which needs [your Apify token](docs/guide.md#live-search). Or press **Paste ads yourself**, which is free.
4. Press **Continue to strategy**. Claude studies the ads and shows 3 to 5 ideas.
5. Go on to **Create**. Claude writes 15 ads. Say Yes to at least 3.
6. In **Launch**, pick your top 3 and write why.

Your own offers stay on your computer, in the `projects/` folder. They never go to GitHub.

## Our top 3 hooks

| | AI at Work | Speak Up at Work |
|---|---|---|
| 1 | Gachibowli traffic takes an hour. Your weekly report shouldn't. | Chai break pe poora issue samjha diya. Meeting mein wahi baat English mein atak gayi. |
| 2 | Never used AI? Good. No bad habits to fix. | Rahul 2 saal client calls pe chup raha. 8 weeks baad, weekly client call wahi lead karta hai. |
| 3 | Busy all day. Why does your real work start at 6 PM? | For everyone on the team call thinking, "Please, mera naam mat lena." |

A person picked these. The reasons are on the website, in Launch.

## 3 things we learned

1. **A clear promise showed the biggest gap.** 12 of 24 strong coach ads had one, and 15 of 49 others. It could be luck.
2. **A problem alone is not enough.** 12 of 24 strong coach ads named one, and 25 of 49 others. That is about the same.
3. **Few ads make starting feel easy.** Only 5 of 24 education ads did. Our AI course is for beginners, so we do this.

We learned this from 97 of our 142 saved ads: 73 from coaches and 24 from education brands. "Strong" only means the ad ran for 180 days or more, or had 4 or more live copies.

## Limits

- The courses, the coach and the students in the examples are invented. Please do not run these ads.
- A long-running ad is a clue, not proof. Nobody outside the brand can see its sales.
- Our ads have not run yet, so we have no results.
- Live search can start 10 new searches a day on the website, because each one costs money. After that, a button opens the same search on Meta.
- The fact check compares words and numbers. It cannot tell if a sentence is true, so please read each ad.

## API and MCP

Both are free, need no key and can only read.

- **API:** gives the ads to other programs. Try [one ad](https://hook-agent.pt-adhooks.workers.dev/api/hooks/3), [saved competitor ads](https://hook-agent.pt-adhooks.workers.dev/api/competitors) or [how it works](https://hook-agent.pt-adhooks.workers.dev/api).
- **MCP:** lets Claude read them by itself. Run this once in Terminal, then ask Claude for the top 3:
  `claude mcp add --transport http hook-agent https://hook-agent.pt-adhooks.workers.dev/mcp`

## Commands

| Command | What it does |
|---|---|
| `python3 agent.py` | Opens the app |
| `python3 agent.py top3` | Shows the top 3 and why |
| `python3 agent.py search "AI"` | Finds a word in the real hooks |
| `python3 agent.py test` | Runs all tests. Needs [Node.js](https://nodejs.org) |
| `python3 agent.py help` | Shows every command |

More: [the full guide](docs/guide.md) and [every prompt we used](PROMPTS.md).

## What I would build next

- A step after Launch that shows which ads made money, with [`profit.md`](skills/profit.md).
- A website version for your own offer. It is planned, but not built, because each run costs money.
