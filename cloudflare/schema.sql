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
-- "Start with my offer": only counts. Never an offer, an ad or an address of a visitor. Old rows are deleted every hour.
CREATE TABLE IF NOT EXISTS live_days (
  day TEXT PRIMARY KEY,
  used INTEGER NOT NULL DEFAULT 0,
  salt TEXT NOT NULL
);
-- "who" is a code made from the address and the random "salt" of that day. After the day it cannot be matched with anybody.
CREATE TABLE IF NOT EXISTS live_people (
  who TEXT PRIMARY KEY,
  day TEXT NOT NULL,
  used INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS live_runs (
  run TEXT PRIMARY KEY,
  made INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS live_steps (
  run TEXT NOT NULL,
  step TEXT NOT NULL,
  used INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (run, step)
);
-- The website has no live search any more. These held only search words and results, for 24 hours.
DROP TABLE IF EXISTS searches;
DROP TABLE IF EXISTS search_days;
DROP TABLE IF EXISTS settings;
