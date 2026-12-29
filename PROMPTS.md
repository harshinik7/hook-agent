# Prompts

Every prompt for growing the Hook Agent, saved word for word.

## 2026-12-29, prompt 1

````text
You are helping me grow my Hook Agent into an ad library for coaches and D2C brands. Read README.md, agent.py, web/index.html and the data folder first. Explain your plan in simple words and wait for my OK.

Rules:
- Do one step at a time. Test it, tell me what changed in simple words, then wait for my OK.
- Never delete or change my approved hooks in the output folder.
- Never invent ads, competitors or results. If data is missing, leave it empty and tell me.
- Never put API keys or passwords in any file.
- Keep the page very simple. Keep all tests passing.
- Save every prompt I give you, word for word, in PROMPTS.md.
- Do not commit, push or deploy until I say yes.

Step 1. Ad parts: each ad should have a hook (first 0-5 seconds of the video), a body and a CTA. Our current hooks are the first line of ad text, not spoken words, so label them that way. Add a simple form where I paste an ad's text or video words, its link, the brand and start date. Claude splits it into hook, body and CTA. I check it before it saves.

Step 2. Competitors: let me filter ads by brand, niche and language, and search them.

Step 3. Micro skills: make three short files in a skills folder.
- hook.md: how to write a good hook, using our findings.
- ad.md: how to write a full ad with hook, body and CTA.
- profit.md: ask for ad spend, cost per lead, % who attend, % who buy and price. Work out sales, profit and cost per buyer. Show the maths. Never guess a number.

Step 4. Public page: make a version for Cloudflare Pages that shows the ads, lessons, my approved hooks and top 3. Visitors can try Yes, Edit and No, saved only in their own browser. It must not call Claude or need a key.

Step 5. API: on the same site, add read-only links /api/hooks (with niche, brand and language filters) and /api/approved.

Step 6. Command line and MCP: let me search hooks from the terminal, and add a small local MCP server with tools to search hooks, get approved hooks and calculate profit. Show me how to connect it and check it with /mcp.

Step 7. Update README.md in very simple words. Then guide me through putting it on Cloudflare, one step at a time.

Start by reading the files and showing me the plan.
````

## 2026-12-29, prompt 2

````text
Update the plan with these changes. Show me the new plan in simple words and wait for my OK.

One Cloudflare Worker should run everything on one public link:
- /      the website
- /api   read-only links: /api/hooks, /api/hooks/:id, /api/approved, /api/insights. Add filters for niche, brand and language, clear error messages, and a simple docs page at /api.
- /mcp   an online, read-only MCP server that Claude can connect to by link. Tools: search_hooks, get_approved_hooks, get_insights, calculate_profit.
The website, API and MCP must all use the same data. No Claude calls, no keys, nothing that can change my data. Check every input. Test all three on my Mac before we deploy.

New design. Make it feel premium, calm and refined, inspired by the style of Apple and Tesla websites. Do not copy their logos, images, fonts files or text.
- One big clear message at the top, lots of empty space, large bold type, very few words.
- Liquid glass only for floating parts: the top bar, filters and Yes / Edit / No buttons. Use soft blur, a thin light edge and a gentle shadow. Keep main text on solid backgrounds so it is easy to read.
- One accent colour. Light and dark mode.
- The approve screen is the star: one hook, very large, centred, with smooth card movement. Keep the Y, E and N keys and Undo.
- Show the lessons as simple visuals with one short sentence each.
- Show where the data came from and that results are clues, not proof.
- Smooth, short animations. Turn them off for people who prefer less motion.
- Works well on phones, fast to load, easy to use with a keyboard, strong text contrast.
- No fake numbers, fake reviews or filler text.

First build only the home screen and approve screen. Open them in the browser, check them at phone and laptop size, fix what looks wrong, then show me before you build the rest.
````

## 2026-12-29, prompt 3

````text
I restored my hooks. Do these in order:

1. Read the output folder again. It should show 15 approved hooks and my own saved top 3 with my reasons. Tell me the numbers you see. Never change anything in the output folder.

2. Fix README.md:
- Remove Streamlit. The page is plain HTML served by Python.
- Change outputs/ to output/.
- Replace <your-repository-url> with https://github.com/harshinik7/hook-agent.
- Remove the stray ** near the top.
- Say that python3 agent.py opens my finished hooks without a Claude login.
- Check every other line against the real code and tell me what else is wrong.

3. If the numbers in 1 are right, the plan is OK. Start step 1 of the plan: the home and approve screens only. Show me both before you do anything else.
````

## 2026-12-29, prompt 4

````text
cd ~/Downloads/hook-agent && git add -A && git commit -m "Add first version of home and approve screens"
````

## 2026-12-29, prompt 5

````text
Not step 2 yet. First fix the README problems from your table in very simple words, then do the redesign below.
````
