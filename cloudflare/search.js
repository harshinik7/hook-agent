// Live search at /search. A press starts one Apify run, the browser asks for the result, and D1 keeps it for 24 hours.
// GET never starts a run. Only a POST from our own page can. The Apify token stays in this file's requests: never in an answer or a log.
// app/search.py follows the same rules in the Mac app.
const ACTOR = "curious_coder~facebook-ads-library-scraper", LIBRARY = "https://www.facebook.com/ads/library/?";
const DAY = 86_400_000, INDIA = 5.5 * 3_600_000;
export const ADS = 20, PER_DAY = 10, MAX_USD = 0.02, BODY = 1500;
const STUCK = 120_000;       // a start that never got its run number
const FIELDS = "ad_archive_id,is_active,start_date,start_date_formatted,collation_count,page_name,error,snapshot";

/* ---------- the word ---------- */
const ADDRESS = /:\/\/|^www\.|(^|[^A-Za-z0-9_])[A-Za-z0-9-]+\.(com|in|org|net|co|io|ai|app|shop|store|me|info|xyz)($|[^A-Za-z0-9_])/i;
export function cleanWord(value) {   // "" when we cannot use it
  if (typeof value !== "string" || value.length > 500 || !value.isWellFormed()) return "";
  const word = value.normalize("NFKC").replace(/[\p{Cc}\s]+/gu, " ").replace(/(?![\u200c\u200d])\p{Cf}/gu, "").trim(), size = [...word].length;
  return size >= 2 && size <= 80 && /[\p{L}\p{N}]/u.test(word) && !ADDRESS.test(word) ? word : "";
}
export const metaSearch = word => LIBRARY + new URLSearchParams({ active_status: "active", ad_type: "all", country: "IN", media_type: "all", q: word, search_type: "keyword_unordered" });
const today = () => new Date(Date.now() + INDIA).toISOString().slice(0, 10);

/* ---------- Apify ---------- */
class Trouble extends Error { constructor(code) { super("Apify"); this.code = code; } }   // 0: we cannot tell if Apify got it
const tokenOf = env => /^[\w-]{10,200}$/.test(env.APIFY_TOKEN || "") ? env.APIFY_TOKEN : "";
async function apify(env, path, body) {
  const base = /^http:\/\/127\.0\.0\.1:\d+$/.test(env.APIFY_TEST || "") ? env.APIFY_TEST : "https://api.apify.com/v2";   // tests use a made-up Apify on this computer
  let reply;
  try {
    reply = await fetch(base + path, { method: body ? "POST" : "GET", redirect: "manual", signal: AbortSignal.timeout(20_000), headers: { Authorization: "Bearer " + tokenOf(env), "Content-Type": "application/json" }, ...(body && { body: JSON.stringify(body) }) });
  } catch { throw new Trouble(0); }
  if (!reply.ok) { await reply.body?.cancel(); throw new Trouble(reply.status >= 500 ? 0 : reply.status); }
  try { return await reply.json(); } catch { throw new Trouble(0); }
}
const startRun = async (env, word) => (await apify(env, `/acts/${ACTOR}/runs?maxTotalChargeUsd=${MAX_USD}&timeout=300`,
  { urls: [{ url: metaSearch(word) }], count: ADS, limitPerSource: ADS, scrapeAdDetails: false, "scrapePageAds.activeStatus": "active", "scrapePageAds.countryCode": "IN" })).data.id;

/* ---------- one ad. The same as read_ad in app/apify.py. A missing part is null, never a guess ---------- */
const words = v => { v = v && typeof v === "object" ? v.text : v; v = typeof v === "string" ? v.trim() : ""; return v.includes("{{") ? "" : v; };
const cut = (text, n) => { if (text.length <= n) return text; const all = [...text]; return all.length > n ? all.slice(0, n).join("") : text; };
function split(text) {   // the first line is the hook. The rest is the body
  const lines = text.split(/\r\n|[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]/).map(l => l.trim()).filter(Boolean); let [hook = "", ...rest] = lines;
  if ([...hook].length > 160) { const at = hook.search(/[.!?।]\s/); if (at >= 0) { rest = [hook.slice(at + 2).trim(), ...rest]; hook = hook.slice(0, at + 2).trim(); } }
  return [hook, rest.join("\n")];
}
export function readAd(item, day) {
  if (!item || typeof item !== "object" || item.error || item.is_active === false || !/^\d+$/.test(item.ad_archive_id ?? "")) return null;
  const shot = item.snapshot && typeof item.snapshot === "object" ? item.snapshot : {}, cards = Array.isArray(shot.cards) ? shot.cards.filter(c => c && typeof c === "object") : [];
  const first = k => { let v = words(shot[k]); for (const c of cards) { if (v) break; v = words(c[k]); } return v; };
  let [hook, body] = split(first("body")); hook ||= first("title");
  const stamp = item.start_date, copies = item.collation_count, id = String(item.ad_archive_id);
  const started = typeof stamp === "number" && stamp > 0 ? new Date(stamp * 1000 + INDIA).toISOString().slice(0, 10) : /^\d{4}-\d\d-\d\d/.test(item.start_date_formatted || "") ? item.start_date_formatted.slice(0, 10) : null;
  const days = started && Math.round((Date.parse(day) - Date.parse(started)) / DAY);
  return { id, brand: words(item.page_name) || words(shot.page_name) || null, hook: cut(hook, 500) || null, body: (cut(body, BODY) === body ? body : cut(body, BODY).trimEnd() + "\u2026") || null, cta: cut(first("cta_text"), 200) || null,
    started, days: started && days >= 0 ? days : null, copies: Number.isInteger(copies) && copies > 0 ? copies : null, link: LIBRARY + "id=" + id };
}
export function readAds(items, day) {   // the same ad, or the same words from the same brand, is shown once
  const seen = new Set(), out = [];
  for (const item of Array.isArray(items) ? items : []) {
    const ad = out.length < ADS && readAd(item, day); if (!ad || !(ad.hook || ad.body)) continue;
    const same = JSON.stringify([ad.brand, ad.hook, ad.body]); if (seen.has(ad.id) || seen.has(same)) continue;
    seen.add(ad.id).add(same); out.push(ad);
  }
  return out;
}

/* ---------- the database ---------- */
const IS_ON = "EXISTS (SELECT 1 FROM settings WHERE name = 'live-search' AND value = 'on')";
const row = (db, key) => db.prepare("SELECT * FROM searches WHERE word = ?1 AND made > ?2").bind(key, Date.now() - DAY).first();
const settle = (db, r, state, run, ads = []) => db.prepare("UPDATE searches SET state = ?3, run = ?4, count = ?5, ads = ?6 WHERE word = ?1 AND claim = ?2").bind(r.word, r.claim, state, run, ads.length, JSON.stringify(ads));
const answer = (r, more = "") => r.state === "done" ? `{"state":"done","made":${r.made},"count":${r.count},"ads":${r.ads}${more}}` : `{"state":"${r.state === "failed" ? "failed" : "running"}"${more}}`;   // the ads are already JSON, so they are not read again
export const forget = db => db.batch([db.prepare("DELETE FROM searches WHERE made <= ?1").bind(Date.now() - DAY), db.prepare("DELETE FROM search_days WHERE day < ?1").bind(today())]);

async function begin(env, word) {
  const db = env.DB, key = word.toLowerCase(), claim = crypto.randomUUID(), now = Date.now(), day = today();
  if (!tokenOf(env)) return '{"state":"off"}';
  // One transaction: take the word only if nobody has it, live search is on and today has room. Then count it. So two presses can never both start.
  const got = await db.batch([
    db.prepare("DELETE FROM searches WHERE made <= ?1 OR (state = 'starting' AND made <= ?2) OR (word = ?3 AND state = 'failed')").bind(now - DAY, now - STUCK, key),
    db.prepare("INSERT OR IGNORE INTO search_days (day) VALUES (?1)").bind(day),
    db.prepare(`INSERT INTO searches (word, claim, made) SELECT ?1, ?2, ?3 WHERE ${IS_ON} AND (SELECT used FROM search_days WHERE day = ?4) < ?5 ON CONFLICT(word) DO NOTHING`).bind(key, claim, now, day, PER_DAY),
    db.prepare("UPDATE search_days SET used = used + 1 WHERE day = ?1 AND EXISTS (SELECT 1 FROM searches WHERE word = ?2 AND claim = ?3)").bind(day, key, claim),
    db.prepare("SELECT * FROM searches WHERE word = ?1").bind(key),
    db.prepare(`SELECT used, ${IS_ON} AS is_on FROM search_days WHERE day = ?1`).bind(day),
  ]);
  const mine = got[4].results[0], { used, is_on } = got[5].results[0], left = `,"left":${Math.max(0, PER_DAY - used)}`;
  if (!mine) return `{"state":"${is_on ? "limit" : "off"}"${left}}`;
  if (mine.claim !== claim) return answer(mine, left);        // saved already, or someone is searching it now
  try {
    const run = await startRun(env, word); if (!/^\w+$/.test(run)) throw new Trouble(0);
    await settle(db, mine, "running", run).run(); return answer({ state: "running" }, left);
  } catch (e) {   // a clear no from Apify costs nothing, so it does not count. If we cannot tell, it counts
    const code = e instanceof Trouble ? e.code : 0, stop = settle(db, mine, "failed", "error " + code);
    await db.batch(code ? [stop, db.prepare("UPDATE search_days SET used = used - 1 WHERE day = ?1 AND used > 0").bind(day)] : [stop]);
    return answer({ state: "failed" });
  }
}

async function look(env, word) {   // reading a finished run costs nothing
  const r = await row(env.DB, word.toLowerCase()); if (!r) return '{"state":"none"}';
  if (r.state === "starting" && Date.now() - r.made > STUCK) return answer({ state: "failed" });
  if (r.state !== "running") return answer(r);
  try {
    const run = (await apify(env, "/actor-runs/" + r.run)).data;
    if (!["SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"].includes(run.status)) return answer(r);
    const ads = readAds(await apify(env, `/datasets/${encodeURIComponent(run.defaultDatasetId)}/items?clean=1&limit=30&fields=${FIELDS}`), today());
    if (!ads.length && run.status !== "SUCCEEDED") { await settle(env.DB, r, "failed", "run " + run.status).run(); return answer({ state: "failed" }); }
    await settle(env.DB, r, "done", r.run, ads).run(); return answer({ ...r, state: "done", count: ads.length, ads: JSON.stringify(ads) });
  } catch (e) {
    if (e instanceof Trouble && [401, 403, 404].includes(e.code)) { await settle(env.DB, r, "failed", "error " + e.code).run(); return answer({ state: "failed" }); }
    if (!(e instanceof Trouble)) throw e;
    return answer(r);   // busy or no connection: the browser asks again
  }
}

async function ready(env) {
  const r = await env.DB.prepare(`SELECT ${IS_ON} AS is_on, coalesce((SELECT used FROM search_days WHERE day = ?1), 0) AS used`).bind(today()).first();
  return JSON.stringify({ state: r.is_on && tokenOf(env) ? "ready" : "off", left: Math.max(0, PER_DAY - r.used) });
}

export async function liveSearch(request, env, url, readBody) {   // gives back [code, JSON]
  if (request.method === "GET") {
    if (!url.searchParams.has("word")) return [200, await ready(env)];
    const word = cleanWord(url.searchParams.get("word")); return word ? [200, await look(env, word)] : [400, '{"state":"bad"}'];
  }
  if (request.method !== "POST") return [405, '{"state":"bad"}'];
  if (request.headers.get("Origin") !== url.origin) return [403, '{"state":"bad"}'];   // only our own page
  const body = await readBody(request, url), word = Object.keys(body).length === 1 && cleanWord(body.word);
  return word ? [200, await begin(env, word)] : [400, '{"state":"bad"}'];
}
