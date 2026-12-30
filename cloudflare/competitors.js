// The list of saved real ads, for the API and MCP. It only reads saved_ads.json and never starts a live search. There are no full ad bodies in it.
import saved from "./saved_ads.json";

const ADS = saved.ads, SIZE = 10;
export const KINDS = { education: "Education brands", coach: "Coaches in many fields", d2c: "Skincare brands (D2C)" };
const NOTE = "These are saved ads, not a live search. They are real ads from Meta Ad Library in India. The days are counted up to saved_on. A long-running ad is a clue, not proof. null means not saved. The summaries are in our words. The hooks belong to the brands, so do not copy them. The skincare ads are never used as lessons for a coach.";
const low = words => (words || "").trim().toLowerCase();

export function search({ word, brand, field, language, page = 1 }) {
  const [w, b, f, l] = [word, brand, field, language].map(low);
  const found = ADS.filter(a => (!w || low([a.hook, a.summary, a.cta, a.brand].filter(Boolean).join("\n")).includes(w)) && (!b || low(a.brand).includes(b))
    && (!f || f === a.kind || f === low(a.field)) && (!l || low(a.language).split(" and ").includes(l)));
  return { note: NOTE, count: found.length, page, pages: Math.ceil(found.length / SIZE), ads: found.slice((page - 1) * SIZE, page * SIZE) };
}
