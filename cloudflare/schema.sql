-- The database for client links. No names, emails, phone numbers or visitor addresses.
-- "link" is a one-way fingerprint of the code in the web address, so the database never holds a link that works.
CREATE TABLE IF NOT EXISTS links (
  link TEXT PRIMARY KEY,
  expires INTEGER NOT NULL,
  off INTEGER NOT NULL DEFAULT 0,
  top TEXT NOT NULL DEFAULT '[]',
  top_rev TEXT NOT NULL DEFAULT 'start',
  minute INTEGER NOT NULL DEFAULT 0,
  hits INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS ads (
  link TEXT NOT NULL,
  id INTEGER NOT NULL,
  hook TEXT NOT NULL,
  body TEXT NOT NULL,
  cta TEXT NOT NULL,
  art TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'waiting',
  draft TEXT,
  rev TEXT NOT NULL DEFAULT 'start',
  PRIMARY KEY (link, id)
);
-- What the fact check may compare with: the numbers, days and names of the offer. The client link never shows it.
CREATE TABLE IF NOT EXISTS facts (
  link TEXT PRIMARY KEY,
  facts TEXT NOT NULL
);
-- Live search. Only the word, the time, the count and the short ad results, for 24 hours. Nothing about the visitor.
CREATE TABLE IF NOT EXISTS searches (
  word TEXT PRIMARY KEY,
  claim TEXT NOT NULL,
  made INTEGER NOT NULL,
  state TEXT NOT NULL DEFAULT 'starting',
  run TEXT NOT NULL DEFAULT '',
  count INTEGER NOT NULL DEFAULT 0,
  ads TEXT NOT NULL DEFAULT '[]'
);
-- How many new searches started today, for the whole website.
CREATE TABLE IF NOT EXISTS search_days (
  day TEXT PRIMARY KEY,
  used INTEGER NOT NULL DEFAULT 0
);
-- The on/off switch of live search. It is off until you turn it on.
CREATE TABLE IF NOT EXISTS settings (
  name TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
