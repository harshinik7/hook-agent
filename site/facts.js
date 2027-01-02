import PLACES from "./places.js";
// The fact check for the website. app/facts.py is the same check for the Mac app. A test compares the two.
// It looks for prices, dates, numbers, names and promises that the offer does not have. It never calls Claude.
// Red ("wrong") blocks a Yes: something about the offer does not match. Yellow ("maybe" and "names") is only a warning: it may be about the reader's life.

const WORDS = { two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12, fifteen: 15, twenty: 20, thirty: 30, forty: 40, fifty: 50, sixty: 60, ninety: 90 };
const NUM = "\\d[\\d,]*(?:\\.\\d+)?", BIG = "(?:\\s*(k|lakhs?|crores?)\\b)?", WORD = Object.keys(WORDS).join("|");
// Hinglish
const HINDI = { "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5, "chhe": 6, "saat": 7, "aath": 8, "nau": 9, "das": 10, "bees": 20, "tees": 30 };
const DAYS = { "som": "mon", "mangal": "tue", "budh": "wed", "guru": "thu", "shukra": "fri", "shani": "sat", "ravi": "sun", "it": "sun" };
const HINDI_UNITS = { "saal": "year", "mahin": "month", "haft": "week", "din": "day", "ghant": "hour", "minut": "minute", "log": "people" };
const SAY = Object.keys(HINDI).join("|");
const MONTH = "jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?";
const UNITS = { sec: "second", min: "minute", hr: "hour", yr: "year", families: "family" };
const FIND = [
  ["baje", new RegExp(`(?:(subah|dopahar|shaam|raat)(?: ko| ke| mein)? )?\\b(\\d{1,2}|${SAY})(?:[:.](\\d{2}))? ?baje\\b`, "gi")],
  ["din", new RegExp(`(?:\\b(\\d[\\d,]*|${SAY})[ -]?(saal|mahin|haft|din|ghant|minut)(?:on|[aeo])?\\b|\\b(\\d[\\d,]*)\\+? (log)(?:on|o)?\\b)`, "gi")],
  ["vaar", new RegExp(`\\b(${Object.keys(DAYS).join("|")})[vw]aa?r\\b`, "gi")],
  ["time", new RegExp("\\b(\\d{1,2})(?:[:.](\\d{2}))?\\s*([ap])\\.?m\\b\\.?", "gi")],
  ["clock", new RegExp("\\b(\\d{1,2}):(\\d{2})\\b", "g")],
  ["price", new RegExp(`(?:₹|\\brs\\.?|\\binr|[$€£])\\s*(${NUM})${BIG}`, "gi")],
  ["price", new RegExp(`\\b(${NUM})${BIG}\\s*(?:rupees\\b|rupa(?:ye|iye|y)\\b|rs\\b|/-)`, "gi")],
  ["percent", new RegExp(`\\b(${NUM})\\s*(?:%|percent\\b|per cent\\b)`, "gi")],
  ["date", new RegExp(`\\b(\\d{1,2})(?:st|nd|rd|th)?\\s+(?:of\\s+)?(${MONTH})\\b`, "gi")],
  ["date2", new RegExp(`\\b(${MONTH})\\s+(\\d{1,2})(?:st|nd|rd|th)?\\b`, "gi")],
  ["month", new RegExp("\\b(january|february|april|june|july|august|september|october|november|december)\\b", "gi")],
  ["day", new RegExp("\\b(mon|tues|wednes|thurs|fri|satur|sun)days?\\b", "gi")],
  ["unit", new RegExp(`\\b(${NUM}|${WORD})${BIG}\\+?[\\s-]*(seconds?|secs?|minutes?|mins?|hours?|hrs?|days?|weeks?|months?|years?|yrs?|students?|customers?|clients?|people|learners?|family|families|seats?|reviews?|stars?|members?)\\b`, "gi")],
  ["number", new RegExp(`\\b(${NUM}|(?:${WORD})\\b)${BIG}(?:st|nd|rd|th)?`, "gi")],
];
const PROMISES = [
  ["guarantee", /\bguarant\w*|\bpakk[aie] (?:job|naukri|results?|selection)\b|\b(?:job|naukri|results?|selection) pakk[aie]\b/gi],
  ["quick", /\b(?:overnight|instant(?:ly)?|risk[- ]free|permanent(?:ly)?|cures?)\b/gi],
  ["free", /\b(?:free|muft)\b/gi],
  ["result", /\b(?:testimonials?|reviews?|rated|trusted by|loved by|our (?:happy )?(?:students|customers|clients|users)|(?:students|customers|clients) (?:say|love|got|saw))\b/gi],
  ["certificate", /\b(?:certificat\w*|certified)\b/gi],
  ["refund", /\b(?:refund\w*|money[- ]back)\b/gi],
  ["discount", /\b(?:discount\w*|half price|aadhe daam)\b|%\s*off\b/gi],
  ["placement", /\b(?:placements?|internships?|job (?:offer|support))\b/gi],
  ["seats", /\b(?:limited|few|last) (?:seats?|spots?|slots?)\b|\b(?:seats?|spots?|slots?) (?:left|bach\w+)\b|\bkuch (?:hi )?seats?\b/gi],
  ["bonus", /\bbonus(?:es)?\b/gi],
  ["lifetime", /\blifetime\b/gi],
  ["warranty", /\bwarrant(?:y|ies)\b/gi],
  ["first", /\b(?:no\. ?1|number one|award[- ]winning)\b|#1\b/gi],
  ["tested", /\b(?:clinically|dermatologist|doctor|lab)[- ](?:tested|proven|approved|recommended)\b/gi],
];
// Is a number about the offer or about the reader? We look at the words next to it. When it is not clear, it is yellow.
const OFFER = /\b(?:(?<!of )courses?|(?<!\dth )class(?:es)?(?! \d)|webinars?|workshops?|masterclass(?:es)?|programs?|programmes?|batch(?:es)?|sessions?|lessons?|training|cohort|trial|live online|live on (?:zoom|google|youtube|instagram|facebook)|join (?:us|our|free|now|live|today|this)|join the (?:free|live|next)|register|enrol\w*|sign up|book (?:a|your|now)|reserve|seats?|spots|offer|sale|delivery|join (?:karein|karo|kijiye)|jud(?:iye|ein|o)|we (?:teach|start|meet|open|begin|deliver|cover))\b|₹|\brs\b/i;
const CLAIM = /\b(?:joined|join kiya|trust\w*|helped|trained|served|taught|enrolled|hired|placed|passed|success\w*|doubled|tripled|our)\b/i;
const LEARN = /\b(?:learn|master|fluent\w*|speak (?:up|well|confident\w*|english)|become|hired|(?:got|get|land|landed) (?:a|an|the|her|his|their|your) (?:new |dream |first )?(?:job|raise|promotion)|results?|clear skin|glow\w*|seekh\w*|naukri|job (?:mil|lag)\w*|mein job)\b/i;
const SAVE = /\b(?:off|save|cheaper|results?)\b/i, GAIN = /\b(?:lose|lost|gain|gained|score|scored|earn|earned)\b/i;
const SMALL = /\b(?:every|each|on|at|by|from|this|next|only|just|in|the|and|to|till|until|for|a|an|or|ko|ke|ki|ka|se|pe|par|mein|hai|tak|har|sirf|bas|agle|is|subah|dopahar|shaam|raat)\b/gi, CUT = /[.!?;:,]+["')\]]*\s+|\s[-–—|]\s/g;
const NOT_BEFORE = /\b(?:no|not|never|without|zero|koi)\s+(?:(?!only|just)\w+\s+)?$/i, NOT_AFTER = /^\s+(?:\w+\s+)?nahi\b/i;
const ALWAYS = ["seat", "review", "star", "learner", "student", "member"], SOME = ["customer", "client", "people", "family"];   // units of people
const KNOWN = new Set("i ok ai am pm rs inr cta emi faq whatsapp facebook instagram google youtube zoom monday tuesday wednesday thursday friday saturday sunday somvaar mangalvaar budhvaar guruvaar shukravaar shanivaar ravivaar itvaar january february march april may june july august september october november december".split(" "));
const FULL = ["name", "city", "language", "first_step_more", "results"];   // every word here may be a name

export const tidy = text => String(text ?? "").replace(/[०-९]/g, d => String(d.charCodeAt(0) - 0x966)).replace(/[‘’]/g, "'").replace(/[“”]/g, '"').replace(/\s+/g, " ").trim();
const amount = (raw, big) => {
  const size = !big ? 1 : /^k/i.test(big) ? 1e3 : /^l/i.test(big) ? 1e5 : 1e7, low = raw.toLowerCase();
  return String(Math.round((WORDS[low] ?? HINDI[low] ?? Number(raw.replaceAll(",", ""))) * size * 100) / 100);
};
const show = text => text.trim().replace(/[\s,.-]+$/, "");

export function read(text) {   // every number and date in a text, with its kind
  const found = [];
  for (const [kind, pattern] of FIND) text = text.replace(pattern, (all, ...more) => {
    const [a, b, c, d] = more.slice(0, -2), at = more.at(-2), add = (key, ...plain) => found.push({ key, plain, show: show(all), at, end: at + all.length });
    if (kind === "baje") add(a ? `time ${amount(b)}:${c || "00"}${a.toLowerCase() === "subah" ? "a" : "p"}` : `clock ${amount(b)}:${c || "00"}`, amount(b));   // without "subah", both 11 AM and 11 PM fit
    if (kind === "vaar") add("day " + DAYS[a.toLowerCase()]);
    if (kind === "din") add(`unit ${amount(a || c)} ${HINDI_UNITS[(b || d).toLowerCase()]}`, amount(a || c));
    if (kind === "time") add(`time ${+a}:${b || "00"}${c.toLowerCase()}`, String(+a));
    if (kind === "clock") add(+a >= 13 ? `time ${+a - 12}:${b}p` : `clock ${+a}:${b}`, String(+a));
    if (kind === "price") add("price " + amount(a, b), amount(a, b));
    if (kind === "percent") add("percent " + amount(a), amount(a));
    if (kind === "date") add(`date ${+a} ${b.slice(0, 3).toLowerCase()}`, String(+a), "month " + b.slice(0, 3).toLowerCase());
    if (kind === "date2") add(`date ${+b} ${a.slice(0, 3).toLowerCase()}`, String(+b), "month " + a.slice(0, 3).toLowerCase());
    if (kind === "month") add("month " + a.slice(0, 3).toLowerCase());
    if (kind === "day") add("day " + a.slice(0, 3).toLowerCase());
    if (kind === "unit") { const u = c.toLowerCase(), one = UNITS[u] || u.replace(/s$/, ""); add(`unit ${amount(a, b)} ${UNITS[one] || one}`, amount(a, b)); }
    if (kind === "number") add(amount(a, b), amount(a, b));
    return " ".repeat(all.length);
  });
  return found;
}

function promises(text) {   // "No guarantee" and "guarantee nahi" promise nothing
  const found = [];
  for (const [key, pattern] of PROMISES) for (const m of text.matchAll(pattern)) {
    const near = text.slice(Math.max(0, m.index - 5), m.index).toLowerCase(), after = text.slice(m.index + m[0].length);
    if (NOT_BEFORE.test(text.slice(0, m.index)) || NOT_AFTER.test(after)) continue;
    if (key === "free" && (/feel $|-$/.test(near) || /^ (?:up|of|from)\b/i.test(after))) continue;   // "feel free", "sugar-free"
    found.push({ key, show: m[0].trim() });
  }
  return found;
}

function aboutOffer(text, found) {   // for each number in a hook or body: is it clearly about the offer?
  const parts = []; let at = 0;
  for (const m of [...text.matchAll(CUT), null]) {
    const end = m ? m.index : text.length, inside = [...text.slice(at, end).split("")].map((c, i) => found.some(f => f.at <= at + i && at + i < f.end) ? " " : c).join("");
    parts.push({ end, text: text.slice(at, end), ends: !!m && /[.!?]/.test(m[0]), bare: !/[a-z0-9]/i.test(inside.replace(SMALL, " ")) });
    at = m ? m.index + m[0].length : end;
  }
  const near = n => {   // "Sunday, 4 PM" has no words of its own, so it belongs to the words next to it
    if (!parts[n].bare) return parts[n].text;
    let back = n - 1, on = -1, i = n;
    while (back >= 0 && parts[back].bare) back--;
    while (i + 1 < parts.length && (back < 0 || !parts[i].ends)) if (!parts[++i].bare) { on = i; break; }
    return [back, n, on].filter(x => x >= 0).map(x => parts[x].text).join(" ");
  };
  return found.map(({ key, at: start, end }) => {
    const n = parts.findIndex(p => start < p.end), words = near(n < 0 ? parts.length - 1 : n), claim = CLAIM.test(words) && !/\byou\b/i.test(words);
    if (key.startsWith("price ") || OFFER.test(words)) return true;
    if (key.startsWith("percent ")) return claim || SAVE.test(words);
    if (key.startsWith("unit ")) {
      const unit = key.split(" ")[2];
      if (ALWAYS.includes(unit)) return true;
      if (SOME.includes(unit)) return claim || /^\S*\+/.test(text.slice(start, end));
      return LEARN.test(words) && (/\b(?:in|within|just|only|under) $/i.test(text.slice(0, start)) || /^ mein\b/i.test(text.slice(end)));
    }
    return /^\d/.test(key) && GAIN.test(words);
  });
}

/* ---------- places ---------- */
const forms = name => name.split("|"), literal = words => words.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/[ -]/g, "[ -]");
const oneOf = names => new RegExp(`(?<![A-Za-z0-9])(?:${names.flatMap(forms).sort((a, b) => b.length - a.length).map(literal).join("|")})(?![A-Za-z0-9])`, "gi");
const CITY = Object.fromEntries(Object.entries(PLACES.cities).map(([key, c]) => [key, { ...c, names: [c.name, ...c.also], own: c.areas.map(d => d[0]).filter(n => !PLACES.shared.includes(n)) }]));
for (const c of Object.values(CITY)) { c.named = oneOf(c.names); c.inside = oneOf(c.own); }   // made once, because a new pattern is slow
const READ_CITY = new Map();
const EVERY = oneOf([...Object.values(CITY).flatMap(c => [...c.names, ...c.areas.map(d => d[0])]), ...PLACES.more]);
const same = (a, b) => a.toLowerCase().replace(/-/g, " ") === b.toLowerCase().replace(/-/g, " ");
export const allIndia = city => /\b(?:all|pan|whole|entire|across|anywhere in)[ -]*(?:of |over )?india\b|^\s*(?:india|online)\s*$/i.test(tidy(city));
export function citiesOf(city) {   // the cities of our list that an offer names. An area is enough when only one city has it
  const text = tidy(city); if (READ_CITY.has(text)) return READ_CITY.get(text);
  let found = Object.keys(CITY).filter(k => text.search(CITY[k].named) >= 0);
  if (!found.length && text && !allIndia(text)) { found = Object.keys(CITY).filter(k => text.search(CITY[k].inside) >= 0); if (found.length !== 1) found = []; }
  if (READ_CITY.size > 200) READ_CITY.clear(); READ_CITY.set(text, found); return found;
}
const SEEK = new Map();
export function detailsIn(text, cities, more = []) {   // local places, food and habits in a text: { name, kind, at, end }. A place needs a capital letter
  const id = JSON.stringify([cities, more]); text = tidy(text);
  if (!SEEK.has(id)) { if (SEEK.size > 200) SEEK.clear(); const known = cities.flatMap(k => ["areas", "food", "life"].flatMap(kind => CITY[k][kind].map(d => [d[0], kind === "areas" ? "place" : kind]))).concat(more.filter(Boolean).map(m => [m.replaceAll("|", " "), "other"])); SEEK.set(id, [known, known.length ? oneOf(known.map(k => k[0])) : null]); }
  const [known, pattern] = SEEK.get(id); if (!pattern) return [];
  return [...text.matchAll(pattern)].map(m => { const [name, kind] = known.find(k => forms(k[0]).some(f => same(f, m[0]))); return { name: forms(name)[0], kind, at: m.index, end: m.index + m[0].length }; }).filter(d => d.kind !== "place" || /[A-Z]/.test(text[d.at]));
}
export const placesIn = text => [...tidy(text).matchAll(EVERY)].filter(m => /[A-Z]/.test(m[0][0])).map(m => m[0]);   // any Indian city or area that we know
export const cityNames = key => CITY[key].names, cityOf = key => CITY[key];
export const shortCity = city => { const key = citiesOf(city)[0]; return !tidy(city) || allIndia(city) ? "" : key ? CITY[key].name : tidy(city).split(",")[0].trim(); };   // for a search. "" means all of India
const NEAR = new Map();
export function nearTo(ad, city) {   // proof that an ad or its brand is from this city: { say, link }. No proof gives null
  if (!shortCity(city)) return null;
  if (!NEAR.has(city)) { const keys = citiesOf(city), names = keys.length ? keys.flatMap(k => [...CITY[k].names, ...CITY[k].own]) : tidy(city).split(/,| and /).map(n => n.trim()).filter(n => n.length > 3); if (NEAR.size > 200) NEAR.clear(); NEAR.set(city, names.length ? oneOf(names) : null); }
  const pattern = NEAR.get(city), hit = words => pattern && [...tidy(words || "").matchAll(pattern)].find(m => /[A-Z]/.test(m[0][0]))?.[0]; let name;
  if (ad.place && hit(ad.place.city)) return { say: ad.place.proof, link: ad.place.source };
  if (name = hit(ad.page)) return { say: `Its page names ${name}`, link: ad.link || "" };
  return (name = hit([ad.hook, ad.body, ad.cta].join("\n"))) ? { say: `Its ad names ${name}`, link: ad.link || "" } : null;
}
const YOURS = "(?:branch(?:es)?|cent(?:re|er)s?|campus|studio|clinic|institute|academy|showroom|outlet|class(?:es)?|batch(?:es)?|workshops?|training|trainers?|students|learners|customers|clients|members)";
const AFTER = new RegExp(`^\\s+${YOURS}\\b`, "i"), BEFORE = new RegExp(`\\b(?:our\\b[^.!?]*|visit(?: us)?|come to|located|find us|meet us|we (?:are|teach|meet|train|deliver|open)\\b[^.!?]*|${YOURS}(?: \\w+){0,2}) (?:(?:in|at|near|from|across|to) )?(?:the )?$`, "i");
const PAST = /\b(?:remember|first|last|old|used to|another|other|every|any)\b/i;   // "your first class in Ameerpet" is the reader's own past
const asAddress = (text, d) => { const before = text.slice(0, d.at).split(/[.!?]/).at(-1); return !PAST.test(before) && (AFTER.test(text.slice(d.end)) || BEFORE.test(before)); };   // a place that sounds like where the business is

export function factsOf(offer, allowed = [], local = []) {   // local: words that Claude used for a city that is not in our list
  const parts = Object.entries(offer).filter(([k]) => !["rivals", "first_step"].includes(k)).map(([k, v]) => [k, tidy(v)]).concat(allowed.map(a => ["allowed", tidy(a)]));
  const keys = new Set(), says = new Set(offer.first_step === "class" ? ["free"] : []), words = new Set();
  for (const [k, text] of parts) {
    for (const x of read(text)) for (const key of [x.key, ...x.plain]) { keys.add(key); if (k === "price" && /^[\d.]+$/.test(key)) keys.add("price " + key); }
    if (k !== "problem") for (const p of promises(text)) says.add(p.key);
    for (const w of text.match(FULL.includes(k) || k === "allowed" ? /[A-Za-z][A-Za-z0-9]+/g : /\b[A-Z][A-Za-z0-9]+/g) || []) words.add(w.toLowerCase());
  }
  if (tidy(offer.results)) says.add("result");
  return { keys: [...keys].sort(), says: [...says].sort(), words: [...words].sort(), cities: citiesOf(offer.city), local: !shortCity(offer.city) || citiesOf(offer.city).length ? [] : [...new Set(local.filter(Boolean))].sort() };
}

function people(text, words) {   // names that say who is behind the offer
  const found = [], knows = name => name.split(" ").every(w => words.has(w.toLowerCase()));
  for (const m of text.matchAll(/\b(?:Dr|Mr|Mrs|Ms|Prof|Coach)\.? ([A-Z][a-z]+(?: [A-Z][a-z]+)?)|\b(?:with|by|[Mm]eet) ([A-Z][a-z]+ [A-Z][a-z]+)/g)) { const name = m[1] || m[2]; if (!knows(name)) found.push(name); }
  return found;
}

function names(text, words) {   // other names, such as places. They are only shown, because we cannot know if they are wrong
  const all = text.match(/[A-Za-z][A-Za-z0-9']*/g) || [];
  if (all.length > 3 && all.filter(w => /^[A-Z]/.test(w)).length > all.length * 0.75) return [];   // A Title Written Like This
  const found = []; let end = -9;
  for (const m of text.matchAll(/[A-Z][A-Za-z0-9]+/g)) {
    if (m.index && /[A-Za-z0-9]/.test(text[m.index - 1])) continue;
    const before = text.slice(0, m.index).replace(/["'(\s]+$/, ""), starts = !before || /[.!?:;]$/.test(before) || /["'(]/.test(text.slice(before.length, m.index)), odd = /[A-Z]/.test(m[0].slice(1));
    if (KNOWN.has(m[0].toLowerCase()) || words.has(m[0].toLowerCase()) || (starts && !odd)) continue;
    if (m.index === end + 1 && text[end] === " ") found[found.length - 1] += " " + m[0]; else found.push(m[0]);
    end = m.index + m[0].length;
  }
  return found;
}

// wrong (red): something about the offer does not match, so the ad cannot get a Yes. "fact" is there when a person may add it to the offer.
// maybe (yellow): a day, time or number that may be about the reader's life. names (yellow): names the offer does not have. A Yes still works.
export function checkFacts(ad, facts, rivals = []) {
  const keys = new Set(facts.keys), says = new Set(facts.says), words = new Set(facts.words), wrong = new Map(), maybe = new Map(), other = new Set(), near = new Map();
  const add = (text, fact) => { if (!wrong.has(text.toLowerCase())) wrong.set(text.toLowerCase(), { say: `“${text}” is not in your offer.`, fact }); };
  for (const part of ["hook", "body", "cta"]) {
    let text = tidy(ad[part]); const found = read(text), about = aboutOffer(text, found);
    for (const [i, x] of found.entries()) {
      const clock = x.key.startsWith("clock ") && x.key.slice(6), fits = clock ? keys.has(x.key) || keys.has(`time ${clock}a`) || keys.has(`time ${clock}p`) : keys.has(x.key);
      if (fits) continue;
      if (about[i] || part === "cta") add(x.show, x.key.startsWith("price ") || x.key.startsWith("percent ") ? "" : x.show);   // a CTA is always about the offer
      else if (!maybe.has(x.show.toLowerCase())) maybe.set(x.show.toLowerCase(), { say: `“${x.show}” is not in your offer.` });
    }
    for (const p of promises(text)) if (!says.has(p.key)) add(p.show, "");
    for (const d of detailsIn(text, facts.cities || [], facts.local || [])) {   // a local detail is about the reader's day, so it is only a note
      const said = text.slice(d.at, d.end), mine = said.toLowerCase().split(/[ -]/).every(w => words.has(w));
      if (!mine && (d.kind === "place" || d.kind === "other" && /^[A-Z]/.test(said)) && (part === "cta" || asAddress(text, d))) add(said, said); else if (!mine && !near.has(d.name)) near.set(d.name, [said, d.kind === "other" ? `${said} (please check that this is right)` : said]);
      if (!mine) text = text.slice(0, d.at) + "x".repeat(d.end - d.at) + text.slice(d.end);
    }
    const who = people(text, words), theirs = rivals.filter(r => r && !r.toLowerCase().split(" ").every(w => words.has(w)) && ` ${text.replace(/[^A-Za-z0-9 ]/g, " ")} `.includes(` ${r} `));
    who.forEach(n => other.add(n)); theirs.forEach(n => add(n, ""));
    for (const n of names(text, words)) if (![...who, ...theirs].some(w => w.includes(n) || n.includes(w))) other.add(n);
  }
  return { wrong: [...wrong.values()], maybe: [...maybe].filter(([k]) => !wrong.has(k)).map(([, v]) => v), names: [...other], local: [...near.values()].filter(([said]) => !wrong.has(said.toLowerCase())).map(n => n[1]) };
}

// 2.5 words a second. This is an estimate
export const wordCount = hook => tidy(hook).split(" ").filter(w => /[\p{L}\p{N}]/u.test(w)).length;
