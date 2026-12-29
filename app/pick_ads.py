"""Pick which competitor hooks to learn from first.

Score out of 100. It is a clue, not proof: Meta does not show sales.
  40  how long the hook has been running   (full marks at 90 days)
  40  how many live copies use the hook     (full marks at 10 copies)
  20  how close it is to our sample coach   (fit: 2 = AI skills for working people,
                                              1 = another career course, 0 = far)
Then it takes the best hook from each brand, so one brand cannot fill the list.

Run:  python3 app/pick_ads.py      top 3
      python3 app/pick_ads.py 5    top 5
"""
import json, sys
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "competitor_ads.json"
WEIGHTS = {"time": 40, "copies": 40, "fit": 20}


def score(ad, weights=WEIGHTS):
    seen = date.fromisoformat(ad["seen_on"])
    days = max((seen - date.fromisoformat(a["started"])).days for a in ad["ads"])
    copies = sum(a["copies"] for a in ad["ads"])
    parts = {"time": weights["time"] * min(days, 90) / 90,
             "copies": weights["copies"] * min(copies, 10) / 10,
             "fit": weights["fit"] * ad["fit"] / 2}
    return {**ad, "days": days, "copies": copies,
            "score": round(sum(parts.values())),
            "why": {k: round(v) for k, v in parts.items()},
            "_exact": sum(parts.values())}


def rank(ads, weights=WEIGHTS):
    return sorted((score(a, weights) for a in ads), key=lambda a: (-a["_exact"], a["id"]))


def pick(ads, n=3, weights=WEIGHTS):
    chosen, brands = [], set()
    for ad in rank(ads, weights):
        if ad["brand"] not in brands and len(chosen) < n:
            chosen.append(ad)
            brands.add(ad["brand"])
    return chosen


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    for i, ad in enumerate(pick(json.loads(DATA.read_text(encoding="utf-8")), n), 1):
        w = ad["why"]
        print(f'{i}. {ad["brand"]}  {ad["score"]}/100  ({ad["days"]} days, {ad["copies"]} live copies)')
        print(f'   {ad["hook"]}')
        print(f'   time {w["time"]} + copies {w["copies"]} + fit {w["fit"]}\n')
