"""cdp.py: ask a page of an app built on Chrome (started with --remote-debugging-port=9222) for the value of some JavaScript. Used by drive.py, step "js EXPRESSION"."""
import base64, json, os, socket, struct, urllib.request
def targets(port=9222): return json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=5))
def ask(expression, port=9222, page=0):
    pages = [t for t in targets(port) if t["type"] == "page"]; url = pages[page]["webSocketDebuggerUrl"]; path = "/" + url.split("/", 3)[3]
    s = socket.create_connection(("127.0.0.1", port), 5); s.settimeout(10)
    s.sendall(f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
    f = s.makefile("rb")
    while f.readline().strip(): pass
    d = json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": expression, "returnByValue": True, "awaitPromise": True}}).encode(); mask = os.urandom(4)
    s.sendall(b"\x81" + (bytes([128 | len(d)]) if len(d) < 126 else b"\xfe" + struct.pack(">H", len(d))) + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(d)))
    while True:
        a, n = f.read(2); n &= 127; n = struct.unpack(">H", f.read(2))[0] if n == 126 else struct.unpack(">Q", f.read(8))[0] if n == 127 else n; m = json.loads(f.read(n))
        if m.get("id") == 1: r = m.get("result", m); return r.get("result", {}).get("value", r.get("exceptionDetails", r))
