"""Run: python tests.py    (no Claude needed; replies are faked)"""
import json
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from unittest import mock

import agent
import build_site
import pick_ads
import profit

OFFER = (agent.DATA / "offer.sample.md").read_text(encoding="utf-8").replace("MADE UP, for testing only", "real")
IDEAS = ["Boss calls. You freeze", "Emails perfect, calls scary", "Nobody hears your best idea", "Mute button is your friend",
         "Client speaks fast, you nod", "Same skills, louder colleague", "Translate, pause, lose the moment", "Interview went blank again",
         "Standup is your worst hour", "Aap jaante ho, bolte nahi", "Promotion went to the talker", "Rehearsing hello before a call",
         "One question ruins your day", "Your slides speak, you don't", "Coffee chat in English? Skip", "Grammar right, voice gone",
         "Camera off, mic off, idea lost", "Late reply because of English", "Manager asked. Silence", "Team laughs, you missed it",
         "Zoom invite, instant stress", "Kal presentation hai, neend nahi"]


def fake(count, texts=None, **extra):
    texts = texts or IDEAS
    return json.dumps([{"text": texts[n], "opener": agent.OPENERS[n % 6], "strength": 9 - n % 5, "why": "Clear moment",
                        "based_on": ["h01"], **extra} for n in range(count)])


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.p = agent.Project()
        self.p.out = Path(self.dir.name) / "output"
        self.p.new_path = self.p.out / "new_hooks.json"
        self.p.offer_path = Path(self.dir.name) / "offer.md"

    def tearDown(self):
        self.dir.cleanup()

    def write(self, *replies, more=False):
        with mock.patch.object(agent, "ask_claude", side_effect=list(replies)) as m:
            self.p.write_hooks(more)
        return m

    def ready(self):
        self.p.save_offer(OFFER)
        self.write(fake(22), fake(15))


class Data(unittest.TestCase):
    def test_shipped_data_is_valid(self):
        hooks = agent.load_hooks()
        labels = agent.load_labels(hooks)
        self.assertGreaterEqual(sum(h["recent"] for h in hooks), 30)
        ids = {h["id"] for h in hooks}
        self.assertTrue(all(x["opener"] in agent.OPENERS for x in labels.values()))
        for i in agent.read_json(agent.DATA / "insights.json"):
            self.assertTrue(set(i["examples"]) <= ids)

    def test_insight_counts_match_the_data(self):
        hooks = agent.load_hooks()
        got = agent.find_patterns(hooks, agent.load_labels(hooks))
        rows = {r["name"]: (r["strong"], r["other"]) for r in got["rows"]}
        self.assertEqual((got["strong_total"], got["other_total"]), (24, 49))
        self.assertEqual(rows["Says free, webinar or masterclass"], (1, 4))
        self.assertEqual(rows["Leaves a question open"], (13, 20))
        self.assertEqual(rows["Is a question"], (14, 23))
        self.assertEqual(rows["Makes a promise"], (12, 15))
        self.assertEqual(rows["Names a pain"], (12, 25))
        self.assertEqual(rows["Uses a number"], (5, 9))


class Checks(unittest.TestCase):
    def warn(self, text, others=()):
        return " ".join(agent.warnings_for(text, OFFER, agent.load_hooks(), others))

    def test_flags(self):
        self.assertIn("not in the offer", self.warn("He got the job in 9 days"))
        self.assertIn("not in the offer", self.warn("He got the job in nine days"))
        self.assertIn("guarantee", self.warn("100% results"))
        self.assertIn("health", self.warn("Overweight and shy?"))
        self.assertIn("real ad", self.warn("Your knowledge is not the problem"))
        self.assertIn("class", self.warn("Join my webinar"))
        self.assertIn("words", self.warn("go " * 26))
        self.assertIn("another hook", self.warn("Silent in calls again?", ["Silent in calls again"]))

    def test_true_facts_pass(self):
        self.assertEqual(self.warn("Failed three interviews. Then she got the job."), "")
        self.assertEqual(self.warn("₹14,999 well spent?"), "")

    def test_demo_hooks_are_clean(self):
        items = agent.read_json(agent.DATA / "demo_hooks.json")
        texts = [i["text"] for i in items]
        self.assertEqual(len(items), agent.HOW_MANY)
        for i in items:
            self.assertEqual(agent.Project.check(i["text"], OFFER, agent.load_hooks(), texts), [], i["text"])


class Writing(Base):
    def test_offer_must_be_real(self):
        for bad in ("", "too short", (agent.DATA / "offer.sample.md").read_text(encoding="utf-8")):
            with self.assertRaises(ValueError):
                self.p.save_offer(bad)

    def test_needs_offer(self):
        with self.assertRaises(agent.AgentError):
            self.write()

    def test_writes_15(self):
        self.ready()
        self.assertEqual(len(self.p.saved()["hooks"]), 15)

    def test_bad_reply_is_retried(self):
        self.p.save_offer(OFFER)
        m = self.write("Sorry!", fake(3), "Here:\n```json\n" + fake(22) + "\n```", fake(15))
        self.assertEqual(m.call_count, 4)
        self.assertIn("could not be used", m.call_args_list[1].args[0])

    def test_gives_up_with_a_clear_message_and_keeps_old_hooks(self):
        self.ready()
        before = self.p.saved()
        with self.assertRaisesRegex(agent.AgentError, "3 tries"):
            self.write("no", "no", "no")
        self.assertEqual(self.p.saved(), before)

    def test_flagged_hook_is_fixed(self):
        self.p.save_offer(OFFER)
        texts = ["He got the job in 9 days"] + IDEAS[1:]
        self.write(fake(22), fake(15, texts), fake(1, ["Same interview, better answer"]))
        row = self.p.saved()["hooks"][0]
        self.assertEqual((row["text"], row["warnings"]), ("Same interview, better answer", []))

    def test_failed_fix_keeps_the_warning(self):
        self.p.save_offer(OFFER)
        self.write(fake(22), fake(15, ["He got the job in 9 days"] + IDEAS[1:]), "x", "x", "x")
        self.assertTrue(self.p.saved()["hooks"][0]["warnings"])

    def test_rewriting_keeps_history(self):
        self.ready()
        self.write(fake(22), fake(15))
        self.assertEqual(len(list((self.p.out / "history").iterdir())), 1)

    def test_replace_rejected(self):
        self.ready()
        self.p.decide({"id": 1, "status": "rejected"})
        self.p.decide({"id": 2, "status": "approved", "text": "My own edit here"})
        m = self.write(fake(6, IDEAS[16:]), fake(1, IDEAS[21:]), more=True)
        state = self.p.saved()
        self.assertEqual(len(state["hooks"]), 15)
        self.assertEqual(len({r["id"] for r in state["hooks"]}), 15)
        self.assertEqual(state["replaced"][0]["id"], 1)
        self.assertIn("My own edit here", m.call_args_list[0].args[0])
        with self.assertRaises(agent.AgentError):
            self.write(more=True)


class OfferSheet(Base):
    def test_shipped_offer_works_and_is_marked_synthetic(self):
        self.p.save_offer((agent.DATA / "offer.md").read_text(encoding="utf-8"))
        self.write(fake(22), fake(15))
        for i in (1, 2, 3):
            self.p.decide({"id": i, "status": "approved"})
        self.assertIn("synthetic", (self.p.out / "report.md").read_text(encoding="utf-8"))


class Approving(Base):
    def setUp(self):
        super().setUp()
        self.ready()

    def test_bad_requests(self):
        for bad in ({}, {"id": 99, "status": "approved"}, {"id": 1, "status": "maybe"},
                    {"id": 1, "status": "approved", "text": "  "}, {"id": 1, "status": "approved", "text": "x" * 501}):
            with self.assertRaises(ValueError):
                self.p.decide(bad)

    def test_edit_is_checked_and_saved(self):
        self.p.decide({"id": 1, "status": "approved", "text": 'Got it in 9 days, "yes"'})
        self.assertTrue(self.p.saved()["hooks"][0]["warnings"])
        self.assertIn('Got it in 9 days, ""yes""', (self.p.out / "approved_hooks.csv").read_text(encoding="utf-8-sig"))

    def test_top3_and_report(self):
        for i in (1, 2, 3, 4):
            self.p.decide({"id": i, "status": "approved"})
        report = self.p.out / "report.md"
        self.assertTrue(report.exists())
        good = [{"id": i, "why": f"Reason {i}"} for i in (4, 2, 1)]
        for bad in (good[:2], [good[0]] * 3, [*good[:2], {"id": 9, "why": "x"}], [*good[:2], {"id": 3, "why": " "}], "x", [1, 2, 3]):
            with self.assertRaises(ValueError):
                self.p.save_top({"top": bad})
        self.p.save_top({"top": good})
        self.assertIn("Reason 4", report.read_text(encoding="utf-8"))
        self.p.decide({"id": 4, "status": "rejected"})
        self.assertNotIn("Reason 4", report.read_text(encoding="utf-8"))
        self.p.decide({"id": 2, "status": "waiting"})
        self.assertFalse(report.exists())

    def test_open_csv_does_not_lose_the_choice(self):
        with mock.patch.object(agent.csv, "writer", side_effect=PermissionError):
            self.p.decide({"id": 1, "status": "approved"})
        self.assertEqual(self.p.saved()["hooks"][0]["status"], "approved")
        self.assertIn("open in another program", self.p.notice)


class Labelling(unittest.TestCase):
    def test_nothing_saved_if_second_step_fails(self):
        labels = json.dumps(agent.read_json(agent.DATA / "labels.json"))
        with mock.patch.object(agent, "ask_claude", side_effect=[labels, "x", "x", "x"]), \
                mock.patch.object(agent, "write_json") as save, self.assertRaises(agent.AgentError):
            agent.label(say=lambda _: None)
        save.assert_not_called()


class ClaudeErrors(unittest.TestCase):
    def run_code(self, **result):
        done = mock.Mock(**{"stdout": "", "stderr": "", "returncode": 0, **result})
        with mock.patch.dict(agent.os.environ, {"ANTHROPIC_API_KEY": ""}), mock.patch.object(agent.shutil, "which", return_value="claude"), \
                mock.patch.object(agent.subprocess, "run", return_value=done):
            return agent.ask_claude("hi")

    def test_messages(self):
        with self.assertRaisesRegex(agent.AgentError, "not logged in"):
            self.run_code(stdout="Authentication error", returncode=1)
        with self.assertRaisesRegex(agent.AgentError, "failed: boom"):
            self.run_code(stderr="boom", returncode=1)
        self.assertEqual(self.run_code(stdout="[1]"), "[1]")
        with mock.patch.dict(agent.os.environ, {"ANTHROPIC_API_KEY": ""}), mock.patch.object(agent.shutil, "which", return_value=None), \
                self.assertRaisesRegex(agent.AgentError, "not found"):
            agent.ask_claude("hi")


class Server(Base):
    def setUp(self):
        super().setUp()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), agent.page_for(self.p))
        Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        super().tearDown()

    def call(self, path, body=None, **headers):
        data = body if body is None or isinstance(body, bytes) else json.dumps(body).encode()
        req = urllib.request.Request(f"http://127.0.0.1:{self.server.server_port}{path}", data, {"Content-Type": "application/json", **headers})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def wait(self):
        for _ in range(200):
            state = self.call("/state")[1]
            if not state["busy"]:
                return state
            time.sleep(0.02)
        self.fail("still busy")

    def test_full_run_and_double_click(self):
        def slow(prompt):
            time.sleep(0.2)
            return fake(22) if prompt.startswith("Write") else fake(15)
        with mock.patch.object(agent, "ask_claude", side_effect=slow):
            self.assertEqual(self.call("/offer", {"text": OFFER})[0], 200)
            self.assertEqual(self.call("/offer", {"text": OFFER})[0], 400)
            state = self.wait()
        self.assertEqual((len(state["hooks"]), state["error"]), (15, ""))

    def test_claude_failure_reaches_the_page(self):
        with mock.patch.object(agent, "ask_claude", side_effect=agent.AgentError("No internet")):
            self.call("/offer", {"text": OFFER})
            self.assertEqual(self.wait()["error"], "No internet")

    def test_bad_input(self):
        self.assertEqual(self.call("/decide", b"xx")[0], 400)
        self.assertEqual(self.call("/decide", [])[0], 400)
        self.assertEqual(self.call("/nope", {})[0], 404)
        self.assertEqual(self.call("/state", Host="evil.example")[0], 403)
        self.assertEqual(self.call("/decide", {"id": 1}, **{"Content-Type": "text/plain"})[0], 403)

    def test_damaged_file_is_explained(self):
        self.p.out.mkdir()
        self.p.new_path.write_text("{oops", encoding="utf-8")
        code, body = self.call("/state")
        self.assertEqual(code, 500)
        self.assertIn("damaged", body["error"])


class PublicSite(Base):
    def test_only_approved_hooks_are_public_and_nothing_is_changed(self):
        self.p.save_offer(OFFER)
        self.write(fake(22), fake(15))
        ids = [r["id"] for r in self.p.saved()["hooks"]]
        for n, i in enumerate(ids):
            self.p.decide({"id": i, "status": "rejected" if n == 0 else "waiting" if n == 1 else "approved"})
        before = {f.name: f.read_bytes() for f in self.p.out.iterdir() if f.is_file()}
        with mock.patch.object(agent, "Project", return_value=self.p) as project:
            project.top3 = self.p.top3
            data = build_site.public_data()
        self.assertEqual([h["id"] for h in data["approved"]], ids[2:])
        self.assertFalse(data["top_picked_by_person"])
        self.assertNotIn("offer", data)
        self.assertEqual(data["review"], {"written": 15, "rejected": 1, "edited": 0})
        for n, row in enumerate(data["patterns"]):  # the drawing and the numbers must agree
            for strong, count in ((True, row["strong"]), (False, row["other"])):
                self.assertEqual(sum(a["shows"][n] for a in data["ads_seen"] if a["strong"] == strong), count)
        self.assertEqual(before, {f.name: f.read_bytes() for f in self.p.out.iterdir() if f.is_file()})

    def test_site_file_matches_the_saved_hooks(self):
        self.assertEqual(agent.read_json(build_site.SITE_DATA), build_site.public_data())


class Profit(unittest.TestCase):
    def test_the_example(self):
        r = profit.work_out(10000, 100, 30, 10, 12999)
        self.assertEqual((r["leads"], r["attend"], r["buyers"], r["sales"], r["profit"]), (100, 30, 3, 38997, 28997))
        self.assertAlmostEqual(r["cost_per_buyer"], 3333.33)

    def test_a_loss_is_shown_as_a_loss(self):
        self.assertEqual(profit.work_out(10000, 100, 30, 10, 1000)["profit"], -7000)

    def test_part_buyers_are_kept_not_rounded_up(self):
        r = profit.work_out(1000, 100, 25, 10, 1000)
        self.assertEqual((r["buyers"], r["sales"], r["profit"]), (0.25, 250, -750))

    def test_no_buyers_has_no_cost_per_buyer(self):
        for attend, buy in ((0, 10), (30, 0)):
            r = profit.work_out(10000, 100, attend, buy, 12999)
            self.assertEqual((r["buyers"], r["profit"], r["cost_per_buyer"]), (0, -10000, None))

    def test_missing_numbers_are_asked_for_never_guessed(self):
        with self.assertRaises(ValueError) as e:
            profit.work_out(10000, None, 30, "", 12999)
        self.assertIn("cost per lead, % of those who buy", str(e.exception))

    def test_wrong_numbers_are_refused(self):
        for bad in ((-1, 100, 30, 10, 1), (1, 0, 30, 10, 1), (1, 100, 101, 10, 1), (1, 100, 30, -5, 1),
                    ("abc", 100, 30, 10, 1), (float("nan"), 100, 30, 10, 1), (float("inf"), 100, 30, 10, 1), (True, 100, 30, 10, 1)):
            with self.assertRaises(ValueError, msg=bad):
                profit.work_out(*bad)


class Skills(unittest.TestCase):
    def read(self, name):
        return (agent.ROOT / "skills" / name).read_text(encoding="utf-8")

    def test_each_skill_has_the_same_five_parts(self):
        for name in ("hook.md", "ad.md", "profit.md"):
            for part in ("What it does", "What it needs from you", "Steps", "Rules", "Example"):
                self.assertIn(f"## {part}", self.read(name), name)

    def test_hook_skill_numbers_match_the_data(self):
        hooks = agent.load_hooks()
        rows = {r["name"]: r for r in agent.find_patterns(hooks, agent.load_labels(hooks))["rows"]}
        for name in ("Makes a promise", "Leaves a question open", "Is a question", "Names a pain", "Says free, webinar or masterclass"):
            self.assertIn(f"{rows[name]['strong']} of 24 strong ads, {rows[name]['other']} of 49 others", self.read("hook.md"))

    def test_ad_example_uses_an_approved_hook_and_offer_numbers(self):
        example = self.read("ad.md").split("## Example")[1]
        self.assertTrue(any(h["text"] in example for h in build_site.public_data()["approved"]))
        self.assertLessEqual(agent.numbers_in(example), agent.numbers_in(agent.Project().offer()))


class Competitors(unittest.TestCase):
    def setUp(self):
        self.saved = agent.read_json(pick_ads.DATA)
        self.site = build_site.public_competitors()

    def test_top_three_and_their_scores(self):
        self.assertEqual([(t["id"], t["score"]) for t in self.site["top"]], [("C01", 100), ("C06", 97), ("C10", 54)])
        self.assertEqual(self.site["top"][1]["why"], {"time": 37, "copies": 40, "fit": 20})
        brands = {a["id"]: a["brand"] for a in self.saved}
        self.assertEqual(len({brands[t["id"]] for t in self.site["top"]}), 3)

    def test_days_are_the_longest_ad_and_copies_are_added_up(self):
        ad = {"id": "X", "brand": "B", "fit": 0, "seen_on": "2026-12-29",
              "ads": [{"started": "2026-12-19", "copies": 2}, {"started": "2026-12-27", "copies": 3}]}
        scored = pick_ads.score(ad)
        self.assertEqual((scored["days"], scored["copies"]), (10, 5))

    def test_every_ad_is_shown_as_saved(self):
        shown = {a["id"]: a for a in self.site["ads"]}
        self.assertEqual(set(shown), {a["id"] for a in self.saved})
        for ad in self.saved:
            self.assertEqual(ad["hook_type"], "first line of ad text")  # the page says this about all of them
            for k in ("brand", "hook", "body_summary", "cta_text", "cta_button", "language"):
                self.assertEqual(shown[ad["id"]][k], ad[k])
            self.assertEqual({x["link"] for x in shown[ad["id"]]["links"]}, {x["link"] for x in ad["ads"]})
        self.assertIn("not seen", {a["cta_button"] for a in self.site["ads"]})

    def test_strange_links_are_refused(self):
        self.saved[0]["ads"][0]["link"] = "javascript:alert(1)"
        with mock.patch.object(agent, "read_json", return_value=self.saved), self.assertRaises(agent.AgentError):
            build_site.public_competitors()

    def test_competitors_and_coach_ads_never_mix(self):
        coach = build_site.public_data()
        self.assertEqual((coach["source"]["ads"], len(coach["ads_seen"])), (73, 73))
        links = {h["ad_url"] for h in agent.load_hooks()}
        self.assertFalse(links & {x["link"] for a in self.site["ads"] for x in a["links"]})
        for ad in self.site["ads"]:
            self.assertNotIn(ad["hook"], json.dumps(coach, ensure_ascii=False))

    def test_site_file_is_up_to_date(self):
        self.assertEqual(agent.read_json(build_site.COMPETITORS), self.site)


if __name__ == "__main__":
    unittest.main()
