// Runs on Cloudflare. It serves private client links (/c/<code>) and a small read-only API of the public example (/api).
// All other pages are plain files from site/.
import example from "./site/data.json";

const LIMITS = { hook: 300, body: 1200, cta: 200 };
const WHY = 200, BIGGEST = 40_000, PER_MINUTE = 120;
const CODE = /^[A-Za-z0-9_-]{32}$/, REV = /^[a-z0-9]{5,40}$/;
const SAFE = { "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY" };
const PRIVATE = { ...SAFE, "Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow, noarchive" };
const SAY = {
  400: "We could not read that change.", 403: "This page can only be used from its own link.", 404: "This link does not work. Please check it, or ask for a new one.",
  405: "This cannot be done here.", 410: "This link has stopped working. Please ask for a new one.", 413: "That text is too long.", 429: "That was very fast. Please wait a minute.",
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
    if (parts[0] === "api") return api(request, url, parts);
    return html(plainPage("There is no page here.", '<a href="/">Go to Hook Agent</a>'), 404, SAFE);
  },
};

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
    throw new Stop(["data", "ad", "top"].includes(what) ? 405 : 404);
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
const adOut = a => ({ id: a.id, hook: a.hook, body: a.body, cta: a.cta, status: a.status, draft: parsed(a.draft, null), rev: a.rev });
async function allAds(db, link) {
  const { results } = await db.prepare("SELECT * FROM ads WHERE link = ?1 ORDER BY id").bind(link.link).all();
  return { written: results.map(adOut), top: parsed(link.top, []), topRev: link.top_rev };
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
  const draft = body.draft && JSON.stringify(words(body.draft, true));
  const done = await db.prepare("UPDATE ads SET hook = ?1, body = ?2, cta = ?3, status = ?4, draft = ?5, rev = ?6 WHERE link = ?7 AND id = ?8 AND rev IN (SELECT value FROM json_each(?9))")
    .bind(said.hook, said.body, said.cta, body.status, draft, body.rev, link.link, body.id, seen).run();
  if (done.meta.changes) return { saved: body.rev };
  const now = await db.prepare("SELECT * FROM ads WHERE link = ?1 AND id = ?2").bind(link.link, body.id).first();
  if (!now) throw new Stop(404);
  if (["hook", "body", "cta"].every(k => now[k] === said[k]) && now.status === body.status && now.draft === draft) return { saved: now.rev };
  return conflict(adOut(now));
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
const HOOKS = example.written.filter(a => a.body && a.cta).map(({ id, hook, body, cta, move }) => ({ id, hook, body, cta, move }));
const OPEN = { ...SAFE, "Cache-Control": "public, max-age=300", "Access-Control-Allow-Origin": "*" };
function api(request, url, parts) {
  const no = (code, say) => json({ error: say }, code, { ...OPEN, "Cache-Control": "no-store", ...(code === 405 && { Allow: "GET, HEAD" }) });
  if (!["GET", "HEAD"].includes(request.method)) return no(405, "You can only read here.");
  const [, what, id] = parts;
  if (!what && parts.length <= 2) return html(apiPage(url.origin), 200, { ...SAFE, "Cache-Control": "public, max-age=300", "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; font-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'" });
  if (what !== "hooks" || parts.length > 3) return no(404, "There is nothing here. Try /api/hooks");
  if (id) { const hook = /^\d{1,6}$/.test(id) && HOOKS.find(h => h.id === +id); return hook ? json(hook, 200, OPEN) : no(404, "There is no hook with that number."); }
  const word = (url.searchParams.get("word") || "").trim().toLowerCase(), move = (url.searchParams.get("move") || "").trim().toLowerCase();
  if (word.length > 50 || move.length > 50) return no(400, "Please use 50 letters or fewer.");
  const found = HOOKS.filter(h => (!word || `${h.hook}\n${h.body}\n${h.cta}`.toLowerCase().includes(word)) && (!move || h.move.toLowerCase().includes(move)));
  return json({ count: found.length, hooks: found }, 200, OPEN);
}

/* ---------- two small pages ---------- */
const LOOK = `@font-face{font-family:Inter;src:url(/fonts/inter-latin.woff2) format("woff2");font-weight:100 900;font-display:swap}
:root{--page:#fff;--soft:#F6F7F9;--ink:#0B0D12;--grey:#5B6270;--line:#E3E6EB;--blue:#1D4ED8}@media(prefers-color-scheme:dark){:root{--page:#0B0D12;--soft:#13161D;--ink:#F3F5F8;--grey:#A3ABBA;--line:#272C36;--blue:#7AA2FF}}
*{box-sizing:border-box}body{margin:0;background:var(--page);color:var(--ink);font:400 16px/1.55 Inter,system-ui,sans-serif;padding:clamp(40px,8vh,80px) clamp(20px,5vw,40px)}
main{max-width:760px;margin:auto}h1{font-size:clamp(26px,3vw,32px);line-height:1.2;letter-spacing:-.02em;font-weight:650;margin:0 0 12px;text-wrap:balance}h2{font-size:19px;line-height:1.3;font-weight:650;margin:32px 0 8px;padding-top:32px;border-top:1px solid var(--line)}p{margin:0 0 12px;color:var(--grey)}a{color:var(--blue);font-weight:600;text-underline-offset:3px;overflow-wrap:anywhere}
pre{background:var(--soft);border:1px solid var(--line);border-radius:8px;padding:16px;margin:0;font:500 14px/1.55 ui-monospace,Menlo,monospace;white-space:pre-wrap;overflow-wrap:anywhere}ul{margin:0;padding-left:20px}li{margin:6px 0}`;
const frame = (title, inside) => `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark"><title>${title}</title><style>${LOOK}</style></head><body><main>${inside}</main></body></html>`;
const plainPage = (say, more = "") => frame("Hook Agent", `<h1>${escape(say)}</h1><p>${more}</p>`);
function apiPage(origin) {
  const first = HOOKS[0], moves = [...new Set(HOOKS.map(h => h.move))], at = escape(origin);
  return frame("Hook Agent API", `<h1>Hook Agent API</h1><p>Read our example ads with your own code. A person approved each one. It is free and needs no key.</p>
<h2>Example</h2><p>Open <a href="/api/hooks/${first?.id ?? 1}">${at}/api/hooks/${first?.id ?? 1}</a> and you get:</p><pre>${escape(JSON.stringify(first ?? {}, null, 2))}</pre>
<h2>Addresses</h2><ul><li><a href="/api/hooks">/api/hooks</a> gives all ${HOOKS.length} ads.</li><li><a href="/api/hooks?word=email">/api/hooks?word=email</a> gives the ads with that word.</li>${moves[0] ? `<li><a href="/api/hooks?move=${encodeURIComponent(moves[0])}">/api/hooks?move=${escape(moves[0])}</a> gives the ads that use that move.</li>` : ""}</ul>
<h2>Moves</h2><p>A move is the way a hook starts.</p><ul>${moves.map(m => `<li>${escape(m)}</li>`).join("")}</ul><p>The course in these ads is invented. Please do not run them.</p>`);
}
