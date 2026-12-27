"""The test page's server, on loopback only. The page asks what to do next; the answer comes back with the next question."""
import json, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import checks as c
PAGE, MEDIA = Path("/suite/page/index.html"), Path("/fixtures")


class Page:
    def __init__(self):
        self.lock, self.command, self.answers, self.count, self.env, self.events = threading.Condition(), None, {}, 0, None, []
        self.agents, page = set(), self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *_):
                pass

            def send(self, data, kind, code=200, extra=()):
                self.send_response(code)
                for k, v in (("Content-Type", kind), ("Content-Length", str(len(data))), ("Cache-Control", "no-store"), *extra):
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                name = self.path.split("?")[0].lstrip("/")
                page.agents.add(self.headers.get("User-Agent"))
                if name == "":
                    return self.send(PAGE.read_bytes(), "text/html; charset=utf-8")
                if name not in ("film.mp4", "film.webm"):
                    return self.send(b"", "text/plain", 404)
                data, kind = (MEDIA / name).read_bytes(), "video/mp4" if name.endswith("mp4") else "video/webm"
                want = self.headers.get("Range")
                if want and want.startswith("bytes="):
                    a, _, b = want[6:].partition("-")
                    a, b = int(a or 0), min(int(b), len(data) - 1) if b else len(data) - 1
                    return self.send(data[a:b + 1], kind, 206, (("Accept-Ranges", "bytes"), ("Content-Range", f"bytes {a}-{b}/{len(data)}")))
                self.send(data, kind, 200, (("Accept-Ranges", "bytes"),))

            def do_POST(self):
                got = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                with page.lock:
                    page.env, page.seen = got["env"], time.monotonic()
                    page.events += got["events"]
                    if got["last"] and got["answer"] is not None:
                        page.answers[got["last"]] = got["answer"]
                        page.lock.notify_all()
                    page.lock.wait_for(lambda: page.command and page.command["id"] > got["last"], 5)
                    q = page.command if page.command and page.command["id"] > got["last"] else {}
                try:
                    self.send(json.dumps(q).encode(), "application/json")
                except OSError:
                    pass
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}/"

    def ask(self, op, seconds=20, **more):
        with self.lock:
            self.count += 1
            self.command = {"id": self.count, "op": op, **more}
            mine = self.count
            self.lock.notify_all()
            if not self.lock.wait_for(lambda: mine in self.answers, seconds):
                raise c.Invalid(f"the page didn't answer '{op}' in {seconds} s")
            answer = self.answers.pop(mine)
        if isinstance(answer, dict) and set(answer) == {"error"}:
            raise c.Invalid(f"the page failed at '{op}': {answer['error']}")
        return answer
