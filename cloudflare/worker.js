// Runs on Cloudflare. It serves private client links (/c/<code>), a small read-only API of the two public examples (/api) and MCP (/mcp).
// Live search is at /search. All other pages are plain files from site/.
import { search, KINDS } from "./competitors.js";
import { liveSearch, forget } from "./search.js";
import { EXAMPLES, FIRST } from "./examples.js";
import { checkFacts } from "../site/facts.js";
import { mcp } from "./mcp.js";

const LIMITS = { hook: 300, body: 1200, cta: 200 };
const WHY = 200, BIGGEST = 40_000, PER_MINUTE = 120;
const CODE = /^[A-Za-z0-9_-]{32}$/, REV = /^[a-z0-9]{5,40}$/;
const SAFE = { "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY" };
const PRIVATE = { ...SAFE, "Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow, noarchive" };
const SAY = {
  400: "We could not read that change.", 403: "This page can only be used from its own link.", 404: "This link does not work. Please check it, or ask for a new one.",
  405: "This cannot be done here.", 410: "This link has stopped working. Please ask for a new one.", 413: "That text is too long.", 422: "Something in this ad does not match the offer.", 429: "That was very fast. Please wait a minute.",
  500: "Something went wrong. Please try again.",
};

class Stop extends Error { constructor(code, more) { super(SAY[code]); this.code = code; this.more = more; } }
const json = (body, status = 200, headers = PRIVATE) => new Response(JSON.stringify(body), { status, headers: { ...headers, "Content-Type": "application/json; charset=utf-8" } });
const html = (body, status, headers) => new Response(body, { status, headers: { ...headers, "Content-Type": "text/html; charset=utf-8" } });
const escape = text => String(text).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);

export default {
  async fetch(request, env) {
    const url = new URL(request.url), parts = url.pathname.split("/").slice(1);
    if (parts[0] === "c") return client(request, env, url, parts);
    if (url.pathname === "/mcp") return mcp(request, url);
    if (url.pathname === "/search") return liveAds(request, env, url);
    if (parts[0] === "api") return api(request, url, parts);
    return html(plainPage("There is no page here.", '<a href="/">Go to Hook Agent</a>'), 404, SAFE);
  },
  async scheduled(event, env) { await forget(env.DB); },
};

/* ---------- live search ---------- */
async function liveAds(request, env, url) {
  const send = (code, body) => new Response(body, { status: code, headers: { ...PRIVATE, "Content-Type": "application/json; charset=utf-8" } });
  try { return send(...await liveSearch(request, env, url, readBody)); }
  catch (e) {
    if (e instanceof Stop) return send(e.code, '{"state":"bad"}');
    console.error("Problem:", e.name);   // never the word or the token
    return send(500, '{"state":"failed"}');
  }
}

/* ---------- client links ---------- */
async function client(request, env, url, parts) {
  const wantsPage = parts.length === 2;
  try {
    const [, code, what] = parts;
    if (!CODE.test(code || "") || parts.length > 3) throw new Stop(404);
    const link = await openLink(env.DB, code);
    if (wantsPage) return await clientPage(request, env, url);
    if (what === "data" && request.method === "GET") return json(await allAds(env.DB, link));
    if ((what === "ad" || what === "top") && request.method === "POST") return json(await (what === "ad" ? saveAd : saveTop)(env.DB, link, await readBody(request, url)));
    if (what === "check" && request.method === "POST") { const body = await readBody(request, url); only(body, Object.keys(LIMITS)); return json({ check: check(words(body, true), await knownFacts(env.DB, link)) }); }
    throw new Stop(["data", "ad", "top", "check"].includes(what) ? 405 : 404);
  } catch (e) {
    const code = e instanceof Stop ? e.code : 500;
    if (code === 500) console.error("Problem:", e.name);   // never the text or the link
    if (wantsPage) return html(plainPage(SAY[code]), code, PRIVATE);
    return json({ error: SAY[code], ...e.more }, code);
  }
}

async function openLink(db, code) {
  const bytes = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(code));
  const link = [...new Uint8Array(bytes)].map(b => b.toString(16).padStart(2, "0")).join("");
  const minute = Math.floor(Date.now() / 60_000);
  // Count this visit and read the link in one step. Too many in one minute: no row changes.
  const row = await db.prepare("UPDATE links SET hits = CASE WHEN minute = ?2 THEN hits + 1 ELSE 1 END, minute = ?2 WHERE link = ?1 AND off = 0 AND expires > ?3 AND NOT (minute = ?2 AND hits >= ?4) RETURNING *")
    .bind(link, minute, Date.now(), PER_MINUTE).first();
  if (row) return row;
  const why = await db.prepare("SELECT off, expires FROM links WHERE link = ?1").bind(link).first();
  throw new Stop(!why ? 404 : why.off || why.expires <= Date.now() ? 410 : 429);
}

async function clientPage(request, env, url) {
  if (!["GET", "HEAD"].includes(request.method)) throw new Stop(405);
  const file = await env.ASSETS.fetch(new Request(new URL("/", url)));
  if (!file.ok) throw new Stop(500);
  const nonce = crypto.randomUUID();
  const page = (await file.text()).replace('data-mode="example"', 'data-mode="client"').replace("<script>", `<script nonce="${nonce}">`)
    .replace("<title>Hook Agent</title>", '<title>Your ads</title>\n<meta name="robots" content="noindex, nofollow, noarchive">');
  return html(page, 200, { ...PRIVATE, "Content-Security-Policy": `default-src 'none'; script-src 'nonce-${nonce}'; style-src 'unsafe-inline'; font-src 'self'; img-src data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'` });
}

const parsed = (text, other) => { try { return JSON.parse(text) ?? other; } catch { return other; } };
// The facts of the offer stay here. The page gets only the answer for its own words. Links made before the fact check have none
const knownFacts = async (db, link) => parsed((await db.prepare("SELECT facts FROM facts WHERE link = ?1").bind(link.link).first().catch(() => null))?.facts, null);
const check = (ad, known) => { const found = known && checkFacts(ad, known); return found && { wrong: found.wrong.map(w => ({ say: w.say, fact: "" })), maybe: found.maybe, names: found.names }; };
const adOut = (a, known) => ({ id: a.id, hook: a.hook, body: a.body, cta: a.cta, status: a.status, draft: parsed(a.draft, null), rev: a.rev, check: check(a, known) });
async function allAds(db, link) {
  const { results } = await db.prepare("SELECT * FROM ads WHERE link = ?1 ORDER BY id").bind(link.link).all();
  const known = await knownFacts(db, link);
  return { written: results.map(a => adOut(a, known)), top: parsed(link.top, []), topRev: link.top_rev };
}

/* ---------- reading what a visitor sends ---------- */
async function readBody(request, url) {
  const from = request.headers.get("Origin");
  if ((from && from !== url.origin) || !/^application\/json\b/i.test(request.headers.get("Content-Type") || "")) throw new Stop(403);
  if (+request.headers.get("Content-Length") > BIGGEST) throw new Stop(413);
  let size = 0; const chunks = [];
  for await (const chunk of request.body || []) { size += chunk.length; if (size > BIGGEST) throw new Stop(413); chunks.push(chunk); }
  let body;
  try { body = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(await new Blob(chunks).arrayBuffer())); } catch { throw new Stop(400); }
  if (!isObject(body)) throw new Stop(400);
  return body;
}
const isObject = x => typeof x === "object" && x !== null && !Array.isArray(x);
const only = (o, keys) => { if (!isObject(o) || Object.keys(o).length !== keys.length || !keys.every(k => Object.hasOwn(o, k))) throw new Stop(400); };
function text(value, limit, mayBeEmpty) {
  if (typeof value !== "string" || !value.isWellFormed()) throw new Stop(400);
  const clean = value.replace(/[\u0000-\u001f\u007f\s]+/g, " ").trim();
  if ([...clean].length > limit) throw new Stop(413);
  if (!clean && !mayBeEmpty) throw new Stop(400);
  return clean;
}
function words(o, mayBeEmpty) { return Object.fromEntries(Object.entries(LIMITS).map(([k, limit]) => [k, text(o[k], limit, mayBeEmpty)])); }
function revs(body) {   // "rev" names this change. "bases" are the versions this browser has seen or sent
  if (typeof body.rev !== "string" || !REV.test(body.rev) || !Array.isArray(body.bases) || !body.bases.length || body.bases.length > 60 || !body.bases.every(b => typeof b === "string" && REV.test(b))) throw new Stop(400);
  return JSON.stringify([...body.bases, body.rev]);
}

/* ---------- saving ---------- */
async function saveAd(db, link, body) {
  only(body, ["id", "status", "hook", "body", "cta", "draft", "rev", "bases"]);
  if (!Number.isSafeInteger(body.id) || !["yes", "no", "waiting"].includes(body.status)) throw new Stop(400);
  const said = words(body), seen = revs(body);
  if (body.draft !== null) only(body.draft, Object.keys(LIMITS));
  const draft = body.draft && JSON.stringify(words(body.draft, true)), known = await knownFacts(db, link);
  const wrong = body.status === "yes" && check(said, known)?.wrong;
  if (wrong?.length) throw new Stop(422, { check: check(said, known) });   // a wrong fact cannot get a Yes
  const done = await db.prepare("UPDATE ads SET hook = ?1, body = ?2, cta = ?3, status = ?4, draft = ?5, rev = ?6 WHERE link = ?7 AND id = ?8 AND rev IN (SELECT value FROM json_each(?9))")
    .bind(said.hook, said.body, said.cta, body.status, draft, body.rev, link.link, body.id, seen).run();
  if (done.meta.changes) return { saved: body.rev };
  const now = await db.prepare("SELECT * FROM ads WHERE link = ?1 AND id = ?2").bind(link.link, body.id).first();
  if (!now) throw new Stop(404);
  if (["hook", "body", "cta"].every(k => now[k] === said[k]) && now.status === body.status && now.draft === draft) return { saved: now.rev };
  return conflict(adOut(now, known));
}

async function saveTop(db, link, body) {
  only(body, ["top", "rev", "bases"]);
  const seen = revs(body);
  if (!Array.isArray(body.top) || body.top.length > 3) throw new Stop(400);
  const top = body.top.map(t => { only(t, ["id", "why"]); if (!Number.isSafeInteger(t.id)) throw new Stop(400); return { id: t.id, why: text(t.why, WHY, true) }; });
  if (new Set(top.map(t => t.id)).size !== top.length) throw new Stop(400);
  const known = await db.prepare("SELECT count(*) AS n FROM ads WHERE link = ?1 AND id IN (SELECT value FROM json_each(?2))").bind(link.link, JSON.stringify(top.map(t => t.id))).first();
  if (known.n !== top.length) throw new Stop(404);
  const done = await db.prepare("UPDATE links SET top = ?1, top_rev = ?2 WHERE link = ?3 AND top_rev IN (SELECT value FROM json_each(?4))").bind(JSON.stringify(top), body.rev, link.link, seen).run();
  if (done.meta.changes) return { saved: body.rev };
  const now = await db.prepare("SELECT top, top_rev FROM links WHERE link = ?1").bind(link.link).first();
  if (!now) throw new Stop(404);
  if (now.top === JSON.stringify(top)) return { saved: now.top_rev };
  return conflict({ top: parsed(now.top, []), rev: now.top_rev });
}
const conflict = other => ({ other });   // someone changed it on another device. The page shows both

/* ---------- the public API: only the approved example ads ---------- */
const HOOKS = EXAMPLES[FIRST].ads;
const OPEN = { ...SAFE, "Cache-Control": "public, max-age=300", "Access-Control-Allow-Origin": "*" };
function api(request, url, parts) {
  const no = (code, say) => json({ error: say }, code, { ...OPEN, "Cache-Control": "no-store", ...(code === 405 && { Allow: "GET, HEAD" }) });
  if (!["GET", "HEAD"].includes(request.method)) return no(405, "You can only read here.");
  const [, what, id] = parts;
  if (!what && parts.length <= 2) return html(apiPage(url.origin), 200, { ...SAFE, "Cache-Control": "public, max-age=300", "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; font-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'" });
  if (what === "examples" && parts.length === 2) return json({ examples: Object.entries(EXAMPLES).map(([example, x]) => ({ example, name: x.name, note: x.note, count: x.ads.length })) }, 200, OPEN);
  if (what === "competitors" && parts.length === 2) {
    const asked = Object.fromEntries(["word", "brand", "field", "language"].map(k => [k, url.searchParams.get(k) || ""])), page = url.searchParams.get("page") || "1";
    if (Object.values(asked).some(v => v.length > 80)) return no(400, "Please use 80 letters or fewer.");
    if (!/^[1-9]\d{0,3}$/.test(page)) return no(400, "page must be a whole number, 1 or more.");
    return json(search({ ...asked, page: +page }), 200, OPEN);
  }
  if (what !== "hooks" && what !== "top3" || parts.length > (what === "top3" ? 2 : 3)) return no(404, "There is nothing here. Try /api/hooks");
  const asked = url.searchParams.get("example") || FIRST;
  if (!Object.hasOwn(EXAMPLES, asked)) return no(400, "There is no example with that name. Try /api/examples");
  const { ads, top, label, note } = EXAMPLES[asked];
  if (what === "top3") return json({ example: asked, note: `${note} They have not run yet, so these are picks, not results.`, top3: top }, 200, OPEN);
  if (id) { const hook = /^\d{1,6}$/.test(id) && ads.find(h => h.id === +id); return hook ? json({ ...label, ...hook }, 200, OPEN) : no(404, "There is no hook with that number."); }
  const word = (url.searchParams.get("word") || "").trim().toLowerCase(), move = (url.searchParams.get("move") || "").trim().toLowerCase();
  if (word.length > 50 || move.length > 50) return no(400, "Please use 50 letters or fewer.");
  const found = ads.filter(h => (!word || `${h.hook}\n${h.body}\n${h.cta}`.toLowerCase().includes(word)) && (!move || h.move.toLowerCase().includes(move)));
  return json({ ...label, count: found.length, hooks: found }, 200, OPEN);
}

/* ---------- two small pages ---------- */
const LOOK = `@font-face{font-family:Newsreader;src:url(/fonts/newsreader-latin.woff2) format("woff2");font-weight:200 800;font-display:swap}@font-face{font-family:Inter;src:url(/fonts/inter-latin.woff2) format("woff2");font-weight:100 900;font-display:swap}@font-face{font-family:"Plex Mono";src:url(/fonts/plex-mono-latin.woff2) format("woff2");font-display:swap}
*{box-sizing:border-box}body{margin:0;background:#171614;color:#FFFCEE;font:400 18px/1.6 Inter,system-ui,sans-serif;padding:clamp(10px,1.6vw,24px)}h1,h2{font-family:Newsreader,Georgia,serif;font-weight:300;letter-spacing:-.022em;line-height:1.1;margin:0 0 16px;text-wrap:balance}h1{font-size:clamp(42px,5.6vw,76px)}h2{font-size:clamp(30px,3.2vw,42px)}main>:first-child:last-child{min-height:60vh;display:grid;align-content:center}
.top{background:linear-gradient(#FFFCEE 8%,#EDEAF6 52%,#CFCFFB);color:#171614;border-radius:clamp(24px,2.6vw,36px);padding:clamp(52px,8vw,110px) clamp(20px,4.5vw,68px);text-align:center}.top p{font-size:20px;margin:0 auto;max-width:32em}.top a{color:#403C9C}.label{font:400 14px/1.5 "Plex Mono",ui-monospace,Menlo,monospace;text-transform:uppercase;letter-spacing:.02em}.top .label{font-size:14px;margin-bottom:14px}
.rest{margin-top:clamp(12px,1.6vw,20px);display:grid;gap:clamp(12px,1.6vw,20px)}.rest section{background:#FFFCEE;color:#171614;border-radius:clamp(18px,1.8vw,24px);padding:clamp(24px,4vw,56px)}.rest section>*{max-width:900px;margin-inline:auto}p{margin:0 0 14px}a{color:#403C9C;font-weight:500;text-underline-offset:4px;overflow-wrap:anywhere}a:focus-visible{outline:3px solid currentColor;outline-offset:3px}
pre{background:#F4EEDB;border:1px solid #E6DFC8;border-radius:12px;padding:20px;margin:0 auto 18px;font:400 16px/1.6 "Plex Mono",ui-monospace,Menlo,monospace;white-space:pre-wrap;overflow-wrap:anywhere}ul{margin:0 auto 14px;padding-left:22px}li{margin:8px 0}`;
const frame = (title, inside) => `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="dark"><title>${title}</title><style>${LOOK}</style></head><body><main>${inside}</main></body></html>`;
const plainPage = (say, more = "") => frame("Hook Agent", `<div class="top"><h1>${escape(say)}</h1><p>${more}</p></div>`);
function apiPage(origin) {
  const first = HOOKS[0], moves = [...new Set(HOOKS.map(h => h.move))], at = escape(origin);
  return frame("Hook Agent API", `<div class="top"><p class="label">Hook Agent</p><h1>API and MCP</h1><p>Read our example ads with your own code or with Claude. A person approved each one. It is free and needs no key.</p></div><div class="rest">
<section><h2>Connect with MCP</h2><p>MCP lets Claude read the example ads and the 3 writing guides by itself. Type this line in Terminal:</p><pre>claude mcp add --transport http hook-agent ${at}/mcp</pre><p>It has 5 tools, and they can only read: list_hooks, get_hook, get_top3, get_skill and search_competitors. You get AI at Work unless you ask for the example &quot;speak-up&quot;.</p></section>
<section><h2>API example</h2><p>Open <a href="/api/hooks/${first?.id ?? 1}">${at}/api/hooks/${first?.id ?? 1}</a> and you get:</p><pre>${escape(JSON.stringify(first ?? {}, null, 2))}</pre></section>
<section><h2>Addresses</h2><ul><li><a href="/api/hooks">/api/hooks</a> gives all ${HOOKS.length} ads.</li><li><a href="/api/hooks?word=email">/api/hooks?word=email</a> gives the ads with that word.</li>${moves[0] ? `<li><a href="/api/hooks?move=${encodeURIComponent(moves[0])}">/api/hooks?move=${escape(moves[0])}</a> gives the ads that use that move.</li>` : ""}</ul></section>
<section><h2>The second example</h2><p>Speak Up at Work is a spoken English coach. <b>${escape(EXAMPLES["speak-up"].note)}</b></p><ul><li><a href="/api/examples">/api/examples</a> lists both examples.</li><li><a href="/api/hooks?example=speak-up">/api/hooks?example=speak-up</a> gives its ${EXAMPLES["speak-up"].ads.length} ads.</li><li><a href="/api/hooks/18?example=speak-up">/api/hooks/18?example=speak-up</a> gives one ad.</li><li><a href="/api/top3?example=speak-up">/api/top3?example=speak-up</a> gives the top 3 and why.</li></ul></section>
<section><h2>Saved competitor ads</h2><p>These are saved ads, not a live search. We saved them from Meta Ad Library in India on 26 and 29 December 2026. You get 10 at a time. The body is a short summary in our words. null means not saved. A long-running ad is a clue, not proof.</p><ul><li><a href="/api/competitors">/api/competitors</a> gives the first 10.</li><li><a href="/api/competitors?page=2">/api/competitors?page=2</a> gives the next 10.</li><li><a href="/api/competitors?word=free&amp;field=education&amp;language=english">/api/competitors?word=free&amp;field=education&amp;language=english</a> uses filters. You can also use brand.</li><li>field can be ${Object.keys(KINDS).join(", ")}, or a smaller field such as career.</li></ul></section>
<section><h2>Moves</h2><p>A move is the way a hook starts.</p><ul>${moves.map(m => `<li>${escape(m)}</li>`).join("")}</ul><p>Both examples are invented. Please do not run these ads.</p></section></div>`);
}
