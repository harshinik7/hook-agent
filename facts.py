"""The fact check for the Mac app. site/facts.js is the same check for the website. A test compares the two.

It looks for prices, dates, numbers, names and promises that the offer does not have. It never calls Claude.
"""
import re

WORDS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
         "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "ninety": 90}
NUM, BIG, WORD = r"\d[\d,]*(?:\.\d+)?", r"(?:\s*(k|lakhs?|crores?)\b)?", "|".join(WORDS)
MONTH = "jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
UNITS = {"sec": "second", "min": "minute", "hr": "hour", "yr": "year", "families": "family"}
FLAGS = re.I | re.A
FIND = [(kind, re.compile(pattern, FLAGS)) for kind, pattern in (
    ("time", r"\b(\d{1,2})(?:[:.](\d{2}))?\s*([ap])\.?m\b\.?"),
    ("clock", r"\b(\d{1,2}):(\d{2})\b"),
    ("price", rf"(?:₹|\brs\.?|\binr|[$€£])\s*({NUM}){BIG}"),
    ("price", rf"\b({NUM}){BIG}\s*(?:rupees\b|rs\b|/-)"),
    ("percent", rf"\b({NUM})\s*(?:%|percent\b|per cent\b)"),
    ("date", rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({MONTH})\b"),
    ("date2", rf"\b({MONTH})\s+(\d{{1,2}})(?:st|nd|rd|th)?\b"),
    ("month", r"\b(january|february|april|june|july|august|september|october|november|december)\b"),
    ("day", r"\b(mon|tues|wednes|thurs|fri|satur|sun)days?\b"),
    ("unit", rf"\b({NUM}|{WORD}){BIG}\+?[\s-]*(seconds?|secs?|minutes?|mins?|hours?|hrs?|days?|weeks?|months?|years?|yrs?|students?|customers?|clients?|people|learners?|family|families|seats?|reviews?|stars?|members?)\b"),
    ("number", rf"\b({NUM}|(?:{WORD})\b){BIG}(?:st|nd|rd|th)?"),
)]
PROMISES = [(key, re.compile(pattern, FLAGS)) for key, pattern in (
    ("guarantee", r"\bguarant\w*"),
    ("quick", r"\b(?:overnight|instant(?:ly)?|risk[- ]free|permanent(?:ly)?|cures?)\b"),
    ("free", r"\bfree\b"),
    ("result", r"\b(?:testimonials?|reviews?|rated|trusted by|loved by|our (?:happy )?(?:students|customers|clients|users)|(?:students|customers|clients) (?:say|love|got|saw))\b"),
    ("certificate", r"\b(?:certificat\w*|certified)\b"),
    ("refund", r"\b(?:refund\w*|money[- ]back)\b"),
    ("discount", r"\b(?:discount\w*|half price)\b|%\s*off\b"),
    ("placement", r"\b(?:placements?|internships?|job (?:offer|support))\b"),
    ("seats", r"\b(?:limited|few|last) (?:seats?|spots?|slots?)\b|\b(?:seats?|spots?|slots?) left\b"),
    ("bonus", r"\bbonus(?:es)?\b"),
    ("lifetime", r"\blifetime\b"),
    ("warranty", r"\bwarrant(?:y|ies)\b"),
    ("first", r"\b(?:no\. ?1|number one|award[- ]winning)\b|#1\b"),
    ("tested", r"\b(?:clinically|dermatologist|doctor|lab)[- ](?:tested|proven|approved|recommended)\b"),
)]
KNOWN = set("i ok ai am pm rs inr cta emi faq whatsapp facebook instagram google youtube zoom monday tuesday wednesday thursday friday saturday sunday january february march april may june july august september october november december".split())
FULL = ("name", "city", "language", "first_step_more", "results")  # every word here may be a name
DIGITS = {0x966 + n: str(n) for n in range(10)} | {ord("‘"): "'", ord("’"): "'", ord("“"): '"', ord("”"): '"'}


def tidy(text):
    return re.sub(r"\s+", " ", str(text or "").translate(DIGITS)).strip()


def amount(raw, big=None):
    size = 1 if not big else {"k": 1e3, "l": 1e5}.get(big[0].lower(), 1e7)
    value = WORDS.get(raw.lower())
    value = round((float(raw.replace(",", "")) if value is None else value) * size, 2)
    return str(int(value)) if value == int(value) else str(value)


def read(text):
    """Every number and date in a text, with its kind."""
    found = []
    for kind, pattern in FIND:
        def take(m, kind=kind):
            a, b, c = (m.groups() + (None, None))[:3]
            shown = re.sub(r"[\s,.-]+$", "", m[0].strip())

            def add(key, *plain):
                found.append((key, plain, shown))
            if kind == "time":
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
    found = []
    for key, pattern in PROMISES:
        for m in pattern.finditer(text):
            near, after = text[max(0, m.start() - 5):m.start()].lower(), text[m.end():]
            if key == "free" and (re.search(r"feel $|-$", near) or re.match(r" (?:up|of|from)\b", after, FLAGS)):
                continue  # "feel free", "sugar-free"
            found.append((key, m[0].strip()))
    return found


def facts_of(offer, allowed=()):
    parts = [(k, tidy(v)) for k, v in offer.items() if k not in ("rivals", "first_step")] + [("allowed", tidy(a)) for a in allowed]
    keys, says, words = set(), {"free"} if offer.get("first_step") == "class" else set(), set()
    for k, text in parts:
        for key, plain, _ in read(text):
            for x in (key, *plain):
                keys.add(x)
                if k == "price" and re.fullmatch(r"[\d.]+", x, re.A):
                    keys.add("price " + x)
        if k != "problem":
            says |= {key for key, _ in promises(text)}
        words |= {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9]+" if k in (*FULL, "allowed") else r"\b[A-Z][A-Za-z0-9]+", text, re.A)}
    if tidy(offer.get("results")):
        says.add("result")
    return {"keys": sorted(keys), "says": sorted(says), "words": sorted(words)}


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
        starts, odd = not before or before[-1] in ".!?:;", re.search(r"[A-Z]", m[0][1:])
        if m[0].lower() in KNOWN or m[0].lower() in words or (starts and not odd):
            continue
        if m.start() == end + 1 and text[end] == " ":
            found[-1] += " " + m[0]
        else:
            found.append(m[0])
        end = m.end()
    return found


def check_facts(ad, facts, rivals=()):
    """wrong: what does not match, so the ad cannot get a Yes. "fact" is there when a person may add it to the offer.
    names: other names the offer does not have. A person should look at them."""
    keys, says, words, wrong, other = set(facts["keys"]), set(facts["says"]), set(facts["words"]), {}, {}

    def add(text, fact):
        wrong.setdefault(text.lower(), {"say": f"“{text}” is not in your offer.", "fact": fact})
    for part in ("hook", "body", "cta"):
        text = tidy(ad[part])
        for key, _, shown in read(text):
            clock = key[6:] if key.startswith("clock ") else ""
            if not (key in keys or clock and (f"time {clock}a" in keys or f"time {clock}p" in keys)):
                add(shown, "" if key.startswith(("price ", "percent ")) else shown)
        for key, shown in promises(text):
            if key not in says:
                add(shown, "")
        who, plain = people(text, words), f" {re.sub(r'[^A-Za-z0-9 ]', ' ', text)} "
        theirs = [r for r in rivals if r and not all(w in words for w in r.lower().split(" ")) and f" {r} " in plain]
        for n in who:
            add(n, n)
        for n in theirs:
            add(n, "")
        for n in names(text, words):
            if not any(w in n or n in w for w in who + theirs):
                other[n] = True
    return {"wrong": list(wrong.values()), "names": list(other)}


def word_count(hook):
    """2.5 words a second. This is an estimate."""
    return sum(any(c.isalnum() for c in w) for w in tidy(hook).split(" "))


def seconds(hook):
    return word_count(hook) / 2.5
