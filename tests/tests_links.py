"""Tests for client links and the API, with Cloudflare's own tools and a database on this Mac only. Nothing goes online.

  python3 agent.py test
"""
import http.client
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # agent.py is one folder up
sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent
import apify
import build_site
import facts
import fake_apify
import links
import search
import studio


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def setUpModule():
    global FOLDER, SERVER, PORT, ENV, FAKE
    FAKE = fake_apify.Fake()
    FOLDER, PORT = tempfile.mkdtemp(), free_port()
    ENV = mock.patch.dict(os.environ, {"HOOK_LINKS_LOCAL": FOLDER, "HOOK_LINKS_SITE": f"http://127.0.0.1:{PORT}"})
    ENV.start()
    links.tables()
    SERVER = subprocess.Popen([shutil.which("npx"), "--yes", links.WRANGLER, "dev", "--ip", "127.0.0.1", "--port", str(PORT), "--inspector-port", str(free_port()),
                               "--persist-to", FOLDER, "--test-scheduled", "--var", "APIFY_TOKEN:" + fake_apify.TOKEN, "--var", "APIFY_TEST:" + FAKE.url, "--show-interactive-dev-session=false"], cwd=agent.ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(100):
        try:
            if call("GET", "/api/hooks")[0] == 200:
                return
        except OSError:
            time.sleep(0.2)
    tearDownModule()
    raise RuntimeError("Wrangler did not start")


def tearDownModule():
    os.killpg(SERVER.pid, signal.SIGTERM)
    SERVER.wait(10)
    FAKE.close()
    ENV.stop()
    shutil.rmtree(FOLDER, ignore_errors=True)


def call(method, path, body=None, **headers):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=15)
    raw = body if body is None or isinstance(body, bytes) else json.dumps(body).encode()
    c.request(method, path, raw, {**({"Content-Type": "application/json"} if raw is not None else {}), **{k.replace("_", "-"): v for k, v in headers.items()}})
    r = c.getresponse()
    text = r.read().decode("utf-8")
    c.close()
    return r.status, json.loads(text) if "json" in (r.getheader("Content-Type") or "") else text, r


KNOWN = facts.facts_of({"name": "Asha", "price": "Rs 4,999", "get": "SECRETWORD 4 weeks", "first_step_more": "Sunday 11 AM"}, [str(n) for n in range(100)])


def some_ads(word, count=15):
    return [{"id": n, "hook": f"{word} hook {n}", "body": f"{word} body {n}; it's \"fine\" -- ok", "cta": f"{word} cta {n}"} for n in range(1, count + 1)]


def new_link(word="Asha", days=30):
    code = links.new_code()
    links.make(code, some_ads(word), int((time.time() + days * 86400) * 1000), KNOWN)
    return code


def change(n=1, rev="rev00001", bases=("start",), **more):
    return {"id": n, "status": "yes", "hook": "My hook", "body": "My body", "cta": "My cta", "draft": None, "rev": rev, "bases": list(bases), **more}


class ClientLinks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a, cls.b = new_link("Asha"), new_link("Bina")

    def test_the_code_is_too_long_to_guess(self):
        codes = {links.new_code() for _ in range(500)}
        self.assertEqual((len(codes), {len(c) for c in codes}), (500, {32}))
        self.assertTrue(all(__import__("re").fullmatch(r"[A-Za-z0-9_-]{32}", c) for c in codes))

    def test_a_link_shows_only_its_own_ads(self):
        code, got, reply = call("GET", f"/c/{self.a}/data")
        self.assertEqual((code, len(got["written"]), set(got)), (200, 15, {"written", "top", "topRev"}))
        self.assertEqual(set(got["written"][0]), {"id", "hook", "body", "cta", "status", "draft", "rev", "check"})
        self.assertIn("it's \"fine\" -- ok", got["written"][0]["body"])
        self.assertNotIn("Bina", json.dumps(got))
        self.assertEqual((reply.getheader("Cache-Control"), "noindex" in reply.getheader("X-Robots-Tag")), ("no-store", True))

    def test_a_wrong_fact_cannot_get_a_yes(self):
        code, got, _ = call("POST", f"/c/{self.a}/ad", change(9, "fact0001", body="Only Rs 999 on Monday"))
        self.assertEqual((code, [w["say"] for w in got["check"]["wrong"]]), (422, ["“Rs 999” is not in your offer.", "“Monday” is not in your offer."]))
        self.assertEqual(call("GET", f"/c/{self.a}/data")[1]["written"][8]["status"], "waiting")
        self.assertEqual(call("POST", f"/c/{self.a}/ad", change(9, "fact0002", body="Only Rs 999", status="no"))[1], {"saved": "fact0002"})
        self.assertEqual(call("POST", f"/c/{self.a}/ad", change(9, "fact0003", ("start", "fact0002"), body="Only Rs 4,999 on Sunday"))[1], {"saved": "fact0003"})

    def test_the_check_shows_only_your_own_words(self):
        code = new_link("Dev")
        status, got, _ = call("POST", f"/c/{code}/check", {"hook": "Every Tuesday, again", "body": "", "cta": "Join in 9 days"})
        self.assertEqual((status, got), (200, {"check": {"wrong": [{"say": "“9 days” is not in your offer.", "fact": ""}], "maybe": [{"say": "“Tuesday” is not in your offer."}], "names": []}}))
        self.assertNotRegex(json.dumps(call("GET", f"/c/{code}/data")[1]).lower(), "4,?999|secretword|sunday")
        for body in ({"hook": "x"}, {"hook": 1, "body": "", "cta": ""}, {"hook": "x", "body": "", "cta": "", "more": 1}):
            self.assertEqual(call("POST", f"/c/{code}/check", body)[0], 400)
        self.assertEqual(call("GET", f"/c/{code}/check")[0], 405)

    def test_a_link_from_before_the_fact_check_still_works(self):
        code = new_link("Old")
        links.sql(f"DELETE FROM facts WHERE link = {links.text(links.fingerprint(code))}")
        self.assertIsNone(call("GET", f"/c/{code}/data")[1]["written"][0]["check"])
        self.assertEqual(call("POST", f"/c/{code}/ad", change(1, "old00001", body="Only Rs 999"))[0], 200)

    def test_two_clients_cannot_change_each_other(self):
        self.assertEqual(call("POST", f"/c/{self.a}/ad", change(3, "asha0001", hook="Only Asha"))[1], {"saved": "asha0001"})
        self.assertEqual(call("GET", f"/c/{self.a}/data")[1]["written"][2]["hook"], "Only Asha")
        self.assertEqual(call("GET", f"/c/{self.b}/data")[1]["written"][2]["hook"], "Bina hook 3")
        self.assertEqual(call("POST", f"/c/{self.b}/ad", change(16))[0], 404)
        self.assertEqual(call("POST", f"/c/{self.b}/top", {"top": [{"id": 99, "why": ""}], "rev": "top00001", "bases": ["start"]})[0], 404)

    def test_the_page(self):
        code, page, reply = call("GET", f"/c/{self.a}")
        self.assertEqual(code, 200)
        self.assertIn('data-mode="client"', page)
        self.assertIn('name="robots" content="noindex', page)
        self.assertIn("noindex", reply.getheader("X-Robots-Tag"))
        rules = reply.getheader("Content-Security-Policy")
        self.assertIn("script-src 'nonce-", rules)
        self.assertNotIn("script-src 'unsafe-inline'", rules)
        self.assertNotIn("Asha", page)
        self.assertEqual(call("POST", f"/c/{self.a}", {})[0], 405)

    def test_wrong_links(self):
        for path in ("/c/", "/c/short", f"/c/{'x' * 32}", f"/c/{self.a}x", f"/c/{self.a}/other", f"/c/{self.a}/data/1", f"/c/{self.a[:-1]}%27", f"/c/{'x' * 32}/data"):
            self.assertEqual(call("GET", path)[0], 404, path)
        self.assertEqual(call("POST", f"/c/{'x' * 32}/ad", change())[0], 404)
        self.assertIn("ask for a new one", call("GET", f"/c/{'x' * 32}")[1])

    def test_an_expired_link(self):
        code = new_link(days=-1)
        for method, path, body in (("GET", "", None), ("GET", "/data", None), ("POST", "/ad", change())):
            self.assertEqual(call(method, f"/c/{code}{path}", body)[0], 410)
        self.assertEqual(links.look(code)["ads"]["1"]["status"], "waiting")

    def test_off_on_and_deleted(self):
        code = new_link()
        links.turn(code, True)
        self.assertEqual([call("GET", f"/c/{code}")[0], call("POST", f"/c/{code}/ad", change())[0]], [410, 410])
        links.turn(code, False)
        self.assertEqual(call("POST", f"/c/{code}/ad", change())[0], 200)
        links.delete(code)
        self.assertEqual(call("GET", f"/c/{code}/data")[0], 404)
        self.assertEqual(links.sql(f"SELECT count(*) AS n FROM ads WHERE link = {links.text(links.fingerprint(code))}")[0][0]["n"], 0)

    def test_bad_input_is_refused(self):
        good = change(5)
        bad = [{**good, "status": "maybe"}, {**good, "id": "5"}, {**good, "id": 5.5}, {**good, "hook": 7}, {**good, "hook": "  "}, {**good, "hook": None}, {**good, "rev": "a"},
               {**good, "rev": "' OR 1=1"}, {**good, "bases": []}, {**good, "bases": "start"}, {**good, "bases": ["start"] * 61}, {**good, "extra": 1}, {**good, "draft": "x"},
               {**good, "draft": {"hook": "x"}}, {**good, "draft": {"hook": "x", "body": "x", "cta": 1}}, {k: v for k, v in good.items() if k != "cta"}, [], None, "x", 5]
        for body in bad:
            self.assertEqual(call("POST", f"/c/{self.b}/ad", body if body is not None else b"null")[0], 400, body)
        for raw in (b"", b"{", b"\xff\xfe", b'{"hook":"\\ud800"}'):
            self.assertEqual(call("POST", f"/c/{self.b}/ad", raw)[0], 400, raw)
        for top in ("x", [1], [{"id": 1}], [{"id": 1, "why": 2}], [{"id": 1, "why": ""}] * 2, [{"id": n, "why": ""} for n in (1, 2, 3, 4)], [{"id": "1", "why": ""}]):
            self.assertEqual(call("POST", f"/c/{self.b}/top", {"top": top, "rev": "top00001", "bases": ["start"]})[0], 400, top)
        self.assertEqual(call("POST", f"/c/{self.b}/ad", good, Origin="https://evil.example")[0], 403)
        self.assertEqual(call("POST", f"/c/{self.b}/ad", good, Content_Type="text/plain")[0], 403)
        self.assertEqual([call(m, f"/c/{self.b}/ad", b"{}")[0] for m in ("PUT", "DELETE")], [405, 405])
        self.assertEqual(call("GET", f"/c/{self.b}/data")[1]["written"][4]["hook"], "Bina hook 5")

    def test_very_long_text(self):
        for key, limit in (("hook", 300), ("body", 1200), ("cta", 200)):
            self.assertEqual(call("POST", f"/c/{self.b}/ad", change(6, **{key: "x" * (limit + 1)}))[0], 413, key)
        self.assertEqual(call("POST", f"/c/{self.b}/ad", change(6, body="x" * 50_000))[0], 413)
        self.assertEqual(call("POST", f"/c/{self.b}/top", {"top": [{"id": 1, "why": "x" * 201}], "rev": "top00001", "bases": ["start"]})[0], 413)
        self.assertEqual(call("POST", f"/c/{self.b}/ad", change(6, hook="న" * 300, body="x" * 1200, cta="😀" * 200))[0], 200)

    def test_code_in_an_ad_stays_text(self):
        evil = "'); DROP TABLE ads; -- <script>alert(1)</script> \"${x}\""
        self.assertEqual(call("POST", f"/c/{self.b}/ad", change(7, hook=evil))[0], 200)
        self.assertEqual(call("GET", f"/c/{self.b}/data")[1]["written"][6]["hook"], evil)
        self.assertEqual(links.look(self.b)["ads"]["7"]["hook"], evil)
        code = links.new_code()
        links.make(code, [{**some_ads("x", 1)[0], "hook": evil}], int((time.time() + 99) * 1000), KNOWN)
        self.assertEqual(call("GET", f"/c/{code}/data")[1]["written"][0]["hook"], evil)

    def test_no_edit_is_lost(self):
        send = lambda **k: call("POST", f"/c/{self.b}/ad", change(8, **k))[1]
        self.assertEqual(send(rev="phone001", hook="Phone 1"), {"saved": "phone001"})
        self.assertEqual(send(rev="phone001", hook="Phone 1"), {"saved": "phone001"})                              # the answer got lost, sent again
        self.assertEqual(send(rev="phone002", bases=("start", "phone001"), hook="Phone 2"), {"saved": "phone002"})  # changed again before the answer came
        other = send(rev="laptop01", hook="Laptop")["other"]                                                        # another device with an old version
        self.assertEqual((other["hook"], other["rev"]), ("Phone 2", "phone002"))
        self.assertEqual(send(rev="laptop02", bases=(other["rev"],), hook="Laptop"), {"saved": "laptop02"})
        draft = {"hook": "Half a li", "body": "", "cta": "My cta"}
        self.assertEqual(send(rev="laptop03", bases=("laptop02",), hook="Laptop", draft=draft), {"saved": "laptop03"})
        self.assertEqual(call("GET", f"/c/{self.b}/data")[1]["written"][7]["draft"], draft)
        top = lambda rev, base, why: call("POST", f"/c/{self.b}/top", {"top": [{"id": 8, "why": why}], "rev": rev, "bases": [base]})[1]
        self.assertEqual(top("top00001", "start", "Mine"), {"saved": "top00001"})
        self.assertEqual(top("top00002", "start", "Theirs")["other"], {"top": [{"id": 8, "why": "Mine"}], "rev": "top00001"})

    def test_too_fast(self):
        code = new_link()
        while time.time() % 60 > 45:  # do not run over a minute change
            time.sleep(1)
        seen = [call("GET", f"/c/{code}/data")[0] for _ in range(125)]
        self.assertEqual((seen[:120], seen[120:]), ([200] * 120, [429] * 5))
        self.assertEqual(call("GET", f"/c/{self.a}/data")[0], 200)  # others are not slowed down

    def test_the_database_holds_nothing_personal(self):
        tables = {r["name"]: r["sql"] for r in links.sql("SELECT name, sql FROM sqlite_master WHERE type = 'table'")[0] if r["name"] in ("links", "ads")}
        self.assertEqual(set(tables), {"links", "ads"})
        self.assertNotRegex(json.dumps(tables).lower(), r"name text|email|phone|address|\bip\b")
        self.assertNotIn(self.a, json.dumps(links.sql("SELECT * FROM links")))


class ThePublicSite(unittest.TestCase):
    def test_the_example_is_the_same_files(self):
        for path, name in (("/", "index.html"), ("/data.json", "data.json"), ("/speak-up.json", "speak-up.json"), ("/fonts/OFL.txt", "fonts/OFL.txt")):
            self.assertEqual(call("GET", path)[:2], (200, json.loads((studio.SITE / name).read_text()) if name.endswith("json") else (studio.SITE / name).read_text()))

    def test_private_files_are_not_served(self):
        for path in ("/worker.js", "/cloudflare/worker.js", "/cloudflare/schema.sql", "/app/links.py", "/agent.py", "/wrangler.jsonc", "/projects/site.json", "/projects/ai-at-work-example/project.json", "/.git/config", "/../studio.py", "/nothing"):
            self.assertEqual(call("GET", path)[0], 404, path)


def mcp(method, params=None, version="2025-06-18", **headers):
    body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
    return call("POST", "/mcp", body, Accept="application/json, text/event-stream", MCP_Protocol_Version=version, **headers)


class Mcp(unittest.TestCase):
    def tool(self, tool, /, **given):
        code, got, _ = mcp("tools/call", {"name": tool, "arguments": given})
        self.assertEqual(code, 200)
        return got["result"].get("isError", False), got["result"]["content"][0]["text"]

    def test_only_5_tools_that_read(self):
        tools = mcp("tools/list")[1]["result"]["tools"]
        self.assertEqual([t["name"] for t in tools], ["list_hooks", "get_hook", "get_top3", "get_skill", "search_competitors"])
        self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in tools))

    def test_the_tools(self):
        saved = agent.read_json(build_site.SITE_DATA)
        self.assertEqual(json.loads(self.tool("list_hooks", word="CHAI")[1])["count"], 1)
        self.assertEqual(json.loads(self.tool("get_hook", id=3)[1])["hook"], saved["written"][2]["hook"])
        self.assertEqual([t["why"] for t in json.loads(self.tool("get_top3")[1])["top3"]], [t["why"] for t in saved["top"]])
        for name in ("hook", "ad", "profit"):
            self.assertEqual(self.tool("get_skill", name=name)[1].strip(), (agent.ROOT / "skills" / f"{name}.md").read_text(encoding="utf-8").strip())

    def test_both_examples(self):
        coach = agent.read_json(build_site.COACH_SITE)
        for name in ("list_hooks", "get_top3"):
            self.assertEqual(self.tool(name), self.tool(name, example="ai-at-work"))       # without a name nothing changed
            self.assertNotIn("Ananya", self.tool(name)[1])
        self.assertEqual(self.tool("get_hook", id=1), self.tool("get_hook", id=1, example="ai-at-work"))
        hooks, one, top = (json.loads(self.tool(n, example="speak-up", **more)[1]) for n, more in (("list_hooks", {}), ("get_hook", {"id": 18}), ("get_top3", {})))
        self.assertEqual([h["hook"] for h in hooks["hooks"]], [a["hook"] for a in coach["written"]])
        self.assertEqual([[t["id"], t["why"]] for t in top["top3"]], [[t["id"], t["why"]] for t in coach["top"]])
        for got in (hooks, one, top):
            self.assertIn(coach["note"], got["note"])
        self.assertTrue(self.tool("list_hooks", example="nope")[0])
        self.assertTrue(self.tool("get_hook", id=4, example="speak-up")[0])

    def test_search_competitors(self):
        for query, given in (("", {}), ("?page=2&field=coach", {"page": 2, "field": "coach"}), ("?word=FREE&language=english", {"word": "FREE", "language": "english"}), ("?brand=dot%20%26%20key", {"brand": "dot & key"})):
            self.assertEqual(json.loads(self.tool("search_competitors", **given)[1]), call("GET", "/api/competitors" + query)[1])
        for given in ({"page": 0}, {"page": "2"}, {"word": "x" * 81}, {"client": "x"}):
            self.assertTrue(self.tool("search_competitors", **given)[0], given)

    def test_wrong_inputs(self):
        for name, given in (("get_hook", {"id": 99}), ("get_hook", {"id": "3"}), ("get_hook", {}), ("get_skill", {"name": "../facts"}), ("list_hooks", {"word": "x" * 200}), ("list_hooks", {"word": 5}), ("list_hooks", {"code": "x"}), ("get_top3", {"client": "x"})):
            self.assertTrue(self.tool(name, **given)[0], (name, given))
        self.assertEqual([call(m, "/mcp")[0] for m in ("GET", "DELETE", "PUT")], [405] * 3)
        self.assertEqual(call("POST", "/mcp", b"{bad")[0], 400)
        self.assertEqual(call("POST", "/mcp", b"[" + b" " * 20000 + b"]")[0], 413)
        self.assertEqual(mcp("tools/list", Origin="https://evil.example")[0], 403)
        self.assertEqual(mcp("tools/list", Origin="null")[0], 403)
        self.assertIn("error", mcp("nothing/here")[1])

    def test_nothing_private(self):
        new_link("PRIVATEWORD")
        text = json.dumps([mcp(m)[1] for m in ("server/discover", "initialize", "tools/list", "resources/list", "prompts/list")]) + "".join(self.tool(n)[1] for n in ("list_hooks", "get_top3"))
        for word in ("PRIVATEWORD", "SECRETWORD", "/c/", "known", "facts_of", "projects/", "Be10x", "Outskill"):
            self.assertNotIn(word, text)


class Api(unittest.TestCase):
    def test_hooks(self):
        ads = [a for a in agent.read_json(build_site.SITE_DATA)["written"] if a["body"]]
        code, got, reply = call("GET", "/api/hooks")
        self.assertEqual((code, got["count"], [h["id"] for h in got["hooks"]]), (200, len(ads), [a["id"] for a in ads]))
        self.assertEqual({tuple(h) for h in got["hooks"]}, {("id", "hook", "body", "cta", "move")})
        self.assertEqual(reply.getheader("Access-Control-Allow-Origin"), "*")
        self.assertEqual(call("GET", "/api/hooks/1")[1]["hook"], ads[0]["hook"])
        self.assertEqual([call("GET", f"/api/hooks/{x}")[0] for x in ("99", "x", "1/2", "-1", "1e0")], [404] * 5)

    def test_both_examples(self):
        coach = agent.read_json(build_site.COACH_SITE)
        self.assertEqual([(x["example"], x["count"]) for x in call("GET", "/api/examples")[1]["examples"]], [("ai-at-work", 15), ("speak-up", 15)])
        for path in ("/api/hooks", "/api/hooks/1", "/api/top3"):
            self.assertEqual(call("GET", path)[1], call("GET", path + "?example=ai-at-work")[1])
            self.assertIn(coach["note"], call("GET", path + "?example=speak-up")[1]["note"])
        got = call("GET", "/api/hooks?example=speak-up")[1]
        self.assertEqual([[h[k] for k in ("id", "hook", "body", "cta")] for h in got["hooks"]], [[a[k] for k in ("id", "hook", "body", "cta")] for a in coach["written"]])
        self.assertEqual({h["id"]: h["seconds"] for h in got["hooks"]}[1], 7.2)
        self.assertEqual([[t["id"], t["why"]] for t in call("GET", "/api/top3?example=speak-up")[1]["top3"]], [[t["id"], t["why"]] for t in coach["top"]])
        self.assertEqual([call("GET", p)[0] for p in ("/api/hooks?example=no", "/api/hooks?example=constructor", "/api/top3/1", "/api/examples/x", "/api/hooks/4?example=speak-up")], [400, 400, 404, 404, 404])

    def test_filters(self):
        word = call("GET", "/api/hooks?word=CHAI")[1]
        self.assertTrue(word["count"] and all("chai" in json.dumps(h).lower() for h in word["hooks"]))
        move = call("GET", "/api/hooks?move=remove%20the%20fear")[1]
        self.assertEqual({h["move"] for h in move["hooks"]}, {"Remove the fear first"})
        self.assertEqual(call("GET", "/api/hooks?word=zzzz")[1], {"count": 0, "hooks": []})
        self.assertEqual(call("GET", f"/api/hooks?word={'x' * 51}")[0], 400)

    def test_competitors(self):
        saved = agent.read_json(build_site.SAVED_LIST)["ads"]
        got = [call("GET", f"/api/competitors?page={n}")[1] for n in range(1, 17)]
        self.assertEqual((got[0]["count"], got[0]["pages"]), (len(saved), 15))
        self.assertEqual([a for g in got for a in g["ads"]], saved)            # every ad once. Page 16 is empty
        self.assertIn("a clue, not proof", got[0]["note"])
        self.assertIn("not a live search", got[0]["note"])
        for query, count in (("field=education", 53), ("field=Coach", 73), ("field=d2c", 16), ("field=career", 7), ("language=tamil", 3), ("brand=plum", 1), ("word=zzzz", 0), ("field=d2c&language=hindi", 0)):
            self.assertEqual(call("GET", "/api/competitors?" + query)[1]["count"], count, query)
        self.assertEqual([call("GET", "/api/competitors" + q)[0] for q in ("?page=0", "?page=x", "?page=-1", "?word=" + "x" * 81, "/C01")], [400, 400, 400, 400, 404])
        self.assertEqual([call(m, "/api/competitors", b"{}")[0] for m in ("POST", "PUT", "DELETE")], [405] * 3)

    def test_read_only(self):
        self.assertEqual([call(m, "/api/hooks", b"{}")[0] for m in ("POST", "PUT", "PATCH", "DELETE")], [405] * 4)
        code, page, _ = call("GET", "/api")
        self.assertEqual(code, 200)
        self.assertIn("/api/hooks?word=email", page)
        self.assertNotIn("<script", page)

    def test_client_ads_are_never_in_the_api(self):
        code = new_link("Secretclient")
        for path in ("/api", "/api/hooks", "/api/hooks?word=secretclient", "/api/links", f"/api/{code}", "/api/c", f"/api/hooks/{code}"):
            text = json.dumps(call("GET", path)[1]).replace(code, "") if path.endswith(code) else json.dumps(call("GET", path)[1])
            self.assertNotIn("Secretclient", text)
            self.assertNotIn("/c/", text)


def press(word, **headers):
    return call("POST", "/search", {"word": word}, **{"Origin": f"http://127.0.0.1:{PORT}", **headers})


def look(word):
    return call("GET", "/search?" + urllib.parse.urlencode({"word": word}))[1]


def finish(word, seconds=15):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        got = look(word)
        if got["state"] != "running":
            return got
        time.sleep(0.2)
    raise AssertionError("still running")


class LiveSearch(unittest.TestCase):
    """The website's live search, with a made-up Apify."""
    def setUp(self):
        links.sql("DELETE FROM searches", "DELETE FROM search_days", "INSERT INTO settings (name, value) VALUES ('live-search', 'on') ON CONFLICT(name) DO UPDATE SET value = 'on'")
        FAKE.log.clear()

    def test_a_search(self):
        self.assertEqual(call("GET", "/search")[1], {"state": "ready", "left": 10})
        self.assertEqual(look("yoga coach"), {"state": "none"})
        code, got, reply = press("  Yoga   coach ")
        self.assertEqual((code, got), (200, {"state": "running", "left": 9}))
        self.assertEqual(reply.getheader("Cache-Control"), "no-store")
        got = finish("yoga coach")
        self.assertEqual((got["state"], got["count"], len(got["ads"])), ("done", 20, 20))
        sent = FAKE.log[0]
        self.assertEqual(sent["token"], "Bearer " + fake_apify.TOKEN)
        self.assertIn("maxTotalChargeUsd=0.02", sent["path"])
        self.assertEqual((sent["body"]["count"], sent["body"]["limitPerSource"], sent["body"]["scrapeAdDetails"]), (20, 20, False))
        self.assertEqual(sent["body"]["urls"], [{"url": search.meta_search("Yoga coach")}])          # India, active ads, normal words
        self.assertEqual(sent["body"], {**sent["body"], "scrapePageAds.activeStatus": "active", "scrapePageAds.countryCode": "IN"})
        self.assertEqual(press("YOGA COACH")[1]["count"], 20)                                       # saved: no new run, nothing counted
        self.assertEqual((FAKE.started("Yoga coach"), len(FAKE.log), call("GET", "/search")[1]["left"]), (1, 1, 9))
        self.assertNotIn(fake_apify.TOKEN, json.dumps(got))

    def test_the_website_and_the_app_read_ads_the_same_way(self):
        press("yoga")
        got = finish("yoga")["ads"]
        self.assertEqual(got, [search.show(a) for a in search.read_ads(fake_apify.items("yoga"), search.today())])
        by = {a["id"]: a for a in got}
        self.assertNotIn("900000000002", by)
        self.assertNotIn("900000000005", by)
        self.assertEqual({k: by["900000000003"][k] for k in ("hook", "body", "started", "days", "copies")}, {"hook": "Glow kit", "body": None, "started": None, "days": None, "copies": None})
        self.assertEqual((by["900000000004"]["hook"], by["900000000004"]["body"], by["900000000004"]["cta"]), ("From a card", "More of it", "See details"))
        self.assertTrue(1400 < len(by["900000000006"]["body"]) <= 1501 and by["900000000006"]["body"].endswith("\u2026"))
        self.assertEqual((by["900000000008"]["started"], by["900000000009"]["days"]), ("2026-11-05", None))
        self.assertIn("<script>", by["900000000001"]["hook"] + by["900000000001"]["body"])                 # kept as text. The page shows it as text

    def test_words_in_other_scripts_and_strange_signs(self):
        for word in ("योग कोच", "क्\u200dष शिक्षा", "తెలుగు క్లాస్", "50% off & \"free\" #1?", "'; DROP TABLE ads;--", "<script>x</script>", "🧘 yoga"):
            self.assertEqual(press(word)[1]["state"], "running", word)
            self.assertEqual(FAKE.log[-1]["word"], word)
            self.assertEqual(finish(word)["state"], "done", word)
        self.assertEqual(links.sql("SELECT count(*) AS n FROM searches")[0][0]["n"], 7)

    def test_words_we_refuse(self):
        for word in ("", "a", " a ", "!!", "🧘🧘", "x" * 81, "https://evil.example/x", "www.facebook.com", "facebook.com/ads", "a.co", "\u200b\u200b\u200b", 5, None, ["yoga"], {"url": "x"}):
            self.assertEqual(press(word)[0], 400, word)
            self.assertEqual(search.clean_word(word), "", word)
        self.assertEqual(call("POST", "/search", {"word": "yoga", "url": "https://evil.example"}, Origin=f"http://127.0.0.1:{PORT}")[0], 400)
        self.assertEqual(press("yoga", Origin="https://evil.example")[0], 403)
        self.assertEqual(call("POST", "/search", {"word": "yoga"})[0], 403)
        self.assertEqual([call(m, "/search?word=yoga")[0] for m in ("PUT", "DELETE")], [405, 405])
        self.assertEqual(look("yoga"), {"state": "none"})                  # looking never starts a run
        self.assertEqual((FAKE.log, call("GET", "/search")[1]["left"]), ([], 10))

    def test_no_ads_a_slow_answer_and_errors(self):
        press("nothing"), press("slow"), press("broken")
        self.assertEqual({k: v for k, v in finish("nothing").items() if k != "made"}, {"state": "done", "count": 0, "ads": []})
        self.assertEqual(look("slow"), {"state": "running"})
        self.assertEqual(finish("slow")["state"], "done")
        self.assertEqual(finish("broken"), {"state": "failed"})
        self.assertEqual(press("no credit")[1], {"state": "failed"})       # a clear no: not counted, and no detail for the visitor
        self.assertEqual(call("GET", "/search")[1]["left"], 7)
        self.assertEqual(press("lost")[1], {"state": "failed"})            # we cannot tell, so it counts
        self.assertEqual(call("GET", "/search")[1]["left"], 6)
        self.assertEqual(FAKE.started("lost"), 1)

    def test_many_presses_start_one_run(self):
        got = []
        people = [threading.Thread(target=lambda: got.append(press("yoga")[1]["state"])) for _ in range(8)]
        [p.start() for p in people], [p.join() for p in people]
        self.assertEqual((set(got), FAKE.started("yoga"), call("GET", "/search")[1]["left"]), ({"running"}, 1, 9))

    def test_never_more_than_10_a_day(self):
        got = []
        people = [threading.Thread(target=lambda n=n: got.append(press(f"word {n}")[1]["state"])) for n in range(14)]
        [p.start() for p in people], [p.join() for p in people]
        self.assertEqual((got.count("running"), got.count("limit"), len(FAKE.log)), (10, 4, 10))
        self.assertEqual(press("one more")[1], {"state": "limit", "left": 0})
        again = FAKE.log[0]["word"]
        self.assertEqual(finish(again)["state"], "done")                   # words from today still work
        self.assertEqual(press(again)[1]["state"], "done")
        self.assertEqual(len(FAKE.log), 10)

    def test_the_switch(self):
        with mock.patch("sys.stdout"):
            links.live_search("off")
        self.assertEqual((press("yoga")[1]["state"], call("GET", "/search")[1]["state"], FAKE.log), ("off", "off", []))
        with mock.patch("sys.stdout"):
            links.live_search("on")
        self.assertEqual(press("yoga")[1]["state"], "running")
        with self.assertRaises(agent.AgentError):
            links.live_search("maybe")

    def test_old_results_go_away(self):
        press("yoga")
        finish("yoga")
        links.sql(f"UPDATE searches SET made = {int(time.time() * 1000) - 86400_000 - 1000}", "INSERT INTO search_days (day, used) VALUES ('2020-01-01', 10)")
        self.assertEqual(look("yoga"), {"state": "none"})
        self.assertEqual(call("GET", "/__scheduled?cron=0+*+*+*+*")[0], 200)
        rows, days = links.sql("SELECT * FROM searches", "SELECT day FROM search_days")
        self.assertEqual((rows, [d["day"] for d in days]), ([], [search.today()]))

    def test_nothing_about_the_visitor_is_saved(self):
        press("yoga", User_Agent="PRIVATEBROWSER", CF_Connecting_IP="203.0.113.9", Cookie="PRIVATECOOKIE")
        text = json.dumps(links.sql("SELECT * FROM searches", "SELECT * FROM search_days", "SELECT * FROM settings"))
        for word in ("PRIVATE", "203.0.113", fake_apify.TOKEN):
            self.assertNotIn(word, text)
        self.assertEqual(set(links.sql("SELECT * FROM searches")[0][0]), {"word", "claim", "made", "state", "run", "count", "ads"})

    def test_the_api_and_mcp_never_start_a_search(self):
        for path in ("/api/competitors?word=yoga", "/api/search?word=yoga", "/api/hooks?word=yoga"):
            call("GET", path)
        mcp("tools/call", {"name": "search_competitors", "arguments": {"word": "yoga"}})
        self.assertIn("not a live search", json.dumps(mcp("tools/list")[1]))
        self.assertEqual(FAKE.log, [])


class FromTheApp(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patch = mock.patch.object(studio, "PROJECTS", Path(folder.name) / "projects")
        patch.start()
        self.addCleanup(patch.stop)
        with mock.patch.object(studio, "saved_example", studio.example_state):  # this test makes the choices itself
            self.c = studio.Studio().client(studio.EXAMPLE)
        self.c.change(lambda s: s.update(allowed=["10 years", "6 PM", "Monday"]))

    def done(self):
        for _ in range(600):
            if not self.c.busy:
                return self.c.error and self.c.error["say"]
            time.sleep(0.05)
        self.fail("still busy")

    def test_make_choose_and_bring_back(self):
        self.c.choose({"id": 1, "status": "yes"})
        self.c.make_link(self.c.view()["link"]["share"])
        self.assertIsNone(self.done())
        url = self.c.view()["link"]["url"]
        path = url[url.index("/c/"):]
        data = call("GET", path + "/data")[1]
        self.assertEqual({a["status"] for a in data["written"]}, {"waiting"})  # my own choices are not shared
        one = lambda n, rev, **k: call("POST", path + "/ad", {**{k: data["written"][n - 1][k] for k in ("id", "hook", "body", "cta")}, "draft": None, "bases": ["start"], "rev": rev, **k})
        one(1, "client01", status="no")
        one(2, "client02", status="yes", hook="My client wrote this")
        one(3, "client03", status="yes")
        self.c.choose({"id": 3, "status": "no"})
        self.c.see_choices()
        self.assertIsNone(self.done())
        ads, view = {a["id"]: a for a in self.c.state()["written"]}, self.c.view()["link"]
        self.assertEqual((ads[1]["status"], ads[2]["hook"], ads[2]["status"], ads[3]["status"], ads[4]["status"]), ("no", "My client wrote this", "yes", "no", "waiting"))
        self.assertEqual(([b["id"] for b in view["both"]], view["chosen"]), ([3], 3))
        self.c.keep(3, "theirs")
        self.assertEqual((self.c.state()["written"][2]["status"], self.c.view()["link"]["both"]), ("yes", []))
        for work, code in ((lambda: self.c.turn_link(True), 410), (lambda: self.c.turn_link(False), 200), (self.c.delete_link, 404)):
            work()
            self.assertIsNone(self.done())
            self.assertEqual(call("GET", path)[0], code)
        self.assertIsNone(self.c.state()["link"])


if __name__ == "__main__":
    unittest.main()
