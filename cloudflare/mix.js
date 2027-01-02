// Rules for a whole set of ads: local details and a good mix. app/mix.py has the same rules for the Mac app. A test compares the two.
import { tidy, read, citiesOf, allIndia, detailsIn, placesIn, cityOf, factsOf } from "../site/facts.js";

const LOCAL = [5, 7], QUESTIONS = 5, SAME_PLACE = 2;
export const STYLES = { question: "a question", statement: "a short statement", story: "a small story", surprise: "a surprise", callout: "a direct call to one kind of person", contrast: "\"not this, but that\"" };
const HURRY = /\b(?:hurry|last chance|act now|filling fast|going fast|selling out|almost full|before it'?s (?:too late|gone)|don'?t miss out|ends (?:today|tonight|soon)|today only|only today|offer ends|jaldi karo|jaldi karein)\b/gi;
const wordsOf = text => tidy(text).toLowerCase().match(/[\p{L}\p{N}]+/gu) || [], both = ad => tidy(`${ad.hook} ${ad.body}`), forms = name => name.split("|");
const inOffer = (name, known) => name.toLowerCase().split(/[ -]/).every(w => known.has(w));
const whenOf = text => read(tidy(text)).filter(f => /^(day|time|clock) /.test(f.key)).map(f => f.key.startsWith("day") ? f.key : "time " + f.key.split(" ")[1].replace(/[ap]$/, ""));   // "11 AM" and "11 baje" are the same here
const localWords = ad => { const said = tidy(ad.local || ""); return said.length > 2 && both(ad).toLowerCase().includes(said.toLowerCase()) ? said : ""; };   // what Claude says it used, when it is really there

function used(ad, offer, cities, known) {   // the local details and the wrong places of one ad
  const text = both(ad), city = tidy(offer.city || ""), claimed = localWords(ad);
  const mine = new Set(cities.flatMap(k => [...cityOf(k).names, ...cityOf(k).areas.flatMap(d => forms(d[0]))]).map(n => n.toLowerCase()));
  let found = [...new Set(detailsIn(text, cities).map(d => d.name))]; if (city && !cities.length && !allIndia(city) && claimed) found = [claimed];   // a city that is not in our list
  const wrong = placesIn(`${text} ${tidy(ad.cta)}`).filter(p => !mine.has(p.toLowerCase()) && !inOffer(p, known));
  if (cities.length && /^[A-Z]/.test(claimed) && !detailsIn(claimed, cities).length && !placesIn(claimed).length && !inOffer(claimed, known) && !tidy(ad.hook).startsWith(claimed) && !tidy(ad.body).startsWith(claimed)) wrong.push(claimed);
  return { found, wrong: [...new Set(wrong)] };
}

export function mixer(offer) {   // problems(ads) gives one list of problems for each ad. What we read in an ad is kept, so a second look is quick
  const cities = citiesOf(offer.city), city = tidy(offer.city || ""), known = new Set(factsOf(offer).words), local = !!city && !allIndia(city), where = cities.map(k => cityOf(k).name).join(" and ") || city;
  const step = tidy(offer.first_step_more || ""), keys = whenOf(step), days = keys.filter(k => k.startsWith("day ")), times = keys.filter(k => k.startsWith("time ")), offered = Object.values(offer).map(v => tidy(v || "")).join(" ").toLowerCase(), seen = new WeakMap();
  const look = ad => { if (!seen.has(ad)) seen.set(ad, { ...used(ad, offer, cities, known), start: wordsOf(ad.hook)[0] || "", cta: new Set(wordsOf(ad.cta)), hurry: (tidy(`${ad.hook} ${ad.body} ${ad.cta}`).match(HURRY) || []).filter(m => !offered.includes(m.toLowerCase())), has: new Set(whenOf(ad.cta)) }); return seen.get(ad); };
  return ads => {
    const out = ads.map(() => []), all = ads.map(look), count = {}, near = [];
    all.forEach((one, n) => {   // places
      for (const p of one.wrong) out[n].push(local ? `${p} is not a place we know in ${where}. Take it out.` : `This offer is for all of India. Take out ${p}.`);
      for (const p of one.found) { count[p] = (count[p] || 0) + 1; if (count[p] > SAME_PLACE) out[n].push(`${p} is already in ${SAME_PLACE} other ads. Use another local detail.`); }
      if (one.found.length) near.push(n);
    });
    if (local) {
      for (const n of near.slice(LOCAL[1])) out[n].push("Too many ads are local. Make this one general, with no local detail.");
      for (const n of ads.map((_, n) => n).reverse().filter(n => !near.includes(n)).slice(0, Math.max(0, LOCAL[0] - near.length))) out[n].push(`Too few ads are local. Put one local detail of ${where} in the hook or body, where it fits this reader.`);
    }
    for (const n of ads.map((_, n) => n).filter(n => ads[n].hook.includes("?")).slice(QUESTIONS)) out[n].push("Too many hooks are questions. Make this hook a statement, with no question mark.");
    const starts = new Set(); all.forEach(({ start }, n) => { if (starts.has(start)) out[n].push(`Another hook also starts with "${start}". Start with a different word.`); starts.add(start); });
    if (ads.length >= 10) {
      const kinds = new Map(); ads.forEach((a, n) => { const k = a.style || ""; if (!kinds.has(k)) kinds.set(k, []); kinds.get(k).push(n); });
      for (const style of Object.keys(STYLES).filter(s => !kinds.has(s))) { const rows = [...kinds.values()].sort((a, b) => b.length - a.length).find(r => r.length > 1); if (rows) out[rows.pop()].push(`No hook is ${STYLES[style]} yet. Rewrite this hook as ${STYLES[style]}, with style "${style}".`); }
    }
    all.forEach(({ cta, hurry, has }, n) => {
      if (all.slice(0, n).some(b => { let same = 0; for (const w of cta) same += b.cta.has(w); return same / (cta.size + b.cta.size - same || 1) > 0.8; })) out[n].push("Another ad has nearly the same CTA. Keep the step, day and time, but give a different reason to act.");
      for (const m of hurry) out[n].push(`"${m}" is a false hurry. Take it out.`);
      if ((days.length && !days.some(k => has.has(k)) || times.length && !times.some(k => has.has(k))) && /^[\x00-\x7f‘’“”–—₹]*$/.test(ads[n].cta)) out[n].push(`The CTA must say the day and time: ${step.slice(0, 120)}`);
    });
    return out;
  };
}

export function howTo(offer) {   // the words Claude gets about local details, the mix and the CTAs
  const cities = citiesOf(offer.city), city = tidy(offer.city || ""); let place;
  if (!city || allIndia(city)) place = "This offer is for all of India. Do not name any city, area, road or local place anywhere. local is always \"\".";
  else {
    const rest = `Put one real local detail in the hook or body of ${LOCAL[0]} to ${LOCAL[1]} of these ads, where it fits this reader and this offer: an office area for office staff, a student area for students, a snack for a break. If no detail fits an ad, leave it out. Each detail may be in at most ${SAME_PLACE} ads. The other ads stay general, with no place, food or habit from one city.
  A local detail is only about the reader's own day. Never say or hint that the business has a branch, a class, students or customers in a place, unless the offer says so. Never put a place in the CTA, unless it is in the offer.
- local: the local detail in this ad, copied exactly from its hook or body, or "".`;
    const table = cities.map(k => `${cityOf(k).name}: ` + ["areas", "food", "life"].flatMap(kind => cityOf(k)[kind].map(d => `${forms(d[0])[0]} (${d[1]})`)).join(", ")).join("; ");
    place = cities.length ? `Use only details from this list. It says who each one fits. ${table}.\n  ${rest}` : `The offer is for the city or area in the offer. Use only its areas, roads, food, weather or daily habits that you are sure are real and well known there. If you are not sure, leave it out.\n  ${rest}`;
  }
  return `- Local details. ${place}
- style: the kind of hook. question; statement: a short plain line; story: a small scene; surprise: something they do not expect; callout: a direct call to one kind of person; contrast: "not this, but that". Use every style at least once. Together with the ads already used, at most ${QUESTIONS} hooks may have a question mark.
- Start every hook with a different first word.
- Every CTA uses the same true first step, with its day and time if the offer has them, but gives a different reason to act. No false hurry, such as "last chance" or "only a few seats left".`;
}
