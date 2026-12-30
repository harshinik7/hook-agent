"""A made-up Apify on this computer, for tests. It never uses the internet and never costs money.

What it answers depends on the search word: "nothing" finds no ads, "slow" takes a while, "broken" fails, "no credit" is refused, "lost" breaks at the start.
"""
import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

TOKEN = "test_token_that_is_not_real_123"


def item(number, page="Calm Yoga", text="Stiff back?\nJoin our <b>yoga</b> class.\nFirst day free.", **extra):
    return {"ad_archive_id": str(number), "page_name": page, "page_id": "91", "is_active": True, "start_date": 1790000000 + number % 50 * 86400, "collation_count": 2,
            "snapshot": {"body": {"text": text}, "cta_text": "Book now", "page_profile_uri": "https://www.facebook.com/calmyoga/", "images": [], "cards": []}, **extra}


def items(word):
    if word == "nothing":
        return []
    odd = [item(900000000001, "Mean Page", "<img src=x onerror=\"window.HACKED=1\"><script>window.HACKED=1</script>\n</script><b>bold</b>"),
           item(900000000002, "", "", start_date=None, collation_count=None, snapshot={}),                          # nothing at all: not shown
           item(900000000003, "Shop", "{{product.name}}", start_date=None, collation_count=None, snapshot={"title": "Glow kit", "body": {"text": "{{product.name}}"}}),
           item(900000000004, "Cards", "", snapshot={"cards": [{"body": "From a card\nMore of it", "cta_text": "See details"}]}),
           item(900000000005, "Old Page", "Stopped ad", is_active=False), {"error": "something"}, None, "text",
           item(900000000006, "Long", "Long one.\n" + "योग और शांति 🧘 " * 200), item(900000000006, "Long", "Same number again"),
           item(900000000007, "Para", "This is one very long paragraph that has no line break at all and just goes on. " * 4),
           item(900000000008, "Text date", "Hello\u2028there", start_date=None, start_date_formatted="2026-11-05 08:00:00"), item(900000000009, "Tomorrow", "Not started", start_date=4000000000)]
    return odd + [item(910000000000 + n, f"{word} {n}", f"Hook {n} for {word}\nBody number {n}.") for n in range(24)] + [item(920000000000, f"{word} 1", f"Hook 1 for {word}\nBody number 1.")]


class Fake:
    def __init__(self):
        self.runs, self.log, self.slow, fake = {}, [], 3, self

        class Page(BaseHTTPRequestHandler):
            def send(self, code, body):
                raw = json.dumps(body).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                word = parse_qs(urlsplit(body["urls"][0]["url"]).query)["q"][0]
                fake.log.append({"word": word, "path": self.path, "body": body, "token": self.headers.get("Authorization")})
                time.sleep(0.15)      # so two presses really meet
                if word == "no credit":
                    return self.send(402, {"error": {"message": "secret detail " + TOKEN}})
                if word == "lost":
                    return self.send(502, {})
                run = f"run{len(fake.log)}"
                fake.runs[run] = (word, time.monotonic())
                self.send(201, {"data": {"id": run, "status": "READY"}})

            def do_GET(self):
                run = re.search(r"run\d+", self.path)
                word, since = fake.runs.get(run and run[0], ("", 0))
                if self.path.startswith("/actor-runs/"):
                    state = "RUNNING" if word == "slow" and time.monotonic() - since < fake.slow else "FAILED" if word == "broken" else "SUCCEEDED"
                    return self.send(200, {"data": {"status": state, "defaultDatasetId": run[0]}})
                fields = parse_qs(urlsplit(self.path).query)["fields"][0].split(",")
                self.send(200, [{k: v for k, v in i.items() if k in fields} if isinstance(i, dict) else i for i in (items(word) if word != "broken" else [])])

            def log_message(self, *args):
                pass
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Page)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def started(self, word):
        return sum(r["word"] == word for r in self.log)

    def close(self):
        self.server.shutdown()
        self.server.server_close()


if __name__ == "__main__":     # for looking at the page by hand
    f = Fake()
    print(f.url, flush=True)
    threading.Event().wait()
