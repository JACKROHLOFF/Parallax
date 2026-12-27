#!/usr/bin/env python3
"""foreman.py: keeps the machine busy. Everything that takes time is a job in a queue; building, measuring and writing go on side by side, and when nobody asks for anything it measures what makes later verdicts surer.

    foreman.py serve              takes jobs, best first, as long as there is room (one of these at a time; stops when LAB/loop/foreman/stop is there)
    foreman.py version NAME DIR   freezes a laid Darling (hard links) as LAB/loop/versions/NAME; it never changes again, so every run on it can be used by every later question
    foreman.py look               what runs, what waits, how busy the machine was
    foreman.py run VERSION APP I [SWAP]    one run of one app (what the server starts): LAB/farm/results/VERSION-I/APP.json

    foreman.py selftest           the queue itself with stand-ins for the work: order, room, what may not go on side by side, a server that is killed and comes back

From a program:  need(version, apps, n, first=..., swap=...)  asks for runs 1..n of each app and waits; ask(...) the same without waiting; wait(wanted); do(kind, name, words) any other job, and its exit code. A run that is there already isn't made again.
Room: one unit is an app being tried (it mostly waits for its windows); a round of the question programs is four, since they are measured in milliseconds; a build is two, at the lowest priority of the processor, and never beside a round
of questions, which would then time out and look like harm. Every run keeps how busy the machine was ("lab" in its result), so that a difference can be held against the load."""
import json, os, re, shutil, signal, subprocess, sys, threading, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parents[2]; sys.path[:0] = [str(HERE), str(DEV / "farm")]; sys.dont_write_bytecode = True
LAB = Path(os.environ.setdefault("LAB", "/srv/lab")); AT = LAB / "loop/foreman"; VERSIONS = LAB / "loop/versions"; RESULTS = LAB / "farm/results"
ROOM = float(os.environ.get("ROOM", "7")); COST = {"run": 1, "ask": 4, "build": 2, "write": 0}; APART = {"ask", "build"}  # no two of these at once
os.environ.setdefault("FARM_LIST", str(LAB / "farm/pinned.json")); os.environ.setdefault("LIMIT_MB", "700"); os.environ.setdefault("KEEP_MB", "60000"); os.environ["SHUT"] = "1"
PAUSE = 1.5
ENOUGH = 13  # GB free before an app is begun: the sandbox refuses below 10 (suite/sandbox.sh), and those already begun still unpack
ALIAS = lambda: json.loads((AT / "alias.json").read_text()) if (AT / "alias.json").exists() else {}  # {version: [tags of runs that were made on it before there was a foreman]}


def tags(version, n=None):
    """The names of its runs, the first N"""
    old = ALIAS().get(version, []); return [*old, *(f"{version}-{i}" for i in range(len(old) + 1, (n or 64) + 1))][:n]


def room():
    """How much goes on at once; LAB/loop/foreman/room changes it while the server works (less, while somebody else measures on this machine)"""
    try: return float((AT / "room").read_text())
    except (OSError, ValueError): return ROOM


def done(tag, app): return (RESULTS / tag / f"{app}.json").exists()


def refused(tag, app):
    """Did the sandbox refuse to begin because the disk was too full?"""
    try: return "GB of the disk is free" in str(json.loads((RESULTS / tag / f"{app}.json").read_text()).get("trouble"))
    except (OSError, ValueError): return False


def version(name, parts):
    to = VERSIONS / name; to.parent.mkdir(parents=True, exist_ok=True)
    if to.exists(): raise SystemExit(f"{name} is there already, and versions never change")
    new = to.with_name(name + ".new"); subprocess.run(["rm", "-rf", new], check=True); subprocess.run(["cp", "-al", str(Path(parts).resolve()), str(new)], check=True); new.rename(to); return to


def put(kind, name, first=5, **job):
    """A job into the queue; the same name twice is one job, with the better place of the two"""
    (AT / "queue").mkdir(parents=True, exist_ok=True); f = AT / "queue" / f"{name}.json"
    if (AT / "running" / f.name).exists(): return
    since = time.time()
    if f.exists():
        try: old = json.loads(f.read_text()); first, since = min(first, old["first"]), old["since"]  # asked for again: it has waited all the while
        except (OSError, ValueError, KeyError): pass
    new = f.with_suffix(f".{os.getpid()}.{threading.get_ident()}"); new.write_text(json.dumps({"kind": kind, "name": name, "first": first, "since": since, **job})); new.replace(f)


UNWATCHED = "unwatched"  # as a SWAP: the app runs without our own library in it (witness.m), as a user would start it


def ask(version, apps, n, first=5, swap=None):
    """Runs 1..n of these apps on this version, as far as they aren't there. SWAP: a plan of swap.m, or UNWATCHED; such runs have tags of their own, since they are another Darling"""
    out = []
    for i, tag in enumerate(tags(version, n) if swap is None else [f"{version}+{Path(swap).name}-{i}" for i in range(1, n + 1)], 1):
        for app in apps:
            out.append((tag, app))
            if not done(tag, app): put("run", f"{tag}.{app}", first + i * .1, version=version, tag=tag, app=app, swap=str(swap) if swap else None)
    return out


def working(patience=90):
    """A server that was killed may come back within PATIENCE"""
    until = time.time() + patience
    while not alive():
        if time.time() > until: raise RuntimeError("no foreman is at work")
        time.sleep(1)


def wait(asks, patience=14400):
    """ASKS: argument lists for ask(), waited for together, so that both sides of a comparison are run in the same hours. What doesn't come within PATIENCE is told by its absence"""
    again = lambda: [w for a, k in asks for w in ask(*a, **k)]; wanted, until, last = again(), time.time() + patience, time.time()
    while time.time() < until and any(not done(*w) for w in wanted):
        working(); time.sleep(PAUSE)
        if time.time() - last > 60: last = time.time(); again()  # a job that was lost with its server
    return sorted({t for t, _ in wanted}, key=lambda t: (t.rsplit("-", 1)[0], int(t.rsplit("-", 1)[1])))


def need(*a, patience=14400, **k): return wait([(a, k)], patience)


def do(kind, name, words, first=2, patience=14400, **job):
    """Any other job, and waits for it: its exit code. The same name again is the same job again"""
    ended = AT / "ended" / f"{name}.json"; ended.unlink(missing_ok=True); put(kind, name, first, words=[str(w) for w in words], **job); until, last = time.time() + patience, time.time()
    while not ended.exists():
        if time.time() > until: raise RuntimeError(f"{name} didn't end within {patience} s")
        working(); time.sleep(PAUSE)
        if time.time() - last > 60: last = time.time(); put(kind, name, first, words=[str(w) for w in words], **job)
    return json.loads(ended.read_text())["code"]


def alive():
    try: os.kill(int((AT / "pid").read_text()), 0); return True
    except (OSError, ValueError): return False


def run(version, app, tag, swap=None):
    """One app once on a frozen version. What farm.run does around a run of many, without the parts that take longer than the run"""
    import evidence, farm
    results = RESULTS / tag; results.mkdir(parents=True, exist_ok=True); os.chmod(results, 0o777); mine = f"{tag}.{app}"; apps = LAB / "apps/new" / f"farm-{mine}"
    if swap == UNWATCHED: os.environ["WITNESSED"], swap = "0", None
    if swap: (LAB / "probes/swap").mkdir(exist_ok=True); shutil.copy(swap, LAB / "probes/swap" / Path(swap).name); os.chmod(LAB / "probes/swap" / Path(swap).name, 0o644); os.environ["SWAP"] = Path(swap).name
    before = os.getloadavg()[:1]
    try:
        farm.fetch(app, farm.listed()[app], apps); use = (evidence.genuine().get(app) or {}).get("use") or {}; way = {}
        if use.get("eye"): way["eye"] = [c["label"] for c in use["eye"].get("clicks", [])]
        if road := [f["name"] for f in (use.get("explored") or {}).get("functions", [])]: way["road"] = road
        if way: (apps / app / "path.json").write_text(json.dumps(way))
        # its own folder until it is whole: who waits for the file must not read half of it, and two runs of an app don't meet
        part = results / f".{app}"; part.mkdir(exist_ok=True); os.chmod(part, 0o777); farm.look(mine, str(VERSIONS / version), [app], part)
        said = part / f"{app}.json"
        if said.exists(): d = json.loads(said.read_text()); d["lab"] = {"load": [round(x, 1) for x in (*before, os.getloadavg()[0])], "beside": sorted(f.stem.split(".")[0] for f in (AT / "running").glob("*.json") if f.stem != mine), "ended": time.time()}; said.write_text(json.dumps(d))
        for f in sorted(part.iterdir(), key=lambda f: f.suffix == ".json"): f.replace(results / f.name)
        part.rmdir()
    except Exception as e: (results / f"{app}.json").write_text(json.dumps({"app": app, "trouble": str(e) or type(e).__name__}))
    finally: subprocess.run(["chmod", "-R", "u+w", str(apps)], capture_output=True); shutil.rmtree(apps, ignore_errors=True)


def start(job):
    env = {**os.environ, "JOBS": "3", "FOREMAN_JOB": job["name"]}
    if job["kind"] == "run" and "version" in job: words = [sys.executable, "-B", str(HERE / "foreman.py"), "run", job["version"], job["app"], job["tag"], *([job["swap"]] if job.get("swap") else [])]
    else: words = job["words"]; env |= job.get("env", {})
    if job["kind"] == "build": words = ["nice", "-n", "19", *words]
    log = (AT / "logs" / f"{job['name']}.log").open("w"); return subprocess.Popen(["bash", "-c", f'source "{LAB}/cloud-env.sh"; exec "$@"', "job", *words], stdout=log, stderr=subprocess.STDOUT, env=env, start_new_session=True)


def serve(work=True):
    for d in ("queue", "running", "logs", "ended"): (AT / d).mkdir(parents=True, exist_ok=True)
    if alive(): sys.exit("one is at work already")
    (AT / "pid").write_text(str(os.getpid())); (AT / "stop").unlink(missing_ok=True)
    for f in (AT / "running").glob("*.json"):  # left over from a server that was killed: its jobs still run without it, and beside a second one of the same name both would write into one place
        try: old = json.loads(f.read_text()); mine = old["name"].encode() in Path(f"/proc/{old['pid']}/environ").read_bytes()
        except (OSError, ValueError, KeyError): mine = False
        if mine: os.killpg(old["pid"], signal.SIGKILL)
        f.rename(AT / "queue" / f.name)
    if work: subprocess.run(["bash", "-c", f'source "{LAB}/cloud-env.sh"; for p in witness swap; do bash "{DEV}/cloud/probe.sh" $p; done'])
    going, busy, begin, told, idle_at = {}, 0.0, time.time(), time.time(), 0
    while True:
        for name, (p, job, t) in list(going.items()):
            if p.poll() is None and time.time() - t < job.get("most", 7200 if job["kind"] != "run" else 420): continue
            if p.poll() is None: os.killpg(p.pid, signal.SIGKILL); p.wait()
            if "tag" in job and refused(job["tag"], job["app"]) and job.get("again", 0) < 3:  # the computer's fault: it says nothing about the app
                (RESULTS / job["tag"] / f"{job['app']}.json").unlink(); (AT / "queue" / f"{name}.json").write_text(json.dumps({**job, "again": job.get("again", 0) + 1})); (AT / "running" / f"{name}.json").unlink(missing_ok=True); going.pop(name); continue
            if "tag" in job and not done(job["tag"], job["app"]): (RESULTS / job["tag"]).mkdir(parents=True, exist_ok=True); (RESULTS / job["tag"] / f"{job['app']}.json").write_text(json.dumps({"app": job["app"], "trouble": "the run broke off"}))
            (AT / "ended" / f"{name}.json").write_text(json.dumps({"code": p.returncode, "seconds": round(time.time() - t)})) if "tag" not in job else None
            (AT / "running" / f"{name}.json").unlink(missing_ok=True); going.pop(name)
            with (AT / "done.tsv").open("a") as f: f.write(f"{time.strftime('%F %T')}\t{job['kind']}\t{name}\t{time.time() - t:.0f}\t{p.returncode}\n")
        if (AT / "stop").exists() and not going: return
        if not (AT / "stop").exists():
            jobs = []
            for f in (AT / "queue").glob("*.json"):
                try: jobs.append(json.loads(f.read_text()))
                except (OSError, ValueError): pass
            for job in sorted(jobs, key=lambda j: (j["first"], j["since"])):
                f = AT / "queue" / f"{job['name']}.json"
                if "tag" in job and done(job["tag"], job["app"]): f.unlink(missing_ok=True); continue
                used, kinds = sum(COST[j["kind"]] for _, j, _ in going.values()), [j["kind"] for _, j, _ in going.values()]
                if COST[job["kind"]] and used + COST[job["kind"]] > room() or job["kind"] in kinds and job["kind"] in ("build", "ask") or job["kind"] in APART and set(kinds) & APART:
                    if job["first"] < 5 and (job["kind"] != "build" or time.time() - job["since"] > 45 and not set(kinds) & APART): break  # what is urgent and large gets its room: nothing smaller slips in before it. A build waits a little for it, and not for ever: it needs two places, and runs of one app never leave two free
                    continue
                free = shutil.disk_usage(LAB).free >> 30
                if free < (ENOUGH if job["kind"] == "run" else 8): print(f"{free} GB are free: too little for {job['name']}", flush=True); time.sleep(5); break
                f.replace(AT / "running" / f.name); p = start(job); (AT / "running" / f.name).write_text(json.dumps({**job, "pid": p.pid})); going[job["name"]] = (p, job, time.time())
            if not jobs and time.time() - idle_at > 20: idle_at = time.time(); idle()
        busy += min(1, sum(COST[j["kind"]] for _, j, _ in going.values()) / room()) * 1.0; (AT / "busy").write_text(f"{busy / max(1, time.time() - begin):.2f}")
        time.sleep(1 if work else .05)


def idle():
    """Nobody asks for anything: the plans in LAB/loop/foreman/idle.json, in their order. {"kind": "again", "version", "apps", "n"}: more runs of the base, so that a loss can be told from luck; or {"kind": "words", ...}"""
    try: plans = json.loads((AT / "idle.json").read_text())
    except (OSError, ValueError): return
    for p in plans:
        if p["kind"] == "again":
            for n in range(1, p["n"] + 1):  # the runs that all have first, then the next one for all
                if any(not done(t, a) for t in tags(p["version"], n) for a in p["apps"]): ask(p["version"], p["apps"], n, first=8); return
        elif p["kind"] == "words" and not (AT / "logs" / f"{p['name']}.log").exists(): put("ask" if p.get("large") else "run", p["name"], 9, words=p["words"]); return


def look():
    now = lambda d: [json.loads(f.read_text()) for f in (AT / d).glob("*.json")]
    r, q = now("running"), now("queue"); print("at work" if alive() else "NOT AT WORK", "| busy", (AT / "busy").read_text() if (AT / "busy").exists() else "?", "| runs:", ", ".join(j["name"] for j in r) or "nothing", "| waiting:", len(q), *(j["name"] for j in sorted(q, key=lambda j: j["first"])[:4]))


def selftest():
    """The queue with stand-ins, in a folder of its own. The server is a process, so that it can be killed"""
    global AT, PAUSE, RESULTS
    import tempfile
    top = Path(tempfile.mkdtemp()); AT, PAUSE, RESULTS = top / "foreman", .05, top / "results"; AT.mkdir(); (AT / "room").write_text("6"); wrong = 0
    def server(): return subprocess.Popen([sys.executable, "-B", "-c", f"import sys; sys.path[:0] = [{str(HERE)!r}]\nimport foreman\nfrom pathlib import Path\nforeman.AT, foreman.RESULTS = Path({str(AT)!r}), Path({str(RESULTS)!r})\nforeman.serve(work=False)"], start_new_session=True)
    def job(kind, name, first, seconds, code=0): put(kind, name, first, words=["bash", "-c", f"echo $(date +%s.%N) begins {name} >> {top}/said; sleep {seconds}; echo $(date +%s.%N) ends {name} >> {top}/said; exit {code}"])
    def say(ok, what): nonlocal wrong; wrong += not ok; print("ok   " if ok else "WRONG", what)
    def ended(names, until=20):
        end = time.time() + until
        while time.time() < end and any(not (AT / "ended" / f"{n}.json").exists() for n in names): time.sleep(.05)
        return all((AT / "ended" / f"{n}.json").exists() for n in names)
    def times(): t = {}; [t.setdefault(w[2], {}).setdefault(w[1], []).append(float(w[0])) for l in (top / "said").read_text().split("\n") if len(w := l.split()) == 3]; return t
    for i in range(8): job("run", f"r{i}", 8, .4)
    job("build", "b", 3, .6); job("ask", "a", 1, .5); job("run", "bad", 2, 0, 3); s = server(); say(ended([*(f"r{i}" for i in range(8)), "a", "b", "bad"]), "all jobs come to an end"); t = times()
    say(t["a"]["begins"][0] <= min(t[f"r{i}"]["begins"][0] for i in range(8)), "what is urgent begins first"); over = lambda x, y: t[x]["begins"][0] < t[y]["ends"][0] and t[y]["begins"][0] < t[x]["ends"][0]
    say(not over("a", "b"), "a build and a round of questions are never side by side"); say(json.loads((AT / "ended/bad.json").read_text())["code"] == 3, "the exit code of a job is kept")
    at = sorted([(x, 1) for n in t if n[0] == "r" for x in t[n]["begins"]] + [(x, -1) for n in t if n[0] == "r" for x in t[n]["ends"]]); level = most = 0
    for _, d in at: level += d; most = max(most, level)
    say(2 <= most <= 6, f"never more at once than there is room for ({most})")
    job("run", "long", 2, 1.5)
    while "long" not in times(): time.sleep(.05)
    s.kill(); s.wait(); first = json.loads((AT / "running/long.json").read_text())["pid"]; say(not alive(), "a killed server is seen as gone"); s = server(); say(ended(["long"]), "its job is begun again by the next one"); t = times()
    say(len(t["long"]["begins"]) == 2 and len(t["long"]["ends"]) == 1 and not Path(f"/proc/{first}").exists(), "and the one left over didn't go on beside it"); (AT / "stop").touch(); say(s.wait(10) == 0, "it stops when it is told"); shutil.rmtree(top); return wrong


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["serve"]: serve()
    elif a == ["selftest"]: sys.exit(bool(selftest()))
    elif a == ["look"]: look()
    elif a[:1] == ["version"] and len(a) == 3: print(version(*a[1:]))
    elif a[:1] == ["run"] and len(a) in (4, 5): run(a[1], a[2], a[3], *a[4:])
    else: sys.exit(__doc__)
