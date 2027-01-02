"""The fact check for the Mac app. site/facts.js is the same check for the website. A test compares the two.

It looks for prices, dates, numbers, names and promises that the offer does not have. It never calls Claude.
Red ("wrong") blocks a Yes: something about the offer does not match. Yellow ("maybe" and "names") is only a warning: it may be about the reader's life.
"""
import json
import re
from pathlib import Path

WORDS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
         "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "ninety": 90}
NUM, BIG, WORD = r"\d[\d,]*(?:\.\d+)?", r"(?:\s*(k|lakhs?|crores?)\b)?", "|".join(WORDS)
# Hinglish
HINDI = {"do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5, "chhe": 6, "saat": 7, "aath": 8, "nau": 9, "das": 10, "bees": 20, "tees": 30}
DAYS = {"som": "mon", "mangal": "tue", "budh": "wed", "guru": "thu", "shukra": "fri", "shani": "sat", "ravi": "sun", "it": "sun"}
HINDI_UNITS = {"saal": "year", "mahin": "month", "haft": "week", "din": "day", "ghant": "hour", "minut": "minute", "log": "people"}
SAY, DAY = "|".join(HINDI), "|".join(DAYS)
MONTH = "jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
UNITS = {"sec": "second", "min": "minute", "hr": "hour", "yr": "year", "families": "family"}
FLAGS = re.I | re.A
FIND = [(kind, re.compile(pattern, FLAGS)) for kind, pattern in (
    ("baje", rf"(?:(subah|dopahar|shaam|raat)(?: ko| ke| mein)? )?\b(\d{{1,2}}|{SAY})(?:[:.](\d{{2}}))? ?baje\b"),
    ("din", rf"(?:\b(\d[\d,]*|{SAY})[ -]?(saal|mahin|haft|din|ghant|minut)(?:on|[aeo])?\b|\b(\d[\d,]*)\+? (log)(?:on|o)?\b)"),
    ("vaar", rf"\b({DAY})[vw]aa?r\b"),
    ("time", r"\b(\d{1,2})(?:[:.](\d{2}))?\s*([ap])\.?m\b\.?"),
    ("clock", r"\b(\d{1,2}):(\d{2})\b"),
    ("price", rf"(?:₹|\brs\.?|\binr|[$€£])\s*({NUM}){BIG}"),
    ("price", rf"\b({NUM}){BIG}\s*(?:rupees\b|rupa(?:ye|iye|y)\b|rs\b|/-)"),
    ("percent", rf"\b({NUM})\s*(?:%|percent\b|per cent\b)"),
    ("date", rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({MONTH})\b"),
    ("date2", rf"\b({MONTH})\s+(\d{{1,2}})(?:st|nd|rd|th)?\b"),
    ("month", r"\b(january|february|april|june|july|august|september|october|november|december)\b"),
    ("day", r"\b(mon|tues|wednes|thurs|fri|satur|sun)days?\b"),
    ("unit", rf"\b({NUM}|{WORD}){BIG}\+?[\s-]*(seconds?|secs?|minutes?|mins?|hours?|hrs?|days?|weeks?|months?|years?|yrs?|students?|customers?|clients?|people|learners?|family|families|seats?|reviews?|stars?|members?)\b"),
    ("number", rf"\b({NUM}|(?:{WORD})\b){BIG}(?:st|nd|rd|th)?"),
)]
PROMISES = [(key, re.compile(pattern, FLAGS)) for key, pattern in (
    ("guarantee", r"\bguarant\w*|\bpakk[aie] (?:job|naukri|results?|selection)\b|\b(?:job|naukri|results?|selection) pakk[aie]\b"),
    ("quick", r"\b(?:overnight|instant(?:ly)?|risk[- ]free|permanent(?:ly)?|cures?)\b"),
    ("free", r"\b(?:free|muft)\b"),
    ("result", r"\b(?:testimonials?|reviews?|rated|trusted by|loved by|our (?:happy )?(?:students|customers|clients|users)|(?:students|customers|clients) (?:say|love|got|saw))\b"),
    ("certificate", r"\b(?:certificat\w*|certified)\b"),
    ("refund", r"\b(?:refund\w*|money[- ]back)\b"),
    ("discount", r"\b(?:discount\w*|half price|aadhe daam)\b|%\s*off\b"),
    ("placement", r"\b(?:placements?|internships?|job (?:offer|support))\b"),
    ("seats", r"\b(?:limited|few|last) (?:seats?|spots?|slots?)\b|\b(?:seats?|spots?|slots?) (?:left|bach\w+)\b|\bkuch (?:hi )?seats?\b"),
    ("bonus", r"\bbonus(?:es)?\b"),
    ("lifetime", r"\blifetime\b"),
    ("warranty", r"\bwarrant(?:y|ies)\b"),
    ("first", r"\b(?:no\. ?1|number one|award[- ]winning)\b|#1\b"),
    ("tested", r"\b(?:clinically|dermatologist|doctor|lab)[- ](?:tested|proven|approved|recommended)\b"),
)]
# Is a number about the offer or about the reader? We look at the words next to it. When it is not clear, it is yellow.
OFFER, CLAIM, LEARN, SAVE, GAIN, SMALL, CUT = (re.compile(p, FLAGS) for p in (
    r"\b(?:(?<!of )courses?|(?<!\dth )class(?:es)?(?! \d)|webinars?|workshops?|masterclass(?:es)?|programs?|programmes?|batch(?:es)?|sessions?|lessons?|training|cohort|trial|live online|live on (?:zoom|google|youtube|instagram|facebook)|join (?:us|our|free|now|live|today|this)|join the (?:free|live|next)|register|enrol\w*|sign up|book (?:a|your|now)|reserve|seats?|spots|offer|sale|delivery|join (?:karein|karo|kijiye)|jud(?:iye|ein|o)|we (?:teach|start|meet|open|begin|deliver|cover))\b|₹|\brs\b",
    r"\b(?:joined|join kiya|trust\w*|helped|trained|served|taught|enrolled|hired|placed|passed|success\w*|doubled|tripled|our)\b",
    r"\b(?:learn|master|fluent\w*|speak (?:up|well|confident\w*|english)|become|hired|(?:got|get|land|landed) (?:a|an|the|her|his|their|your) (?:new |dream |first )?(?:job|raise|promotion)|results?|clear skin|glow\w*|seekh\w*|naukri|job (?:mil|lag)\w*|mein job)\b",
    r"\b(?:off|save|cheaper|results?)\b",
    r"\b(?:lose|lost|gain|gained|score|scored|earn|earned)\b",
    r"\b(?:every|each|on|at|by|from|this|next|only|just|in|the|and|to|till|until|for|a|an|or|ko|ke|ki|ka|se|pe|par|mein|hai|tak|har|sirf|bas|agle|is|subah|dopahar|shaam|raat)\b",
    r"""[.!?;:,]+["')\]]*\s+|\s[-–—|]\s"""))
NOT_BEFORE, NOT_AFTER = re.compile(r"\b(?:no|not|never|without|zero|koi)\s+(?:(?!only|just)\w+\s+)?$", FLAGS), re.compile(r"^\s+(?:\w+\s+)?nahi\b", FLAGS)
ALWAYS, SOME = ("seat", "review", "star", "learner", "student", "member"), ("customer", "client", "people", "family")  # units of people
KNOWN = set("i ok ai am pm rs inr cta emi faq whatsapp facebook instagram google youtube zoom monday tuesday wednesday thursday friday saturday sunday somvaar mangalvaar budhvaar guruvaar shukravaar shanivaar ravivaar itvaar january february march april may june july august september october november december".split())
FULL = ("name", "city", "language", "first_step_more", "results")  # every word here may be a name
DIGITS = {0x966 + n: str(n) for n in range(10)} | {ord("‘"): "'", ord("’"): "'", ord("“"): '"', ord("”"): '"'}


def tidy(text):
    return re.sub(r"\s+", " ", str(text or "").translate(DIGITS)).strip()


def amount(raw, big=None):
    size = 1 if not big else {"k": 1e3, "l": 1e5}.get(big[0].lower(), 1e7)
    value = {**WORDS, **HINDI}.get(raw.lower())
    value = round((float(raw.replace(",", "")) if value is None else value) * size, 2)
    return str(int(value)) if value == int(value) else str(value)


def read(text):
    """Every number and date in a text, with its kind."""
    found = []
    for kind, pattern in FIND:
        def take(m, kind=kind):
            a, b, c, d = (m.groups() + (None, None, None))[:4]
            shown = re.sub(r"[\s,.-]+$", "", m[0].strip())

            def add(key, *plain):
                found.append((key, plain, shown, m.start(), m.end()))
            if kind == "baje":  # "subah" is the morning. Without it, both 11 AM and 11 PM fit
                hour = amount(b)
                add(f"time {hour}:{c or '00'}{'a' if a.lower() == 'subah' else 'p'}" if a else f"clock {hour}:{c or '00'}", hour)
            elif kind == "vaar":
                add("day " + DAYS[a.lower()])
            elif kind == "din":
                add(f"unit {amount(a or c)} {HINDI_UNITS[(b or d).lower()]}", amount(a or c))
            elif kind == "time":
                add(f"time {int(a)}:{b or '00'}{c.lower()}", str(int(a)))
            elif kind == "clock":
                add(f"time {int(a) - 12}:{b}p" if int(a) >= 13 else f"clock {int(a)}:{b}", str(int(a)))
            elif kind == "price":
                add("price " + amount(a, b), amount(a, b))
            elif kind == "percent":
                add("percent " + amount(a), amount(a))
            elif kind == "date":
                add(f"date {int(a)} {b[:3].lower()}", str(int(a)), "month " + b[:3].lower())
            elif kind == "date2":
                add(f"date {int(b)} {a[:3].lower()}", str(int(b)), "month " + a[:3].lower())
            elif kind in ("month", "day"):
                add(f"{kind} {a[:3].lower()}")
            elif kind == "unit":
                unit = c.lower()
                one = UNITS.get(unit) or re.sub(r"s$", "", unit)
                add(f"unit {amount(a, b)} {UNITS.get(one, one)}", amount(a, b))
            else:
                add(amount(a, b), amount(a, b))
            return " " * len(m[0])
        text = pattern.sub(take, text)
    return found


def promises(text):
    """What a text promises. "No guarantee" and "guarantee nahi" promise nothing."""
    found = []
    for key, pattern in PROMISES:
        for m in pattern.finditer(text):
            near, after = text[max(0, m.start() - 5):m.start()].lower(), text[m.end():]
            if NOT_BEFORE.search(text[:m.start()]) or NOT_AFTER.match(after):
                continue
            if key == "free" and (re.search(r"feel $|-$", near) or re.match(r" (?:up|of|from)\b", after, FLAGS)):
                continue  # "feel free", "sugar-free"
            found.append((key, m[0].strip()))
    return found


def about_offer(text, found):
    """For each number in a hook or body: is it clearly about the offer?"""
    parts, at = [], 0
    for m in [*CUT.finditer(text), None]:
        end = m.start() if m else len(text)
        inside = "".join(" " if any(f[3] <= i < f[4] for f in found) else c for i, c in enumerate(text[at:end], at))
        parts.append({"at": at, "end": end, "text": text[at:end], "ends": bool(m and re.search(r"[.!?]", m[0])), "bare": not re.search(r"[a-z0-9]", SMALL.sub(" ", inside), FLAGS)})
        at = m.end() if m else end

    def near(n):
        """The words that belong to this part. "Sunday, 4 PM" has none of its own, so it belongs to the words next to it."""
        if not parts[n]["bare"]:
            return parts[n]["text"]
        back = next((i for i in range(n - 1, -1, -1) if not parts[i]["bare"]), None)
        on, i = None, n
        while i + 1 < len(parts) and (back is None or not parts[i]["ends"]):
            i += 1
            if not parts[i]["bare"]:
                on = i
                break
        return " ".join(parts[i]["text"] for i in (back, n, on) if i is not None)

    def is_about(f):
        key, _, shown, start, end = f
        words = near(next(n for n, p in enumerate(parts) if start < p["end"] or n == len(parts) - 1))
        offer, claim = OFFER.search(words), CLAIM.search(words) and not re.search(r"\byou\b", words, FLAGS)
        if key.startswith("price ") or offer:
            return True
        if key.startswith("percent "):
            return bool(claim or SAVE.search(words))
        if key.startswith("unit "):
            unit = key.split(" ")[2]
            if unit in ALWAYS:
                return True
            if unit in SOME:
                return bool(claim or re.match(r"\S*\+", text[start:end]))
            return bool(LEARN.search(words) and (re.search(r"\b(?:in|within|just|only|under) $", text[:start], FLAGS) or re.match(r" mein\b", text[end:], FLAGS)))
        return key[0].isdigit() and bool(GAIN.search(words))
    return [is_about(f) for f in found]


# ---------- places ----------

PLACES = json.loads((Path(__file__).resolve().parent.parent / "site" / "places.js").read_text(encoding="utf-8").split("export default ", 1)[1])


def forms(name):
    return name.split("|")


def one_of(names):
    every = sorted((f for n in names for f in forms(n)), key=lambda f: -len(f))
    return re.compile(r"(?<![A-Za-z0-9])(?:" + "|".join(re.sub(r"\\?[ -]", "[ -]", re.escape(f)) for f in every) + r")(?![A-Za-z0-9])", FLAGS)


CITY = {key: {**c, "names": [c["name"], *c["also"]], "own": [d[0] for d in c["areas"] if d[0] not in PLACES["shared"]]} for key, c in PLACES["cities"].items()}
EVERY = one_of([n for c in CITY.values() for n in [*c["names"], *(d[0] for d in c["areas"])]] + PLACES["more"])
ALL_INDIA = re.compile(r"\b(?:all|pan|whole|entire|across|anywhere in)[ -]*(?:of |over )?india\b|^\s*(?:india|online)\s*$", FLAGS)


def same(a, b):
    return a.lower().replace("-", " ") == b.lower().replace("-", " ")


def all_india(city):
    return bool(ALL_INDIA.search(tidy(city)))


def cities_of(city):
    """The cities of our list that an offer names. An area is enough when only one city has it."""
    text = tidy(city)
    named = [k for k, c in CITY.items() if one_of(c["names"]).search(text)]
    if named or not text or all_india(text):
        return named
    has = [k for k, c in CITY.items() if one_of(c["own"]).search(text)]
    return has if len(has) == 1 else []


def details_in(text, cities, more=()):
    """Local places, food and habits in a text: name, kind, start, end. A place needs a capital letter."""
    text = tidy(text)
    known = [(d[0], "place" if kind == "areas" else kind) for k in cities for kind in ("areas", "food", "life") for d in CITY[k][kind]] + [(m.replace("|", " "), "other") for m in more if m]
    if not known:
        return []
    found = []
    for m in one_of([k[0] for k in known]).finditer(text):
        name, kind = next(k for k in known if any(same(f, m[0]) for f in forms(k[0])))
        if kind != "place" or re.match("[A-Z]", m[0]):
            found.append((forms(name)[0], kind, m.start(), m.end()))
    return found


def places_in(text):
    """Any Indian city or area that we know."""
    return [m[0] for m in EVERY.finditer(tidy(text)) if re.match("[A-Z]", m[0])]


def short_city(city):
    """The city for a search. "" means all of India."""
    keys = cities_of(city)
    return "" if not tidy(city) or all_india(city) else CITY[keys[0]]["name"] if keys else tidy(city).split(",")[0].strip()


def near_to(ad, city):
    """Proof that an ad or its brand is from this city: say and link. No proof gives None."""
    if not short_city(city):
        return None
    keys = cities_of(city)
    names = [n for k in keys for n in CITY[k]["names"] + CITY[k]["own"]] if keys else [n.strip() for n in re.split(r",| and ", tidy(city)) if len(n.strip()) > 3]

    def hit(text):
        return next((m[0] for m in one_of(names).finditer(tidy(text or "")) if re.match("[A-Z]", m[0])), "") if names else ""
    if ad.get("place") and hit(ad["place"]["city"]):
        return {"say": ad["place"]["proof"], "link": ad["place"]["source"]}
    for words, what in ((ad.get("page"), "page"), ("\n".join(ad.get(k) or "" for k in ("hook", "body", "cta")), "ad")):
        name = hit(words)
        if name:
            return {"say": f"Its {what} names {name}", "link": ad.get("link") or ""}
    return None


YOURS = r"(?:branch(?:es)?|cent(?:re|er)s?|campus|studio|clinic|institute|academy|showroom|outlet|class(?:es)?|batch(?:es)?|workshops?|training|trainers?|students|learners|customers|clients|members)"
AFTER = re.compile(rf"^\s+{YOURS}\b", FLAGS)
BEFORE = re.compile(rf"\b(?:our\b[^.!?]*|visit(?: us)?|come to|located|find us|meet us|we (?:are|teach|meet|train|deliver|open)\b[^.!?]*|{YOURS}(?: \w+){{0,2}}) (?:(?:in|at|near|from|across|to) )?(?:the )?$", FLAGS)


PAST = re.compile(r"\b(?:remember|first|last|old|used to|another|other|every|any)\b", FLAGS)  # "your first class in Ameerpet" is the reader's own past


def as_address(text, start, end):
    """True when a place sounds like where the business is."""
    before = re.split(r"[.!?]", text[:start])[-1]
    return not PAST.search(before) and bool(AFTER.search(text[end:]) or BEFORE.search(before))


def facts_of(offer, allowed=(), local=()):
    """local: words that Claude used for a city that is not in our list."""
    parts = [(k, tidy(v)) for k, v in offer.items() if k not in ("rivals", "first_step")] + [("allowed", tidy(a)) for a in allowed]
    keys, says, words = set(), {"free"} if offer.get("first_step") == "class" else set(), set()
    for k, text in parts:
        for key, plain, *_ in read(text):
            for x in (key, *plain):
                keys.add(x)
                if k == "price" and re.fullmatch(r"[\d.]+", x, re.A):
                    keys.add("price " + x)
        if k != "problem":
            says |= {key for key, _ in promises(text)}
        words |= {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9]+" if k in (*FULL, "allowed") else r"\b[A-Z][A-Za-z0-9]+", text, re.A)}
    if tidy(offer.get("results")):
        says.add("result")
    return {"keys": sorted(keys), "says": sorted(says), "words": sorted(words), "cities": cities_of(offer.get("city")), "local": sorted({w for w in local if w}) if short_city(offer.get("city")) and not cities_of(offer.get("city")) else []}


def people(text, words):
    """Names that say who is behind the offer."""
    found = [m[1] or m[2] for m in re.finditer(r"\b(?:Dr|Mr|Mrs|Ms|Prof|Coach)\.? ([A-Z][a-z]+(?: [A-Z][a-z]+)?)|\b(?:with|by|[Mm]eet) ([A-Z][a-z]+ [A-Z][a-z]+)", text, re.A)]
    return [n for n in found if not all(w.lower() in words for w in n.split(" "))]


def names(text, words):
    """Other names, such as places. They are only shown, because we cannot know if they are wrong."""
    every = re.findall(r"[A-Za-z][A-Za-z0-9']*", text)
    if len(every) > 3 and sum(w[0].isupper() for w in every) > len(every) * 0.75:
        return []  # A Title Written Like This
    found, end = [], -9
    for m in re.finditer(r"[A-Z][A-Za-z0-9]+", text):
        if m.start() and re.match(r"[A-Za-z0-9]", text[m.start() - 1]):
            continue
        before = re.sub(r"[\"'(\s]+$", "", text[:m.start()])
        starts, odd = not before or before[-1] in ".!?:;" or bool(re.search(r"[\"'(]", text[len(before):m.start()])), re.search(r"[A-Z]", m[0][1:])
        if m[0].lower() in KNOWN or m[0].lower() in words or (starts and not odd):
            continue
        if m.start() == end + 1 and text[end] == " ":
            found[-1] += " " + m[0]
        else:
            found.append(m[0])
        end = m.end()
    return found


def check_facts(ad, facts, rivals=()):
    """wrong (red): something about the offer does not match, so the ad cannot get a Yes. "fact" is there when a person may add it to the offer.
    maybe (yellow): a day, time or number that may be about the reader's life. names (yellow): names the offer does not have. A Yes still works."""
    keys, says, words, wrong, maybe, other = set(facts["keys"]), set(facts["says"]), set(facts["words"]), {}, {}, {}
    near = {}

    def add(text, fact):
        wrong.setdefault(text.lower(), {"say": f"“{text}” is not in your offer.", "fact": fact})
    for part in ("hook", "body", "cta"):
        text = tidy(ad[part])
        found = read(text)
        for (key, _, shown, *_), about in zip(found, about_offer(text, found)):
            clock = key[6:] if key.startswith("clock ") else ""
            if not (key in keys or clock and (f"time {clock}a" in keys or f"time {clock}p" in keys)):
                if about or part == "cta":  # a CTA is always about the offer
                    add(shown, "" if key.startswith(("price ", "percent ")) else shown)
                else:
                    maybe.setdefault(shown.lower(), {"say": f"“{shown}” is not in your offer."})
        for key, shown in promises(text):
            if key not in says:
                add(shown, "")
        for name, kind, start, end in details_in(text, facts.get("cities", ()), facts.get("local", ())):  # a local detail is about the reader's day, so it is only a note
            said = text[start:end]
            if all(w in words for w in re.split("[ -]", said.lower())):
                continue
            if (kind == "place" or kind == "other" and re.match("[A-Z]", said)) and (part == "cta" or as_address(text, start, end)):
                add(said, said)
            else:
                near.setdefault(name, (said, f"{said} (please check that this is right)" if kind == "other" else said))
            text = text[:start] + "x" * (end - start) + text[end:]
        who, plain = people(text, words), f" {re.sub(r'[^A-Za-z0-9 ]', ' ', text)} "
        theirs = [r for r in rivals if r and not all(w in words for w in r.lower().split(" ")) and f" {r} " in plain]
        for n in who:
            other[n] = True
        for n in theirs:
            add(n, "")
        for n in names(text, words):
            if not any(w in n or n in w for w in who + theirs):
                other[n] = True
    return {"wrong": list(wrong.values()), "maybe": [v for k, v in maybe.items() if k not in wrong], "names": list(other), "local": [shown for said, shown in near.values() if said.lower() not in wrong]}


def word_count(hook):
    """2.5 words a second. This is an estimate."""
    return sum(any(c.isalnum() for c in w) for w in tidy(hook).split(" "))


def seconds(hook):
    return word_count(hook) / 2.5
