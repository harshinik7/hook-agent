# Hook Agent

Paste your offer. Hook Agent studies real ads in your field and writes 15 new ads for you.
You say Yes, Edit or No to each ad, then pick your best 3.

**[Open the website](https://hook-agent.pt-adhooks.workers.dev)** and press **Start with my offer**, or look at a finished example: **AI at Work**, an AI course.

[![The Approve step, where you say Yes, Edit or No to each ad](site/app.webp)](https://hook-agent.pt-adhooks.workers.dev)

## How it works

1. **Offer:** paste your offer sheet, or fill in a short form. Claude fills in the details and names your field. You check them.
2. **Research:** see real ads from brands in your field, what each ad does, and the 3 to 5 clearest patterns.
3. **Approve:** get 15 ads. Press Yes, Edit or No. A fact check looks for anything that is not in your offer.
4. **Top 3:** pick your top 3, say why, then copy or download your ads. Hook Agent does not publish them.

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

1. Press **Start with my offer** and paste your offer sheet. Press **Fill in the details** and check them.
2. Press **Find my competitors**. Claude looks for real brands in your field.
3. Add their real ads. Press **Get ads**, which needs [your Apify token](docs/guide.md#get-live-ads-with-apify-optional) and shows the cost first. Or press **Paste ads yourself**, which is free.
4. Look at the patterns. Press **Write my 15 ads**. It takes about 2 minutes.
5. Say Yes to at least 3 ads. In **Top 3**, pick your best 3 and write why.

In the app, your offers stay in the `projects/` folder on your computer. They never go to GitHub.

## Your offer on the website

- The website does the same 4 steps with the Claude API. Your offer is sent to Claude to write your ads. We do not save it.
- Your work is only in the open page. Copy or download it before you close the page.
- Competitor ads come from our 142 saved real ads, and only when they fit your field. If none fit, the page says so and you can paste ads from Meta Ad Library.
- There are 20 runs a day for everyone together, and 2 for each visitor.
- The owner must [add a key](docs/guide.md#start-with-my-offer-on-the-website) first. Without it, the button says "Live version is coming soon".

## Our top 3 hooks

| | AI at Work | Speak Up at Work |
|---|---|---|
| 1 | Gachibowli traffic takes an hour. Your weekly report shouldn't. | Chai break pe poora issue samjha diya. Meeting mein wahi baat English mein atak gayi. |
| 2 | Never used AI? Good. No bad habits to fix. | Rahul 2 saal client calls pe chup raha. 8 weeks baad, weekly client call wahi lead karta hai. |
| 3 | Busy all day. Why does your real work start at 6 PM? | For everyone on the team call thinking, "Please, mera naam mat lena." |

A person picked these. The reasons for AI at Work are on the website, in Top 3. Speak Up at Work, a spoken English coach, is our second example. It is only in the API and MCP.

## 3 things we learned

1. **A clear promise showed the biggest gap.** 12 of 24 strong coach ads had one, and 15 of 49 others. It could be luck.
2. **A problem alone is not enough.** 12 of 24 strong coach ads named one, and 25 of 49 others. That is about the same.
3. **Few ads make starting feel easy.** Only 5 of 24 education ads did. Our AI course is for beginners, so we do this.

We learned this from 97 of our 142 saved ads: 73 from coaches and 24 from education brands. "Strong" only means the ad ran for 180 days or more, or had 4 or more live copies.

## Limits

- The courses, the coach and the students in the examples are invented. Please do not run these ads.
- A long-running ad is a clue, not proof. Nobody outside the brand can see its sales.
- Our ads have not run yet, so we have no results.
- Our saved ads cover courses, coaches and skincare. For other fields on the website, you need to paste ads.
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

- A step after Top 3 that shows which ads made money, with [`profit.md`](skills/profit.md).
- More saved ads, so the website knows more fields.
