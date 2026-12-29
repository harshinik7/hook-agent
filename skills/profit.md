# Profit skill

## What it does

Shows if an ad made money. It works out leads, buyers, sales, profit after ad spend, and cost per buyer.

## What it needs from you

1. Ad spend: how much you paid for ads
2. Cost per lead: how much one sign-up cost
3. % who attend: out of 100 sign-ups, how many came
4. % of those who buy: out of 100 people who came, how many bought
5. Price: what one buyer pays

## Steps

1. Ask for all 5 numbers. If one is missing, ask again. Stop until you have it.
2. Run this from the project folder, with the numbers in the same order and no commas inside them:

   `python3 agent.py profit SPEND COST_PER_LEAD ATTEND BUY PRICE`

3. Show every line of the maths, not only the answer:
   - Leads = ad spend ÷ cost per lead
   - People who attend = leads × % who attend
   - Buyers = people who attend × % who buy
   - Sales = buyers × price
   - Profit after ad spend = sales − ad spend
   - Cost per buyer = ad spend ÷ buyers
4. Say in one sentence if it made or lost money.

## Rules

- Never guess a number. Do not use an "average" from the internet.
- Always say: "Other costs are not included." Examples are tools, team, tax and refunds.
- If nobody bought, there is no cost per buyer. Say so.
- Buyers can come out as a part, like 2.5. That is an average, not a real person. Say so.
- If the numbers are only a plan, say it is a plan, not a result.

## Example

These numbers are made up.

`python3 agent.py profit 10000 100 30 10 12999`

- Leads: 10,000 ÷ 100 = 100
- People who attend: 100 × 30% = 30
- Buyers: 30 × 10% = 3
- Sales: 3 × 12,999 = 38,997
- Profit after ad spend: 38,997 − 10,000 = 28,997
- Cost per buyer: 10,000 ÷ 3 = about 3,333

It made money after ad spend. Other costs are not included.
