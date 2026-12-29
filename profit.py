"""Work out if an ad made money. It never guesses a number.

  python3 profit.py SPEND COST_PER_LEAD ATTEND% BUY% PRICE
  python3 profit.py 10000 100 30 10 12999
"""
import sys
from decimal import Decimal, InvalidOperation

NAMES = ("ad spend", "cost per lead", "% who attend", "% of those who buy", "price")


def work_out(spend=None, cost_per_lead=None, attend=None, buy=None, price=None):
    """Percentages are plain numbers: 30 means 30%. Money is in whatever currency you use."""
    given = dict(zip(NAMES, (spend, cost_per_lead, attend, buy, price)))
    missing = [name for name, x in given.items() if x is None or str(x).strip() == ""]
    if missing:
        raise ValueError(f"Please give me: {', '.join(missing)}")
    n = {}
    for name, x in given.items():
        try:
            n[name] = Decimal(str(x).strip())
        except InvalidOperation:
            raise ValueError(f"{name} must be a number")
        if not n[name].is_finite() or n[name] < 0:
            raise ValueError(f"{name} must be 0 or more")
        if name.startswith("%") and n[name] > 100:
            raise ValueError(f"{name} cannot be more than 100")
    if n["cost per lead"] == 0:
        raise ValueError("cost per lead must be more than 0")

    leads = n["ad spend"] / n["cost per lead"]
    attended = leads * n["% who attend"] / 100
    buyers = attended * n["% of those who buy"] / 100
    sales = buyers * n["price"]
    result = {"leads": leads, "attend": attended, "buyers": buyers, "sales": sales, "profit": sales - n["ad spend"],
              "cost_per_buyer": n["ad spend"] / buyers if buyers else None}
    return {k: None if v is None else float(round(v, 2)) for k, v in result.items()}


def show(x):
    return "none, because nobody bought" if x is None else f"{x:,.2f}".rstrip("0").rstrip(".")


def main(args):
    if len(args) > len(NAMES):
        raise ValueError("Too many numbers. Do not put commas inside a number.")
    r = work_out(*args)
    spend, cost, attend, buy, price = args
    print(f"Leads           {spend} / {cost} = {show(r['leads'])}")
    print(f"People attend   {show(r['leads'])} x {attend}% = {show(r['attend'])}")
    print(f"Buyers          {show(r['attend'])} x {buy}% = {show(r['buyers'])}")
    print(f"Sales           {show(r['buyers'])} x {price} = {show(r['sales'])}")
    print(f"Profit          {show(r['sales'])} - {spend} = {show(r['profit'])}")
    print(f"Cost per buyer  {show(r['cost_per_buyer'])}")
    print("This is profit after ad spend only. Other costs are not included.")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except ValueError as e:
        sys.exit(str(e))
