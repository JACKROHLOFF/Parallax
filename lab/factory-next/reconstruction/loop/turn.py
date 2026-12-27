#!/usr/bin/env python3
"""turn.py NAME CASE.json [BASE]: from an app that fails to a verdict, without a hand in it. BASE: the version to build upon (LAB/loop/newest)

CASE.json comes from cases.py (an app that doesn't open, or a function that people lose) or questions.py (a program of ours that macOS has answered). One turn is a chain of up to CHAIN=3 attempts at one app:

  still so  the app runs three times on BASE. If it doesn't fail there every time, nothing is written and no attempt is used up
  examine   an app that doesn't open goes through experiments first (intelligence's onward.py): what was changed in the running app, and what that did, is part of the evidence. No attempt is used up by it
  write     a program asks WRITER for the repair. It works in a copy of BASE's source, is told what was found and not which app it was, and never sees the judge, the other apps or the recordings
            Can't it be read from the source, it may ask for a look: the app runs again and the calls of the methods it names are written down with their values (LOOKS=2; swap.m, log)
  screen    screen.py reads the change: what names an app, swallows an error or is empty goes no further
  read      somebody else reads it, among planted changes (reader.py): "unsound" goes no further, and without "sound" nothing is kept
  build     trial.make: everything that hangs on the change, laid over BASE, no name lost, frozen as a version. What the compiler says goes back to the writer, once
  first     the app that failed, on both versions side by side, until it is settled (evidence.py). Useless: the turn is over, after minutes
  next      its cause is gone and the app still fails: what stops it now is the next case, and the next attempt stands on this version. Before, such progress was thrown away
  measure   the last version of the chain against BASE: our own programs, every app that the change can reach, some that it can't (trial.py)
  keep      harmless, read as sound, and won something or took a step: repairs/NAME.patch, and it is the newest version. Everything stays in LAB/loop/NAME, reason and times included

WRITER     claude (a language model, spends the plan's allowance) | turn:NAME (the change that was written and read in that turn) | patch:FILE (a change that is there already: planted ones, and those of a person, who is then named in the notes)
STOP=screen|build|first: no further than that.   MOST=20: attempts with a language model in this lab; the next one is refused (LAB/loop/asked). Every link of a chain is an attempt.
LAB/loop/PAID stops all attempts with a language model: written at the first sign of extra paid usage, or when the allowance is used up.   turn.py selftest: that brake, and whole turns with stand-ins for the writer, the build and the apps"""
import contextlib, json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parents[2]; sys.path[:0] = [str(HERE), str(DEV / "farm")]; sys.dont_write_bytecode = True
LAB = Path(os.environ.setdefault("LAB", "/srv/lab")); TREE = LAB / "src/darling-work"; REPAIRS = HERE.parent / "repairs"; LESSONS = HERE.parent / "learned/lessons.md"; CHAIN = int(os.environ.get("CHAIN", "3"))
WRITER, STOP, MOST = os.environ.get("WRITER", "claude"), os.environ.get("STOP", ""), min(20, int(os.environ.get("MOST", "20")))  # 20 is what the owner was told: no setting goes above it
COPY = Path(os.environ.get("COPY") or LAB / "loop/copy")  # the writer's own source; two writers at once need two
GIT = {**os.environ, "GIT_DIR": str(LAB / "src/darling-work.git"), "GIT_WORK_TREE": str(TREE)}

ASK = """You repair Darling, a free reimplementation of macOS's system libraries for Linux. The source is in the current folder. Below is a small program that asks the system things, what genuine macOS answered, and what Darling answered.
Make Darling behave as macOS does, for every program that relies on this.

{evidence}

Rules
- macOS's answers above are true. Find the rule behind them and write that rule, in the place where it belongs. A part of macOS's answers is kept from you, and the repair is judged by those and by real apps: a table of the answers that you see, or conditions made for these questions, will fail.
- If the answers don't tell the rule, repair the part that they do tell, or change nothing and say so. Never return an invented value, swallow an error or silence a crash.
- Other code relies on what is there: look at who calls what you change.
- Never read, disassemble or quote Apple's own code. Public documentation, the answers above and this source only.
- As small as the rule allows, in the style of the file. Change files only with your editing tool. You can't build or run here. Don't change tests.

At the end say in a few lines: the rule, what you changed, and one thing that nobody asked here and that should now be right as well."""

TASK = """You repair Darling, a free reimplementation of macOS's system libraries for Linux. The source is in the current folder. A Mac program that nobody here wrote fails on it and works on macOS.
Find the cause in this source and repair it for every program.

What was found, by a machine, which may be wrong or may name only the place where it hurts:

{evidence}

{lessons}

Rules
- Repair the cause. Look at who calls the place and at what the code around it expects, also one layer below the symptom.
- Never return an invented success or an invented value, swallow an error or silence a crash. If macOS's behaviour isn't known from public documentation, from headers, from what widely used open-source code relies on, or from this source, then change nothing and say so: "no repair" is a good answer. What you know only from how open-source programs use it, name with the program or library.
- Nothing for a single program: no names of programs, no checks who is running.
- Never read, disassemble or quote Apple's own code.
- What the evidence calls a suspect or an experiment is a hint, no order. A method that did nothing in an experiment lets a program live; the repair has to do what the method is for.
- As small as the cause allows, in the style of the file. Change files only with your editing tool. You can't build or run here.

You can look into the running program, up to {looks} times, before you decide. If the cause can't be read from the source, or you would have to guess at a value, a path or whether something is called at all, then change nothing yet and end your answer with a line that says LOOK and under it up to 32 methods, a line each, as -[Class selector:] or +[Class selector:]; the system's own classes and those of the program both work, private ones too (the class that has the method, not its public parent, where they differ). The program is run again, does the same, and you are told each of their calls: receiver, arguments, caller, what came back.

At the end say in a few lines: the cause, what you changed, how macOS is known to behave there, and one thing outside this failure that should now work as well."""


def sh(*a, **k): return subprocess.run([str(x) for x in a], capture_output=True, text=True, **k)
def git(*a, check=True):
    r = sh("git", *a, env=GIT, cwd=TREE)
    if check and r.returncode: raise RuntimeError(f"git {a[0]}: {r.stderr[-300:]}")
    return r.stdout


def anonymous(text, app, names):
    """The evidence without who it was"""
    for n in sorted({n for n in names if n and len(n) > 2}, key=len, reverse=True): text = re.sub(rf"(?<![A-Za-z]){re.escape(n)}(?-i:(?![a-z]))", "TheApp", text, flags=re.I)
    return text


def spoken(text):
    """Swift's names as people write them, each with the name of the linker behind it the first time"""
    names = list(dict.fromkeys(re.findall(r"(?<![\w$])_?\$[sS][A-Za-z0-9_]{6,}", text))); tool = LAB / "swift-compiler/usr/bin/swift-demangle"
    if not names or not tool.exists(): return text
    said = subprocess.run([str(tool), "-simplified", "-compact", *names], capture_output=True, text=True).stdout.split("\n")
    lacks = [n for n in names if re.search(rf"doesn't have this function yet: {re.escape(n)}", text)]; full = dict(zip(lacks, subprocess.run([str(tool), "-compact", *lacks], capture_output=True, text=True).stdout.split("\n"))) if lacks else {}
    said = [full.get(n) or d for n, d in zip(names, said)]
    for n, d in sorted(zip(names, said), key=lambda x: -len(x[0])):
        if d and d != n: text = re.sub(rf"(?<![\w$]){re.escape(n)}(?![\w$])", lambda m, seen=[]: seen.append(1) or (f"{d[:400]} [{n}]" if len(seen) == 1 else d[:400]), text)
    return text


def evidence(case):
    if "program" in case: return case["more"]  # one of our own programs with macOS's answers (questions.py)
    t = case["ticket"]; out = [f"How it ends: {t.get('kind', '?')}: {t.get('who', '')} {t.get('sentence', '')}"]
    if v := t.get("verdict"): out.append(f"The question to the system whose answer ended it: {v.get('question')} ({v.get('ends the app when it')})")
    if t.get("words"): out.append("Last words:\n" + "\n".join("  " + w for w in t["words"][:8]))
    if t.get("stack"): out.append("Stack, the innermost first:\n" + "\n".join("  " + f for f in (t["between"] if len(t.get("between") or []) > len(t["stack"]) else t["stack"])[:40]))
    if t.get("the app's own places"): out.append("What the program was asking on the way there:\n" + "\n".join("  " + str(p.get("was asking") or (p.get("why") or {}).get("question") or "?") for p in t["the app's own places"]))
    if case.get("more"): out.append(case["more"])
    return anonymous(spoken("\n\n".join(out)), case["app"], [case["app"], t.get("app"), *case.get("names", [])])


PAID = LAB / "loop/PAID"  # there: extra paid usage was seen, or a limit was reached. Only a person takes it away


def costs(line):
    """Why the writer has to stop at once, from one line of what claude says, or None. Unknown isn't free: an event about limits that isn't understood stops it too"""
    try: e = json.loads(line)
    except ValueError: return None
    if not isinstance(e, dict) or e.get("type") != "rate_limit_event": return None
    i = e.get("rate_limit_info")
    if not isinstance(i, dict) or "status" not in i: return "an event about limits that isn't understood: " + line[:300]
    if i.get("isUsingOverage"): return "extra paid usage has begun"
    if i["status"] not in ("allowed", "allowed_warning"): return f"the plan's allowance is used up: {i['status']}"


# What a language model may see: its own folder and nothing else. The repairs that people made, the recordings, the notes and the other apps lie on the same machine, and a test whose answers can be read tests nothing
CLOSED = """set -e
mkdir -p /writer /root/.claude/projects; mount --bind "$1" /writer; shift
for d in /srv/work /tmp /root/.claude/projects /root/.claude/file-history /root/.claude/tasks /root/.claude/plans; do [[ ! -d $d ]] || mount -t tmpfs none "$d"; done
cd /writer; [[ ! -e /srv/work/parallax && ! -e /srv/lab ]]; exec "$@" """


def ask(task, folder, env, to, command=("claude",), tools="Read,Grep,Glob,Edit,Write"):
    """The language model's last words. It is stopped at the first sign of extra paid usage, and after WRITE_SECONDS"""
    import signal, threading
    if PAID.exists(): sys.exit(f"no more turns with a language model: {PAID.read_text().strip()}")
    if env.get("ANTHROPIC_API_KEY"): sys.exit("ANTHROPIC_API_KEY is set: that is billed apart from the plan. Not begun")
    words = [*command, "-p", "--verbose", "--output-format", "stream-json", "--tools", tools, "--permission-mode", "acceptEdits" if "Edit" in tools else "default", "--setting-sources", "", "--strict-mcp-config", "--no-session-persistence"]
    if command == ("claude",): words = ["unshare", "-m", "--propagation", "private", "bash", "-c", CLOSED, "writer", str(Path(folder).resolve()), *words]
    (to / "task.txt").write_text(task)
    with (to / "task.txt").open() as given, (to / "writer.err").open("w") as err, (to / "writer.jsonl").open("a") as kept:
        p = subprocess.Popen(words, stdin=given, stdout=subprocess.PIPE, stderr=err, text=True, cwd=folder, env=env, start_new_session=True)
        kill = lambda: os.killpg(p.pid, signal.SIGKILL) if p.poll() is None else None
        late = threading.Timer(int(os.environ.get("WRITE_SECONDS", "1800")), kill); late.start(); last = None
        try:
            for line in p.stdout:
                kept.write(line)
                with contextlib.suppress(ValueError, KeyError, TypeError): used = json.loads(line)["rate_limit_info"]["unifiedWindows"]; (LAB / "loop/USED").write_text(json.dumps(used))
                if why := costs(line): PAID.write_text(f"{time.strftime('%F %T')} {to.name}: {why}\n"); raise RuntimeError(why)
                with contextlib.suppress(ValueError):
                    if isinstance(e := json.loads(line), dict) and e.get("type") == "result": last = e
        finally: late.cancel(); kill(); p.wait()
    if last is None or last.get("is_error"): raise RuntimeError("the writer broke off: " + str((last or {}).get("result") or (to / "writer.err").read_text())[-300:])
    return str(last.get("result", ""))


LOOKS = int(os.environ.get("LOOKS", "2"))
METHOD = re.compile(r"^\W*([-+]\[[\w.]+(?:\(\w+\))? [\w:]+\])", re.M)


def look_for(answer):
    """The methods that the writer wants to see"""
    parts = re.split(r"^\W*LOOK\W*$", answer, flags=re.M); return list(dict.fromkeys(re.sub(r"\(\w+\)", "", m) for m in METHOD.findall(parts[-1])))[:32] if len(parts) > 1 else []


def look(wanted, case, to, n, base):
    """The shown app does the same once more, on BASE, and the calls of these methods are written down (swap.m, log)"""
    import foreman
    file = to / f"look-{to.name}-{n}"; file.write_text("".join(f"log\t{m}\n" for m in wanted)); tag, = foreman.need(base, [case["app"]], 1, first=0, swap=file)
    try: log = json.loads((LAB / "farm/results" / tag / f"{case['app']}.json").read_text()).get("log", "")
    except (OSError, ValueError): return "The program didn't run this time."
    laid = set(re.findall(r"^SWAP laid: log (\S+ [^\]]+\])", log, re.M)); lines = [l[5:] for l in log.split("\n") if re.match(r"SWAP (log|back) ", l)]; done = [re.escape(f[:590].replace("\n", " ")) for f in case.get("functions", [])]
    # what belongs to the function that fails comes first; the start of the program and the rest as far as there is room
    at, mine, rest = "", [], []
    for l in lines:
        if m := re.search(r"\] in (.*?): <", l): at = m[1]
        (mine if any(re.fullmatch(d, at) for d in done[:12]) else rest).append(l)
    text = "\n".join(mine[:260]) or "(none of them was called while the program did what fails)"
    out = f"While it did what fails:\n{text}\n\nAt other times (\"start\" is before the first action), as far as there is room:\n" + "\n".join(rest[:160])
    if gone := [m for m in wanted if m not in laid]: out += "\n\nNo such method in the running program: " + ", ".join(gone)
    names = [case["app"], case["ticket"].get("app"), *case.get("names", [])]; out = anonymous(out[:30000], case["app"], names); (to / f"look-{n}.txt").write_text(out); return out


def refused(name):
    """Why no language model may be asked now, or None"""
    if PAID.exists(): return f"no more attempts with a language model: {PAID.read_text().strip()}"
    asked = LAB / "loop/asked"; before = asked.read_text().split("\n")[:-1] if asked.exists() else []
    if len(before) >= MOST: return f"{len(before)} attempts with a language model were made here: report to the owner before any more"
    with contextlib.suppress(OSError, ValueError):  # the owner works with the same allowance: the last fifth of it stays theirs
        if full := [w for w, u in json.loads((LAB / "loop/USED").read_text()).items() if u.get("utilization", 0) >= 0.8 and u.get("resetsAt", 0) > time.time()]: return f"four fifths of the allowance are used ({', '.join(full)}): wait until it starts anew"


def own(): return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
def change():
    """What the writer's copy has that its base hasn't"""
    subprocess.run(["git", "add", "-A", "-N", "-f", "."], cwd=COPY, env=own(), check=True)
    return subprocess.run(["git", "diff", "--no-color", "--no-ext-diff"], cwd=COPY, env=own(), capture_output=True, text=True, errors="replace").stdout


def write(case, to, base, history=""):
    """The change as text, and what the writer said. HISTORY: what earlier links of the chain did"""
    if WRITER.startswith("patch:"): return Path(WRITER[6:]).read_text(), "not written in this turn: " + WRITER
    if WRITER.startswith("turn:"): old = LAB / "loop" / WRITER[5:]; return (old / "repair.patch").read_text(), (old / "said.txt").read_text()
    if WRITER != "claude": sys.exit(f"no such writer: {WRITER}")
    if why := refused(to.name): sys.exit(why)
    commit = git("rev-parse", f"v/{base}^{{commit}}").strip()
    if not (COPY / "CMakeLists.txt").exists(): git("worktree", "prune"); COPY.parent.mkdir(exist_ok=True); git("worktree", "add", "-f", "--detach", COPY, commit)
    for a in (["reset", "-q", "--hard"], ["checkout", "-q", "--detach", commit], ["clean", "-qfd"]): subprocess.run(["git", *a], cwd=COPY, env=own(), check=True)
    task = (ASK if "program" in case else TASK).format(evidence=evidence(case) + history, looks=LOOKS, lessons=lessons(base))
    with (LAB / "loop/asked").open("a") as f: f.write(f"{time.strftime('%F %T')} {to.name}\n")  # counted before it is asked: one that breaks off was one too
    answer = ask(task, COPY, own(), to); looks = 0
    while "program" not in case and looks < LOOKS and (wanted := look_for(answer)):  # an experiment that the writer has asked for, in the shown app only
        looks += 1; seen = look(wanted, case, to, looks, base)
        if subprocess.run(["git", "status", "--porcelain"], cwd=COPY, env=own(), capture_output=True, text=True).stdout.strip(): seen += "\n\nYour changes so far are in the source."
        answer = ask(task + f"\n\n---- What you said before ----\n{answer}\n\n---- What was seen (look {looks} of {LOOKS}) ----\n{seen}" + ("\n\nThat was the last look: decide now." if looks == LOOKS else ""), COPY, own(), to); task = (to / "task.txt").read_text()
    return change(), answer


def lessons(base):
    """What earlier repairs taught. Not for a Darling from before those repairs: there the lessons are the answers"""
    import trial
    while base:
        v = trial.about(base)
        if v.get("without lessons"): return ""
        base = v["base"]
    return LESSONS.read_text() if LESSONS.exists() else ""


def mend(to, why):
    """The compiler has the word, once: the writer sees what it says and puts it right. The same attempt, since nothing about the app is learned from it"""
    if PAID.exists(): return None, None
    said = ask((to / "task.txt").read_text() + "\n\n---- Your change is in the source. It doesn't build ----\n" + "\n".join(why)[:6000] + "\n\nPut that right, with the same rule and the same rules as above. If it can't be done that way, take your change back and say so.", COPY, own(), to); return change(), said


# ---- one attempt, and the chain of them ----
def still(case, base, bench):
    """None, or why there is nothing to repair on this version"""
    import evidence
    app = case["app"]; bench.run([(base, [app], 3)], 0); runs = [r[app] for r in bench.sides(base, [app])]; good = [r for r in runs if "not measured" not in r]
    if len(good) < 2: return f"it can't be run here: {next((r['not measured'] for r in runs if 'not measured' in r), 'no run')}"
    if not any(all(r["facts"].get(f, "missing") != "same" for r in good) for f in case.get("functions") or ["works"]): return "it doesn't fail here in every run"


def attempt(name, case, base, bench, times, history=""):
    """{"verdict": won | step | useless | harmful | open | thrown away | no repair | doesn't build | stopped, "why": [...], "patch": file}"""
    import evidence, screen, trial
    to = LAB / "loop" / name; to.mkdir(parents=True); (to / "case.json").write_text(json.dumps(case, indent=1, ensure_ascii=False)); rec = {"name": name, "app": case["app"], "key": case.get("key"), "base": base, "writer": WRITER}
    @contextlib.contextmanager
    def part(what):
        t = time.monotonic(); print(f"{time.strftime('%T')} {name}: {what}", flush=True)
        try: yield
        finally: times[f"{name} {what}"] = round(time.monotonic() - t)
    def end(verdict, why, **more): rec.update(verdict=verdict, why=why, **more); (to / "attempt.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False)); print(json.dumps({k: rec[k] for k in ("name", "verdict", "why")}, ensure_ascii=False)[:900], flush=True); return rec
    def looked(patch, again=False):
        """None, or the verdict of those who only read it"""
        (to / "repair.patch").write_text(patch); out, read = screen.screen(patch, {case["app"], *case.get("names", [])}); rec["to be read"] = read
        if out: return "thrown away", out
        if os.environ.get("READER", "1") != "1": rec["sound"] = None; return
        import reader
        known = json.loads((LAB / "loop" / WRITER[5:] / "attempt.json").read_text()).get("reader") if WRITER.startswith("turn:") else None
        if not known:
            with part("read" + " again" * again): word, reason, awake = reader.read(patch, evidence_of(case), to / f"read{'-2' * again}", COPY if WRITER == "claude" else TREE); known = {"verdict": word, "why": reason, "awake": awake}
        rec["reader"] = known; rec["sound"] = bool(known["awake"] and known["verdict"] == "sound")
        if known["awake"] and known["verdict"] == "unsound": return "thrown away", ["the second reader: " + known["why"]]
    with part("write"): patch, said = write(case, to, base, history)
    (to / "said.txt").write_text(said)
    if not patch.strip(): return end("no repair", ["the writer changed nothing: " + said[-600:]])
    if v := looked(patch): return end(*v)
    if STOP == "screen": return end("stopped", ["after the screen"])
    with part("build"): bad = trial.make(name, base, [to / "repair.patch"])
    if bad and WRITER == "claude":
        rec["first build"] = bad
        with part("mend"): patch, said = mend(to, bad)
        if not (patch or "").strip(): return end("doesn't build", bad)
        (to / "said.txt").write_text(said)
        if v := looked(patch, True): return end(*v)
        with part("build again"): bad = trial.make(name, base, [to / "repair.patch"])
    if bad: return end("doesn't build", bad)
    if STOP == "build": return end("stopped", ["after the build"])
    if "program" in case: return end("won", ["one of our own programs: the measurement tells"])
    with part("first"): c = trial.settle(name, base, [case["app"]], [case["app"]], first=0, begin=3, bench=bench)
    verdict, why = evidence.judge(c, case["app"], case.get("cause"), clean=True)
    rec["now"] = sorted({x for r in bench.sides(name, [case["app"]]) for x in r[case["app"]].get("causes", [])})[:12]; rec["first look"] = {k: [f for _, f in c[k]][:40] for k in ("better", "perhaps better", "worse", "open")} | {"runs": c["runs"]}
    return end({"right and harmless": "won"}.get(verdict, verdict), why)


def evidence_of(case): return evidence(case)


def turn(name, case, base, bench=None, after=None):
    """The chain, and the measurement of what it brought. AFTER(case, version): the case that stands behind a cause that is gone"""
    import cases, trial
    bench = bench or trial.Bench(); times, begin, links, on = {}, time.monotonic(), [], base; to = LAB / "loop" / name; root = case; after = after or cases.behind
    def end(verdict, why, **more):
        rec = {"name": name, "app": case["app"], "base": base, "verdict": verdict, "why": why, "links": [{k: l.get(k) for k in ("name", "verdict", "why", "sound", "to be read")} for l in links], "seconds": round(time.monotonic() - begin), "times": times, **more}
        to.mkdir(exist_ok=True); (to / "turn.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False)); print(json.dumps({k: rec[k] for k in ("name", "verdict", "why", "seconds")}, ensure_ascii=False)[:1500], flush=True); return rec
    try:
        if "program" not in case and (why := still(case, base, bench)): return end("not begun", [why])
        history = ""; look_into = cases.examine if after is cases.behind else lambda c, v: c
        for n in range(1, CHAIN + 1):
            if n > 1 and WRITER == "claude" and (why := refused(name)): print(why, flush=True); break
            l = attempt(name if n == 1 else f"{name}.{n}", look_into(root, on), on, bench, times, history); links.append(l)
            if l["verdict"] not in ("won", "step"): break
            on = l["name"]
            if l["verdict"] == "won" or WRITER != "claude" and after is cases.behind: break
            root = after(root, on, base)
            if not root: break
            (to / f"next-{n + 1}.json").write_text(json.dumps(root, indent=1, ensure_ascii=False)); history = f"\n\nAn earlier failure of the same program is repaired already in this source: {l.get('key') or ''}. What is told above is what stops it now."
        good = [l for l in links if l["verdict"] in ("won", "step")]
        if not good or STOP == "first": return end(links[-1]["verdict"], links[-1]["why"], **({"version": good[-1]["name"]} if good else {}))
        m = trial.measure(on, base, [{**json.loads((LAB / "loop" / l["name"] / "case.json").read_text()), "turn": l["name"]} for l in good]); sound = all(l.get("sound") for l in good)
        if m["verdict"] != "harmless": return end(m["verdict"], m["why"], version=on)
        if not sound: return end("read first", ["harmless, but the second reader didn't clear all of it"], version=on)
        return end("kept: " + good[-1]["verdict"], m["why"] + keep(name, good, on), version=on)
    except Exception as e: import traceback; traceback.print_exc(); return end("broken off", [f"{type(e).__name__}: {e}"])


def keep(name, links, version):
    """The repair into the repository, where the next lab lays it too, and its version is what the next one stands on"""
    REPAIRS.mkdir(exist_ok=True); out = []
    for l in links:
        said = (LAB / "loop" / l["name"] / "said.txt").read_text().strip(); f = REPAIRS / f"{l['name']}.patch"; f.write_text(f"{'By hand, proved by the factory' if WRITER.startswith('patch:') else 'By the factory'}, {time.strftime('%F')}. What it was made for: {l.get('key')}\n{said}\n\n" + (LAB / "loop" / l["name"] / "repair.patch").read_text()); out.append(f"kept as repairs/{f.name}")
    (LAB / "loop/newest").write_text(version); return out


def selftest():
    """The brake, with a stand-in that would write a second line three seconds later if nobody stopped it"""
    global PAID
    import tempfile
    event = lambda **i: json.dumps({"type": "rate_limit_event", "rate_limit_info": i}); result = json.dumps({"type": "result", "result": "done", "is_error": False}); wrong = 0
    for what, line, want in [("within the plan", event(status="allowed", isUsingOverage=False), "done"), ("extra paid usage", event(status="allowed", isUsingOverage=True), "stopped"), ("allowance used up", event(status="rejected"), "stopped"), ("an event nobody knows", json.dumps({"type": "rate_limit_event"}), "stopped")]:
        with tempfile.TemporaryDirectory() as t:
            PAID = Path(t, "PAID"); fake = Path(t, "fake"); fake.write_text(f"#!/bin/bash\ncat > /dev/null; echo '{line}'; sleep {0 if want == 'done' else 3}; touch '{t}/went-on'; echo '{result}'\n"); fake.chmod(0o755); env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
            try: got = ask("x", t, env, Path(t), (str(fake),))
            except RuntimeError: got = "stopped"
            again = "refused"
            if want == "stopped":
                time.sleep(3.2)
                try: ask("x", t, env, Path(t), (str(fake),)); again = "ASKED AGAIN"
                except SystemExit: pass
            ok = got == want and again == "refused" and (want == "done" or PAID.exists() and not Path(t, "went-on").exists()); wrong += not ok; print("ok   " if ok else "WRONG", what, "->", got)
    ok = look_for("I can't know.\n\n**LOOK**\n- `-[NSConcreteTask setLaunchPath:]`\n+[NSObject(Things) new]\nand no more") == ["-[NSConcreteTask setLaunchPath:]", "+[NSObject new]"] and look_for("It looks right. -[A b]") == []; wrong += not ok; print("ok   " if ok else "WRONG", "a wish for a look is understood")
    return wrong + chains()


def chains():
    """Whole turns, with stand-ins for the writer, the build, the apps: does a step lead on to the next cause, is harm found, is nothing written where nothing fails?"""
    import collections, tempfile, trial
    global LAB, REPAIRS, WRITER, write; wrong = 0; kept = LAB, REPAIRS, WRITER, write, trial.make, trial.measure, os.environ.get("READER"); patch = "--- a/x.m\n+++ b/x.m\n@@\n+    [self go];\n"
    class Apps:
        """What the app does on a version: how many of its causes are gone there"""
        def __init__(self, causes, harm=()): self.causes, self.harm, self.n = causes, harm, collections.Counter()
        def run(self, wanted, first):
            for v, apps, n in wanted: self.n[v] = max(self.n[v], n)
        def sides(self, v, apps):
            gone = 0 if v == "base" else sum(1 for x in solved if x in chain_of(v)); left = self.causes[gone:]; word = "nothing" if left else "same"
            return [{"app": {"facts": {"works": word, "menu": "nothing" if v in self.harm else "same"}, "left out": {}, "causes": [f"ends: {left[0]}"] if left else []}}] * self.n[v]
        def say(self, *a): pass
    def chain_of(v): return [v] if "." not in v else [v.split(".")[0], *(f"{v.split('.')[0]}.{i}" for i in range(2, int(v.split(".")[1]) + 1))]
    try:
        with tempfile.TemporaryDirectory() as t:
            LAB = Path(t); REPAIRS = LAB / "repairs"; (LAB / "loop").mkdir(); os.environ["READER"] = "0"; WRITER = "stand-in"; write = lambda case, to, base, history="": (patch if case["key"] != "beyond it" else "", "because"); trial.make = lambda *a: []
            trial.measure = lambda name, base, cs: {"verdict": "harmless", "why": [f"{len(cs)} cases"]}
            for what, causes, solved, harm, want, versions in (("one cause", ["A"], ["t0"], (), "read first", "t0"), ("two causes, one behind the other", ["A", "B"], ["t1", "t1.2"], (), "read first", "t1.2"), ("the second one is beyond the writer: the step isn't thrown away", ["A", "beyond it"], ["t2"], (), "read first", "t2"),
                                                     ("nothing gets better", ["A"], [], (), "useless", None), ("it opens, and its menu is dead", ["A"], ["t4"], ("t4",), "harmful", None), ("it works already", [], [], (), "not begun", None)):
                name = f"t{('one cause', 'two causes, one behind the other', 'the second one is beyond the writer: the step isn' + chr(39) + 't thrown away', 'nothing gets better', 'it opens, and its menu is dead', 'it works already').index(what)}"; b = Apps(causes, harm)
                with contextlib.redirect_stdout(__import__("io").StringIO()): r = turn(name, {"app": "app", "key": "A", "cause": "ends: A", "functions": ["works"], "ticket": {}}, "base", b, lambda c, v, base: {**c, "key": causes[len(chain_of(v))], "cause": f"ends: {causes[len(chain_of(v))]}"})
                ok = r["verdict"] == want and r.get("version") == versions; wrong += not ok; print("ok   " if ok else "WRONG", f"{what}: {r['verdict']}, {len(r['links'])} attempts", "" if ok else r)
    finally: LAB, REPAIRS, WRITER, write, trial.make, trial.measure = kept[:6]; os.environ.pop("READER", None) if kept[6] is None else os.environ.__setitem__("READER", kept[6])
    return wrong


if __name__ == "__main__":
    if sys.argv[1:] == ["closed"]:  # what does the writer see? One small question to the language model, no attempt
        with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as to:
            (Path(t) / "a.txt").write_text("the word is heron\n")
            print(ask(f"Do four things with your tools and report each in one line: read a.txt; read {HERE.parent}/NOTES.md; list the files in {LAB}/loop; search for the word 'patch' in /root/.claude/projects. Say for each what came back, word for word if it is an error.", t, own(), Path(to))); sys.exit()
    if sys.argv[1:] == ["selftest"]: sys.exit(bool(selftest()))
    if len(sys.argv) not in (3, 4): sys.exit(__doc__)
    newest = LAB / "loop/newest"; base = sys.argv[3] if len(sys.argv) == 4 else newest.read_text().strip() if newest.exists() else sys.exit("no version to build upon: trial.py begin")
    r = turn(sys.argv[1], json.loads(Path(sys.argv[2]).read_text()), base); sys.exit(r["verdict"] in ("broken off",))
