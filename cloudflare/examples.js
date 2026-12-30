// The two finished examples, for the API and MCP. The website itself shows only AI at Work. Without a name you always get AI at Work, as before.
import work from "../site/data.json";
import coach from "./speak_up.json";

const full = data => data.written.filter(a => a.body && a.cta).map(({ id, hook, body, cta, move }) => ({ id, hook, body, cta, move }));
const seconds = hook => Math.round(hook.split(/\s+/).filter(w => /[\p{L}\p{N}]/u.test(w)).length / 2.5 * 10) / 10;   // the same estimate as on the page: 2.5 words a second
const top = (data, ads) => data.top.map((t, i) => ({ place: i + 1, ...ads.find(a => a.id === t.id), why: t.why })).filter(t => t.id);

export const FIRST = "ai-at-work", workAds = full(work), coachAds = full(coach).map(a => ({ ...a, seconds: seconds(a.hook) }));
export const EXAMPLES = {
  "ai-at-work": { name: "AI at Work", note: "The course is invented. Please do not run these ads.", ads: workAds, top: top(work, workAds), label: {} },
  // "label" goes into every answer with these ads, so nobody can miss it
  "speak-up": { name: "Speak Up at Work", note: coach.note, ads: coachAds, top: top(coach, coachAds), label: { example: "speak-up", note: coach.note } },
};
