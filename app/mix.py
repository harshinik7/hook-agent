"""Rules for a whole set of ads: local details and a good mix. cloudflare/mix.js has the same rules for the website. A test compares the two.

problems() says what to change in each new ad. Claude gets those ads back once.
"""
import re

import facts

LOCAL, QUESTIONS, SAME_PLACE = (5, 7), 5, 2
STYLES = {"question": "a question", "statement": "a short statement", "story": "a small story", "surprise": "a surprise", "callout": "a direct call to one kind of person", "contrast": "\"not this, but that\""}
HURRY = re.compile(r"\b(?:hurry|last chance|act now|filling fast|going fast|selling out|almost full|before it'?s (?:too late|gone)|don'?t miss out|ends (?:today|tonight|soon)|today only|only today|offer ends|jaldi karo|jaldi karein)\b", re.I | re.A)


def words(text):
    return re.findall(r"[^\W_]+", facts.tidy(text).lower())


def when_of(text):
    """The days and times in a text. "11 AM" and "11 baje" are the same here."""
    keys = [k for k, *_ in facts.read(facts.tidy(text))]
    return [k if k.startswith("day ") else "time " + re.sub("[ap]$", "", k.split(" ")[1]) for k in keys if re.match("(day|time|clock) ", k)]


def local_words(ad):
    """The local words Claude says it used, when they are really in the hook or body."""
    said = facts.tidy(ad.get("local"))
    return said if len(said) > 2 and said.lower() in facts.tidy(f"{ad['hook']} {ad['body']}").lower() else ""


def used(ad, offer, cities, known):
    """The local details and the wrong places of one ad."""
    text = facts.tidy(f"{ad['hook']} {ad['body']}")
    every = facts.tidy(f"{text} {ad['cta']}")
    mine = {n.lower() for k in cities for n in facts.CITY[k]["names"]} | {f.lower() for k in cities for d in facts.CITY[k]["areas"] for f in facts.forms(d[0])}
    found = list(dict.fromkeys(d[0] for d in facts.details_in(text, cities)))
    city = facts.tidy(offer.get("city"))
    if city and not cities and not facts.all_india(city) and local_words(ad):   # a city that is not in our list
        found = [local_words(ad)]
    wrong = [p for p in facts.places_in(every) if p.lower() not in mine and not all(w in known for w in re.split("[ -]", p.lower()))]
    said = local_words(ad) if cities else ""
    if said and re.match("[A-Z]", said) and not facts.details_in(said, cities) and not facts.places_in(said) and not all(w in known for w in re.split("[ -]", said.lower())) and not facts.tidy(ad["hook"]).startswith(said) and not facts.tidy(ad["body"]).startswith(said):
        wrong.append(said)
    return {"found": found, "wrong": list(dict.fromkeys(wrong))}


def problems(ads, offer, keep=()):
    """One list of problems for each ad in ads. keep: ads a person already said Yes to. They count, but they never change."""
    out, cities, city = [[] for _ in ads], facts.cities_of(offer.get("city")), facts.tidy(offer.get("city"))
    known, everyone, first = set(facts.facts_of(offer)["words"]), [*keep, *ads], len(keep)
    seen = [used(a, offer, cities, known) for a in everyone]
    local = bool(city) and not facts.all_india(city)
    where = " and ".join(facts.CITY[k]["name"] for k in cities) or city

    def add(n, text):
        if n >= first:
            out[n - first].append(text)
    # places
    count, near = {}, []
    for n, one in enumerate(seen):
        for place in one["wrong"]:
            add(n, f"{place} is not a place we know in {where}. Take it out." if local else f"This offer is for all of India. Take out {place}.")
        for place in one["found"]:
            count[place] = count.get(place, 0) + 1
            if count[place] > SAME_PLACE:
                add(n, f"{place} is already in {SAME_PLACE} other ads. Use another local detail.")
        if one["found"]:
            near.append(n)
    if local:
        for n in near[LOCAL[1]:]:
            add(n, "Too many ads are local. Make this one general, with no local detail.")
        lack = LOCAL[0] - len(near)
        for n in [n for n in range(len(everyone) - 1, first - 1, -1) if n not in near][:max(0, lack)]:
            add(n, f"Too few ads are local. Put one local detail of {where} in the hook or body, where it fits this reader.")
    # the mix of hooks
    asks = [n for n, a in enumerate(everyone) if "?" in a["hook"]]
    for n in asks[QUESTIONS:]:
        add(n, "Too many hooks are questions. Make this hook a statement, with no question mark.")
    starts = set()
    for n, a in enumerate(everyone):
        start = (words(a["hook"]) or [""])[0]
        if start in starts:
            add(n, f"Another hook also starts with \"{start}\". Start with a different word.")
        starts.add(start)
    if len(everyone) >= 10:
        kinds = {}
        for n, a in enumerate(everyone):
            kinds.setdefault(a.get("style") or "", []).append(n)
        for style in [s for s in STYLES if s not in kinds]:
            for rows in sorted(kinds.values(), key=lambda r: -len(r)):
                if len(rows) > 1 and rows[-1] >= first:
                    add(rows.pop(), f"No hook is {STYLES[style]} yet. Rewrite this hook as {STYLES[style]}, with style \"{style}\".")
                    break
    # the CTAs
    facts_of_step = when_of(offer.get("first_step_more"))
    days, times = ([k for k in facts_of_step if k.startswith(s)] for s in ("day ", "time "))
    before, offered = [], " ".join(facts.tidy(v) for v in offer.values())
    for n, a in enumerate(everyone):
        cta = set(words(a["cta"]))
        if any(len(cta & b) / (len(cta | b) or 1) > 0.8 for b in before):
            add(n, "Another ad has nearly the same CTA. Keep the step, day and time, but give a different reason to act.")
        before.append(cta)
        for m in HURRY.finditer(facts.tidy(f"{a['hook']} {a['body']} {a['cta']}")):
            if m[0].lower() not in offered.lower():
                add(n, f"\"{m[0]}\" is a false hurry. Take it out.")
        has = set(when_of(a["cta"]))
        if (days and not has & set(days) or times and not has & set(times)) and re.fullmatch(r"[\x00-\x7f‘’“”–—₹]*", a["cta"]):
            add(n, f"The CTA must say the day and time: {facts.tidy(offer['first_step_more'])[:120]}")
    return out


def how_to(offer, keep=(), need=15):
    """The words Claude gets about local details, the mix and the CTAs."""
    cities, city = facts.cities_of(offer.get("city")), facts.tidy(offer.get("city"))
    have = sum(bool(used(a, offer, cities, set())["found"]) for a in keep)
    low, high = max(0, min(LOCAL[0] - have, need)), max(0, min(LOCAL[1] - have, need))
    if not city or facts.all_india(city):
        place = f"""This offer is for all of India. Do not name any city, area, road or local place anywhere. local is always ""."""
    else:
        rest = f"""Put one real local detail in the hook or body of {low} to {high} of these ads, where it fits this reader and this offer: an office area for office staff, a student area for students, a snack for a break. If no detail fits an ad, leave it out. Each detail may be in at most {SAME_PLACE} ads. The other ads stay general, with no place, food or habit from one city.
  A local detail is only about the reader's own day. Never say or hint that the business has a branch, a class, students or customers in a place, unless the offer says so. Never put a place in the CTA, unless it is in the offer.
- local: the local detail in this ad, copied exactly from its hook or body, or ""."""
        if cities:
            table = "; ".join(f"{facts.CITY[k]['name']}: " + ", ".join(f"{facts.forms(d[0])[0]} ({d[1]})" for kind in ("areas", "food", "life") for d in facts.CITY[k][kind]) for k in cities)
            place = f"""Use only details from this list. It says who each one fits. {table}.
  {rest}"""
        else:
            place = f"""The offer is for the city or area in the offer. Use only its areas, roads, food, weather or daily habits that you are sure are real and well known there. If you are not sure, leave it out.
  {rest}"""
    return f"""- Local details. {place}
- style: the kind of hook. question; statement: a short plain line; story: a small scene; surprise: something they do not expect; callout: a direct call to one kind of person; contrast: "not this, but that". Use every style at least once. Together with the ads already used, at most {QUESTIONS} hooks may have a question mark.
- Start every hook with a different first word.
- Every CTA uses the same true first step, with its day and time if the offer has them, but gives a different reason to act. No false hurry, such as "last chance" or "only a few seats left"."""
