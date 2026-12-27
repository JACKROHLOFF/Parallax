"""drive.py PROGRAM FILE OUTPUT [COMMAND...]: runs the interpreter over all sessions of a file and goes on after each that ends the program.
drive.py PROGRAM FOLDER OUTPUT [COMMAND...]: the same for every NAME.questions in a folder, all in one pool; the answers go to OUTPUT/NAME.answers as soon as each is through.

LAST_WORDS=1: a getter that ends the program is noted ("ends": what was asked, and where in the code it ended) and left out from then on, so that a session still gets all its other answers.
COMMAND goes before the program (on Linux: darling shell). PARTS=n: n side by side. GUEST_FILE: how the program sees FILE or FOLDER. An output gets one line of JSON for each session, {"id", "said": [answers], "end": how it ended the
program}; OUTPUT.said what the program wrote to its error output before that."""
import json, os, signal, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

program, path, output, *before = sys.argv[1:]
SEEN = os.environ.get("GUEST_FILE", path)
KINDS = set()  # "PRIVATE PUBLIC": which classes stood for a public one (probe.m, with KINDS=1)


def watch(job, beat, killed):
    """The program ends a session that takes too long by itself, unless what it called took that away from it"""
    while job.poll() is None:
        time.sleep(1)
        if time.monotonic() - beat[0] > 90 and job.poll() is None: killed.append(1); job.kill(); return


def piece(seen, words, at, end, skips):
    found, errors, silent, ends = {}, tempfile.TemporaryFile(), 0, {}
    while at < end:
        errors.seek(0); errors.truncate()
        env = {**os.environ, "SKIPS": "\n".join(sorted(skips))} if skips else None
        job = subprocess.Popen([*before, program, seen, str(at), str(end)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=errors, cwd="/", env=env)
        last = None
        now, over, beat, killed = None, False, [time.monotonic()], []
        threading.Thread(target=watch, args=(job, beat, killed), daemon=True).start()
        try:
            for raw in job.stdout:
                beat[0] = time.monotonic()
                line = raw.decode("utf-8", "replace").rstrip("\n")
                if line[:1] == "@" and line[1:].isdigit(): now = int(line[1:]); found[now] = {"id": now, "said": []}
                elif line[:1] == "=" and "\t" in line and now is not None:
                    n, said = line[1:].split("\t", 1)
                    if n == str(now): now = None
                    elif n.startswith(f"{now}."):
                        try: found[now]["said"].append(json.loads(said))
                        except ValueError: found[now]["said"].append({"broken": said[:200]})
                elif line[:1] == "#": KINDS.add(line[1:])
                elif line[:1] == "!": last = line[1:].split("\t")
                elif line == "END": over = True
        finally:
            code = job.wait()
        if over: break
        if now is None:  # it ended between two sessions, or never began
            done = [n for n in found if at <= n < end]
            silent += 1
            if not done and silent > 3: break
            if done: at = max(done) + 1; silent = 0
            continue
        sign = -code if code < 0 else code - 128 if code > 128 else None
        found[now]["end"] = "no end" if sign == signal.SIGALRM or killed else signal.Signals(sign).name if sign and sign in set(signal.Signals) else f"code {code}"
        errors.seek(0, os.SEEK_END); errors.seek(max(0, errors.tell() - 600)); said = errors.read().decode("utf-8", "replace").strip()
        if said: words[now] = " | ".join(said.splitlines()[-3:])
        silent = 0
        if last:
            asked, code = [x for x in last[1:] if x[:1] != "|"], [x[1:] for x in last[1:] if x[:1] == "|"]
            ends.setdefault(now, []).append({"how": found[now]["end"], "asked": asked, "code": code})
            found[now]["ends"] = ends[now]
            getter = asked[-1][1:] if asked and asked[-1][:1] == "." else None
            # (a session that hangs costs its whole time limit every time: it gets fewer chances)
            if getter and getter not in skips and len(ends[now]) < 60 and sum(e["how"] == "no end" for e in ends[now]) < 4: skips.add(getter); at = now; continue  # once more, without it
        at = now + 1
    return found


class Questions:
    """One file of sessions, cut into pieces; whoever brings the last piece writes the answers down"""
    def __init__(self, path, seen, output, parts):
        self.output, self.seen, self.words, self.all, self.begin, self.lock = output, seen, {}, {}, None, threading.Lock()
        ids = [int(l[6:l.index(",")]) for l in open(path, encoding="utf-8") if l.startswith('{"id":')]
        size = max(20, min(60, (len(ids) + parts * 6 - 1) // (parts * 6)))  # small: the last piece holds up all
        self.many, self.spans = len(ids), [(ids[k], ids[min(k + size, len(ids)) - 1] + 1) for k in range(0, len(ids), size)]
        self.left, self.skips = len(self.spans), set()

    def run(self, span):
        self.begin = self.begin or time.monotonic()
        some = piece(self.seen, self.words, *span, self.skips)
        with self.lock:
            self.all |= some; self.left -= 1
            if not self.left: self.write()

    def write(self):
        for name, lines in ((self.output, (json.dumps(self.all[n], separators=(",", ":"), ensure_ascii=False) for n in sorted(self.all))), (self.output + ".said", (f"{n}\t{self.words[n]}" for n in sorted(self.words)))):
            with open(name + ".new", "w", encoding="utf-8") as f:
                for line in lines: f.write(line + "\n")
            os.replace(name + ".new", name)
        print(f"{Path(self.output).stem}: {len(self.all)} of {self.many} sessions, {sum('end' in x for x in self.all.values())} ended the program, {time.monotonic() - (self.begin or time.monotonic()):.0f} s", flush=True)


parts = int(os.environ.get("PARTS") or 1)
if os.path.isdir(path): files = [Questions(str(q), f"{SEEN}/{q.name}", f"{output}/{q.stem}.answers", parts) for q in sorted(Path(path).glob("*.questions"))]
else: files = [Questions(path, SEEN, output, parts)]
for f in files:
    if not f.spans: f.write()
with ThreadPoolExecutor(parts) as pool:
    for _ in pool.map(lambda x: x[0].run(x[1]), [(f, s) for f in files for s in f.spans]): pass
if KINDS and os.path.isdir(output): Path(output, "kinds.txt").write_text("\n".join(sorted(KINDS)) + "\n")
