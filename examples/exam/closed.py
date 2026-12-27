#!/usr/bin/env python3
"""closed.py: an agent for `parallax fast repair` that can't look up the answer.

  parallax fast repair TEST --agent "python3 closed.py COMMAND..."
  closed.py --shell COMMAND...      only starts COMMAND in the box, for a sign-in or a look around

COMMAND runs in a container with a copy of Darling's source: no git history, no other folder of this computer, and no network
but the hosts in HOSTS. In the box, `check` compiles what lies there and runs the case's test in the fast lab outside; it says
how the test ended, no more. What the agent changed is copied back at the end, and `fast repair` judges it.

Needs podman (with sudo) and rsync. EXAM: the folder for the copy and for the agent's home (default /srv/exam). IMAGE: the
container's image, with python3. AGENT_BIN: a program to lay into the box as /usr/local/bin/NAME.
"""
import os, re, select, shlex, socket, subprocess, sys, threading, time
from pathlib import Path

HOSTS = ("api.anthropic.com", "platform.claude.com", "console.anthropic.com", "claude.ai", "claude.com")
EXAM, IMAGE = Path(os.environ.get("EXAM", "/srv/exam")), os.environ.get("IMAGE", "localhost/fresh-test")
BOX, HOME, DOOR = EXAM / "darling", EXAM / "home", EXAM / ("door-shell" if sys.argv[1:2] == ["--shell"] else "door")
log = lambda *words: print(time.strftime("%H:%M:%S"), *words, file=open(EXAM / "closed.log", "a"), flush=True)

# In the box: a door for the network and one for `check`, both sockets in a folder, since the box has no network of its own.
TOLD = """
# What you have here

The source has no git history, and the network reaches nothing that could help. The command `check` compiles what you have changed and runs this test, in about 20 seconds, and says how the test ended. The lab itself isn't in this container. Leave no other files in the source: no notes, copies or programs of your own (use /tmp). End with a few sentences: the cause, what you changed, and how you know what macOS does.
"""

INSIDE = r'''
import os, select, socket, subprocess, sys, threading
def pipe(a, b):
    while True:
        for one in select.select([a, b], [], [])[0]:
            data = one.recv(65536)
            if not data: return
            (b if one is a else a).sendall(data)
def serve(server):
    while True:
        here, _ = server.accept(); there = socket.socket(socket.AF_UNIX); there.connect("/door/net")
        def both(here=here, there=there):
            try: pipe(here, there)
            except OSError: pass
            finally: here.close(); there.close()
        threading.Thread(target=both, daemon=True).start()
server = socket.create_server(("127.0.0.1", 3128)); threading.Thread(target=serve, args=(server,), daemon=True).start()
sys.exit(subprocess.run(sys.argv[1:]).returncode)
'''
CHECK = r'''#!/usr/bin/python3
import socket
door = socket.socket(socket.AF_UNIX); door.connect("/door/check"); door.sendall(b"check\n")
while data := door.recv(65536): print(data.decode(errors="replace"), end="", flush=True)
'''


def pipe(a, b):
    while True:
        for one in select.select([a, b], [], [])[0]:
            data = one.recv(65536)
            if not data:
                return
            (b if one is a else a).sendall(data)


def net(here):
    """One connection. Only CONNECT, only to port 443 of the hosts above."""
    there = None
    try:
        head = b""
        while b"\r\n\r\n" not in head and len(head) < 65536 and (more := here.recv(4096)):
            head += more
        wanted = re.match(rb"CONNECT ([\w.-]+):443 HTTP/1\.[01]\r\n", head)
        name = wanted[1].decode().lower() if wanted else ""
        if name not in HOSTS:
            log("refused", head.split(b"\r\n")[0][:200])
            here.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
            return
        there = socket.create_connection((name, 443), 20)
        here.sendall(b"HTTP/1.1 200 OK\r\n\r\n")
        pipe(here, there)
    except OSError:
        pass
    finally:
        here.close()
        if there:
            there.close()


def door(name, answer):
    path = DOOR / name
    path.unlink(missing_ok=True)
    server = socket.socket(socket.AF_UNIX)
    server.bind(str(path))
    server.listen(64)

    def loop():
        while True:
            threading.Thread(target=answer, args=(server.accept()[0],), daemon=True).start()

    threading.Thread(target=loop, daemon=True).start()


def copy(a, b):
    """Only what differs in size or date: 400,000 files are compared in seconds. What is written anew always has a new date."""
    subprocess.run(["rsync", "-rlpt", "--delete", "--exclude=.git", f"{a}/", f"{b}/"], check=True)


def main():
    words = sys.argv[1:]
    alone = words[:1] == ["--shell"]
    words = words[alone:]
    if not words:
        sys.exit(__doc__)
    for folder in (BOX, HOME, DOOR):
        folder.mkdir(parents=True, exist_ok=True)
    task, source, lock = "" if alone else sys.stdin.read(), Path.cwd(), threading.Lock()
    door("net", net)
    if not alone:
        test = re.search(r"^Test: src/(\S+)$", task, re.M)[1]
        copy(source / "src", BOX / "src")
        for page in source.glob("*.md"):
            (BOX / page.name).write_bytes(page.read_bytes())
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from parallax import fast, mend

        lab = fast.Lab()

        def check(here):
            with lock, here:
                here.recv(100)
                copy(BOX / "src", source / "src")
                broken = lab.compile(quiet=True)
                how, said = ("doesn't compile", "\n".join(broken[:5])) if broken else mend.Measure(lab).some([test])[test]
                log("check", how)
                here.sendall(f"{how}\n{said}\n".encode())

        door("check", check)
    (EXAM / "inside.py").write_text(INSIDE)
    (EXAM / "check").write_text(CHECK)
    (EXAM / "check").chmod(0o755)
    proxy = "http://127.0.0.1:3128"
    lay = [f"{BOX}:/darling", f"{HOME}:/home/agent", f"{DOOR}:/door", f"{EXAM}/inside.py:/inside.py:ro", f"{EXAM}/check:/usr/local/bin/check:ro"]
    if program := os.environ.get("AGENT_BIN"):
        lay.append(f"{Path(program).resolve()}:/usr/local/bin/{Path(program).name}:ro")
    box = ["sudo", "podman", "run", "--rm", "-i", *(["-t"] if alone and sys.stdin.isatty() else []), "--name", "exam-shell" if alone else "exam", "--replace", "--network", "none", "--user", f"{os.getuid()}:{os.getgid()}", "--cap-drop", "all", "--security-opt", "no-new-privileges", "--workdir", "/darling", "--memory", "12g", "--pids-limit", "2000", "--timeout", "7200" if alone else "1860"]  # the loop stops waiting after 30 minutes, and so nothing goes on after it
    for one in lay:
        box += ["-v", one]
    for one in ("HOME=/home/agent", f"HTTPS_PROXY={proxy}", f"HTTP_PROXY={proxy}", "NO_PROXY=127.0.0.1,localhost", "DISABLE_AUTOUPDATER=1", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1", f"TERM={os.environ.get('TERM', 'dumb')}"):
        box += ["-e", one]
    log("start", shlex.join(words)[:300])
    done = subprocess.run([*box, IMAGE, "python3", "/inside.py", *words], **({} if alone else {"input": task + TOLD, "text": True}))
    if not alone:
        with lock:
            copy(BOX / "src", source / "src")
    log("end", done.returncode)
    sys.exit(done.returncode)


main()
