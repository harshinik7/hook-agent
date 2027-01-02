"""A made-up Claude API for the tests of cloudflare/live.js. Nothing here reaches the real one, so the tests cost nothing.

Words in the offer or the pasted text choose what goes wrong: FAKE-BUSY, FAKE-CREDIT, FAKE-REFUSE, FAKE-SCHEMA, FAKE-JUNK, FAKE-INVENT, FAKE-LONG, FAKE-SLOW, FAKE-GUESS, FAKE-SAME.
"""
import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KEY = "fake-key-for-tests-only-1234567890"
MOVES = ["Name one exact moment", "Ask a small question", "Say what is not needed"]


def inside(ask, tag):
    found = re.search(rf"<{tag}>\n?(.*?)\n?</{tag}>", ask, re.S)
    return found[1] if found else ""


STYLES = ["question", "statement", "story", "surprise", "callout", "contrast"]
LOCAL = {2: "Hinjewadi", 4: "Kothrud", 6: "misal pav", 8: "Baner", 10: "Swargate"}   # for Pune, the city of the made-up offer


def ads(count, pattern, start=0, long=False, local=False):
    words = "mango lemon rose mint honey aloe neem basil papaya almond lotus melon guava cherry tulsi red blue green gold pink white black brown silver grey violet amber coral navy plum".split()
    return [{"pattern": pattern(n), "hook": f"{words[start + n].title()} and the work waits again" + ("?" if n % 6 == 0 and start < 15 else ".") + (" And it waits and waits and waits, all day long" if long and n == 1 else ""),
             "body": f"Story {words[start + n]} starts here. You know this feeling" + (f" after {LOCAL[n]}" if local and n in LOCAL else "") + ". This can help.", "cta": f"Buy it for {words[start + n]}.", "style": STYLES[n % 6], "local": LOCAL.get(n, "") if local else ""} for n in range(count)]


def answer(ask):
    if "Fill in a short form" in ask:
        sheet = json.loads(inside(ask, "sheet"))
        price = re.search(r"Rs [\d,]+", sheet)
        return {"name": "Test Shop", "sell": "Handmade soap", "who": "Busy parents", "problem": "Dry skin", "get": "Three soaps", "price": ("Rs 5" if "FAKE-INVENT" in sheet else price[0] if price else ""),
                "first_step": "buy", "first_step_more": "", "city": "Pune" if "FAKE-GUESS" in sheet or "Pune" in sheet else "", "language": "English", "results": "", "rivals": "", "field": "Skincare"}
    if "Name the field" in ask:
        return {"field": "Skincare"}
    if "Which of these saved ads" in ask:
        field = json.loads(inside(ask, "field")).lower()
        rows = [json.loads(r) for r in inside(ask, "saved_ads").splitlines()]
        return {"ids": [r[0] for r in rows if r[1] == field] + (["X999"] if "FAKE-INVENT" in ask else [])}
    if "Split this pasted text" in ask:
        lines = [x for x in json.loads(inside(ask, "pasted")).splitlines() if x.strip()]
        if "FAKE-INVENT" in ask:
            lines = ["Words that nobody pasted"]
        return {"ads": [{"hook": lines[0], "body": " ".join(lines[1:2]), "cta": "", "started": "2026-11-01", "copies": 7, "library_id": "123456789012"}]}
    if "Study how these ads start" in ask:
        rows, todo = json.loads(inside(ask, "ads")), json.loads(inside(ask, "to_label"))
        ids = [r["id"] for r in rows]
        return {"labels": [{"id": i, "pain": "dry skin", "promise": "", "number": "", "curiosity": "", "who": "parents"} for i in todo],
                "patterns": [{"title": t, "text": "They start with this.", "why": "It feels real.", "skip": "You have no such moment.", "ids": ids[n::2] or ids[:1], "example": (ids[n::2] or ids[:1])[0]} for n, t in enumerate(MOVES[:3 if len(ids) >= 3 else 1])]}
    titles = [p["title"] for p in json.loads(inside(ask, "patterns"))]
    if "Fix these ads" in ask:
        return {"ads": ads(len(json.loads(inside(ask, "ads_to_fix"))), lambda n: titles[0], 15)}
    made = ads(15, lambda n: titles[n % len(titles)], long="FAKE-LONG" in ask, local=json.loads(inside(ask, "offer"))["city"] == "Pune")
    if "FAKE-SAME" in ask:
        for ad in made[11:]:
            ad["hook"] = "Soap for " + ad["hook"][0].lower() + ad["hook"][1:]
    if "FAKE-INVENT" in ask:
        made[0]["body"] = "Only Rs 77 today."
    if "FAKE-CODE" in ask:
        made[2]["hook"] = "<img src=x onerror=alert(1)> Soap for you"
    return {"ads": made}


class Server(ThreadingHTTPServer):
    request_queue_size = 64   # many visitors at once


class Fake:
    def __init__(self):
        self.log, self.slow = [], 3
        me = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                ask = body["messages"][0]["content"]
                me.log.append({"key": self.headers.get("x-api-key"), "version": self.headers.get("anthropic-version"), "body": body, "ask": ask})
                stop, code, words = "end_turn", 200, ""
                if "FAKE-SLOW" in ask:
                    time.sleep(me.slow)
                if "FAKE-BUSY" in ask:
                    code = 529
                elif "FAKE-CREDIT" in ask:
                    code = 400
                elif "FAKE-REFUSE" in ask:
                    stop = "refusal"
                elif "FAKE-SCHEMA" in ask:
                    stop, words = "schema_enforcement_failed", '{"cut'
                elif "FAKE-JUNK" in ask:
                    words = "sorry, no"
                else:
                    words = json.dumps(answer(ask), ensure_ascii=False)
                got = {"type": "error", "error": {"type": "x", "message": "secret detail"}} if code != 200 else {"type": "message", "stop_reason": stop, "content": [{"type": "thinking", "thinking": "", "signature": "x"}, {"type": "text", "text": words}]}
                raw = json.dumps(got, ensure_ascii=False).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, *args):
                pass
        self.server = Server(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
