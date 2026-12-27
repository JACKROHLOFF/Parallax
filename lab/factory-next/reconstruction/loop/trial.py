#!/usr/bin/env python3
"""trial.py: from changes to a verdict, by experiments that the foreman runs. It took the place of the second half of turn.py and of batch.py (their judge hid damage).

A version is a Darling that never changes again: LAB/loop/versions/NAME, and the tag v/NAME in the source's history is exactly what it was built from. Every version but the first stands on another one, so repairs can build on each other.

    trial.py begin NAME PARTS                        the first version: a laid Darling, and the source as it is now
    trial.py build NAME BASE PATCH...                BASE with these changes (a name of a turn stands for its repair.patch): built, laid, checked for names that got lost, frozen
    trial.py forget NAME BASE COMMIT                 BASE without our own repairs since COMMIT, for the test of what the factory can do when only its know-how is left
    trial.py measure NAME BASE [CASE.json...]        the version against BASE: our own programs with macOS's answers, the shown apps, then every app; what is in doubt is run again on both sides until it is settled
    trial.py stack NAME BASE CASE.json=PATCH...      several repairs at the price of one: together first; is the whole harmful, then the halves, until it is known which one it was. What is left is the new version
    trial.py sealed NAME BASE                        the same comparison in apps that nobody made anything for (unseen.py): numbers only
    trial.py selftest                                the whole way to a verdict with apps that are made up: how often is a harmless change blamed, how often is damage of which size missed?

Never says "luck": what stays in doubt after MOST runs a side is "open", is named, and is counted beside what the same Darling against itself leaves open (evidence.py)."""
import collections, contextlib, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parents[2]; sys.path[:0] = [str(HERE), str(DEV / "farm")]; sys.dont_write_bytecode = True
import evidence, foreman, questions, touched, unseen

LAB = foreman.LAB; TRIALS = LAB / "loop/trials"; VERSIONS = foreman.VERSIONS; TREE = LAB / "src/darling-work"; MOST = int(os.environ.get("RUNS", "20"))
GIT = {**os.environ, "GIT_DIR": str(LAB / "src/darling-work.git"), "GIT_WORK_TREE": str(TREE)}


def sh(*a, **k): return subprocess.run([str(x) for x in a], capture_output=True, text=True, errors="replace", **k)
def git(*a, check=True):
    r = sh("git", *a, env=GIT, cwd=TREE)
    if check and r.returncode: raise RuntimeError(f"git {a[0]}: {r.stderr[-300:]}")
    return r.stdout
def patch(name): p = Path(name); return p.resolve() if p.suffix == ".patch" and p.exists() else LAB / "loop" / name / "repair.patch"


# ---- versions ----
@contextlib.contextmanager
def source():
    """The source and the build belong to one at a time"""
    import fcntl
    with (LAB / "loop/source.lock").open("w") as f: fcntl.flock(f, fcntl.LOCK_EX); yield


def begin(name, parts):
    if git("status", "--porcelain", "-uno").strip(): git("add", "-u"); git("commit", "-q", "-m", f"what lay in the source when {name} was built from it")
    foreman.version(name, parts); git("tag", "-f", f"v/{name}"); (TRIALS / name).mkdir(parents=True, exist_ok=True); (TRIALS / name / "version.json").write_text(json.dumps({"name": name, "base": None, "patches": [], "touched": {}, "source": git("rev-parse", "HEAD^{tree}").strip()}, indent=1)); index(name)


def index(name): sh(sys.executable, "-B", DEV / "factory-next/intelligence/whence.py", "index", TREE, env={**os.environ, "WHENCE": str(TRIALS / name / "whence.pickle")})


def forget(name, base, commit, until="base"):
    """A Darling from before our own repairs, for the test of what the factory can do without them: BASE, and all that lies between COMMIT and UNTIL (a tag of the source) taken back. Whoever writes for it gets no lessons (turn.py): they were drawn from those repairs"""
    to = TRIALS / name; to.mkdir(parents=True, exist_ok=True); f = to / "taken-back.patch"; f.write_bytes(subprocess.run(["git", "diff", "--binary", "--full-index", until, commit], cwd=TREE, env=GIT, capture_output=True, check=True).stdout)
    if why := build(name, base, [f], older=True): return why
    v = about(name); v.update({"without lessons": True, "as it was at": commit, "touched": {}}); (to / "version.json").write_text(json.dumps(v, indent=1)); index(name); return []


def compiled():
    """[] or what couldn't be built. What never could be, before any change (LAB/loop/never-built), is nobody's fault"""
    sh("bash", DEV / "cloud/dev.sh", "turn", "-k0", "all"); log = (LAB / "scratch/dev-turn.log").read_text(errors="replace"); f = LAB / "loop/never-built"; never = set(f.read_text().split("\n")) if f.exists() else set()
    if "build ended" not in log: raise RuntimeError("the build broke off")
    bad = sorted({l.split("] ")[-1].split(":")[-1].strip() for l in log.split("\n") if l.startswith("FAILED")} - never); said = []
    for piece in re.split(r"^(?=FAILED: |\[\d+/\d+\])", log, flags=re.M):
        if piece.startswith("FAILED: ") and any(b in piece.split("\n", 1)[0] for b in bad): said += re.findall(r"^.*error: .*$", piece, re.M)
    return [f"doesn't build: {', '.join(bad[:4])}", *list(dict.fromkeys(said))[:12]] if bad else []


def lost_swift(base, parts):
    """Swift frameworks of the factory whose file was just replaced by one straight from the build"""
    out, laid = set(), json.loads((parts / ".laid.json").read_text())
    for r in (base / "factory-files.txt").read_text().split("\n"):
        if not (m := re.search(r"/(?:Private)?Frameworks/(\w+)\.framework/Versions/\w+/\1$|/usr/lib/swift/libswift(\w+)\.dylib$", r)): continue
        name, new, old = m[1] or m[2], parts / r, base / r
        if (DEV / "factory/swift/written" / f"{name}.tar.xz").exists() and new.exists() and old.exists() and not new.samefile(old) and r in laid and Path(laid[r][0]).exists() and new.read_bytes() == Path(laid[r][0]).read_bytes(): out.add(name)
    return sorted(out)


def lay(base, parts):
    """BASE as it is, in a folder of its own, with what was built; the libraries that lost their generated half that way get it back"""
    subprocess.run(["rm", "-rf", str(parts)], check=True); subprocess.run(["cp", "-al", str(base), str(parts)], check=True); env = {**os.environ, "PARTS": str(parts), "FACTORY": "0"}
    a = sh("bash", DEV / "cloud/lay.sh", env=env); b = sh("bash", "-c", f'source "{LAB}/cloud-env.sh"; cd "{DEV}/factory/objc" && JOBS=4 python3 -B assemble.py again stale', env=env)
    swift = lost_swift(base, parts); c = sh("bash", "-c", f'source "{LAB}/cloud-env.sh"; JOBS=2 python3 -B "{DEV}/factory/swift/written.py" again "$@"', "swift", *swift, env=env) if swift else None
    return a.stdout + a.stderr[-2000:] + "\n---- generated halves\n" + b.stdout[-20000:] + b.stderr[-2000:] + (f"\n---- generated Swift halves: {' '.join(swift)}\n" + c.stdout[-20000:] + c.stderr[-2000:] if c else "")


def stopped(said):
    """The halves that don't go together with it. Not those that never did, before any change (LAB/loop/never-laid), nor one that the first pass gave up and the Swift pass after it built anew and laid"""
    f = LAB / "loop/never-laid"; never = set(f.read_text().split()) if f.exists() else set(); laid = set(re.findall(r"^\S+ \d+ s laid into (\S+)$", said, re.M))
    return [l for l in re.findall(r"^\S+: STOPPED.*$", said, re.M) if (n := l.split(": ")[0]) not in never and not n.lstrip("/") in laid]


def changed(base, parts):
    """The files that are not those of BASE"""
    out = []
    for at, _, files in os.walk(parts):
        for f in files:
            p = Path(at, f); r = p.relative_to(parts); q = base / r
            if p.is_symlink() or r.parts[0].startswith(".") or not q.exists() or q.is_symlink(): continue
            if not p.samefile(q) and p.read_bytes() != q.read_bytes(): out.append(str(r))
    return sorted(out)


def exported(f): return {l.split()[-1] for l in sh(LAB / "swift-compiler/usr/bin/llvm-nm", "-gU", "--arch=x86_64", f).stdout.splitlines() if l.strip() and not l.endswith(":")}


def names_lost(base, parts, files):
    """Names that a changed library no longer has: a generated half that fell out says nothing by itself, and the Darling without it opens apps and does a part of what it should"""
    out = {}
    for r in files:
        with (parts / r).open("rb") as f:
            if f.read(4) not in (b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe"): continue
        before, now = exported(base / r), exported(parts / r)
        if gone := before - now: gone = still_missed(gone, now - before)
        if gone: out[r] = sorted(gone)
    return out


def still_missed(gone, new):
    """Without the names of Swift that are there under another one: a function that moved to where macOS declares it has a new name and is the same function (demanded.py)"""
    import demanded
    swift = {n for n in gone if n.startswith(("_$s", "$s"))}
    if not swift or not new: return gone
    there = {demanded.plain(s) for s in demanded.spoken(n for n in new if n.startswith(("_$s", "$s"))).values()}; return {n for n, s in demanded.spoken(swift).items() if demanded.plain(s) not in there} | (gone - swift)


def build(name, base, patches, older=False):
    """[] when it is a version now, else why not. The source stays at what was built last; the next build goes to its own base first"""
    to = TRIALS / name; to.mkdir(parents=True, exist_ok=True); new = LAB / "loop/parts-try"; began = time.time(); (to / "failed.json").unlink(missing_ok=True); files = [patch(p) for p in patches]; what = {}
    label = lambda f: f.parent.name if f.name == "repair.patch" else f.stem
    if (VERSIONS / name).exists(): return []
    def no(why): (to / "failed.json").write_text(json.dumps(why, indent=1, ensure_ascii=False)); return why
    with source():
        if git("status", "--porcelain", "-uno").strip(): return no(["the source has changes that are in no commit: not begun"])
        git("checkout", "-q", "--detach", f"v/{base}")
        for f in files:
            if (r := sh("git", "apply", "--index", "--whitespace=nowarn", f, cwd=TREE, env=GIT)).returncode: return no([f"{label(f)} doesn't fit: {r.stderr[:300]}"])
            git("commit", "-q", "--allow-empty", "-m", f"loop {name}: {label(f)}"); what[label(f)] = {} if older else touched.touched(f.read_text(), TREE)
        if bad := compiled(): shutil.copy(LAB / "scratch/dev-turn.log", to / "build.log"); return no(bad)
        said = lay(VERSIONS / base, new); (to / "lay.log").write_text(said)
        if m := stopped(said): return no(["a generated half doesn't go together with it: " + "; ".join(m)[:600]])
        files_new = changed(VERSIONS / base, new)
        if not older and (gone := names_lost(VERSIONS / base, new, files_new)): (to / "names-lost.json").write_text(json.dumps(gone, indent=1)); return no([f"names that Darling had are gone: " + "; ".join(f"{len(v)} of {Path(k).name} ({', '.join(v[:3])})" for k, v in gone.items())[:600]])
        new.rename(VERSIONS / name); git("tag", "-f", f"v/{name}")
        (to / "version.json").write_text(json.dumps({"name": name, "base": base, "patches": [str(f) for f in files], "touched": what, "changed files": files_new, "source": git("rev-parse", "HEAD^{tree}").strip(), "seconds": round(time.time() - began)}, indent=1)); return []


def make(name, base, patches):
    """build(), as a job among the others"""
    if (VERSIONS / name).exists(): return []
    foreman.do("build", f"build-{name}", [sys.executable, "-B", HERE / "trial.py", "build", name, base, *patches], first=2)
    if (VERSIONS / name).exists(): return []
    f = TRIALS / name / "failed.json"; return json.loads(f.read_text()) if f.exists() else ["the build broke off: " + (foreman.AT / "logs" / f"build-{name}.log").read_text(errors="replace")[-400:]]


def about(name): return json.loads((TRIALS / name / "version.json").read_text())


def since(name, base):
    """Everything that lies between two versions: {repair: what it touches}"""
    out = {}
    while name != base:
        v = about(name); out = {**v["touched"], **out}; name = v["base"]
        if name is None: raise SystemExit(f"it doesn't stand on {base}")
    return out


# ---- our own programs ----
def shaped(tag, hide=()):
    """A round of the programs in the shape of evidence.sample; HIDE: {program: [hidden lines]}"""
    out = questions.load(tag)
    for p, h in dict(hide).items(): out = questions.split(out, p, set(h))
    return {p: {"facts": f, "left out": {}, "causes": []} for p, f in out.items()}


def ask(name, i, some=()):
    """Round I of the programs on a version. Rounds of a few programs have a name of their own, for they aren't whole ones"""
    import hashlib
    tag = f"{name}-q{i}" + (f"-{hashlib.sha1(' '.join(sorted(some)).encode()).hexdigest()[:6]}" if some else "")
    if not (questions.KEPT / f"{tag}.json").exists(): foreman.do("ask", f"ask-{tag}", [sys.executable, "-B", HERE / "questions.py", "run", tag, VERSIONS / name, *some], first=1, patience=5400)
    return tag


def programs(name, base, hide=()):
    before = [shaped(ask(base, i), hide) for i in (1, 2, 3)]; whole = shaped(ask(name, 1), hide); nothing = {"facts": {}, "left out": {}, "causes": []}
    for p in {p for b in before for p in b} - set(whole): whole[p] = nothing  # a program that said nothing at all has lost every answer
    other = sorted({p.removesuffix(" (hidden)") for p in whole if any(b.get(p, nothing)["facts"] != whole[p]["facts"] for b in before)} | set(dict(hide))); now = [whole]
    for i in (2, 3):  # two rounds of one Darling differ in 0 or 1 of 122,753 lines: only what says something else is asked again
        more = shaped(ask(name, i, other), hide) if other else {}; now.append({**whole, **{p: more.get(p, nothing) for p in whole if p.removesuffix(" (hidden)") in other}})
    c = evidence.compare(before, now); c["say something else"] = other; return c


# ---- apps ----
def settle(name, base, apps, shown=(), sealed=(), first=3, begin=3, bench=None):
    """Both sides, until nothing is in doubt or MOST runs are made. Everything is judged by all runs of both sides: a run that is there is never left out.
    The base has runs from other hours, when the machine did other work. So whatever is in doubt runs again on both sides at the same time, before a word is said"""
    bench = bench or Bench(); n, some, log, there, beside = begin, list(apps), [], {a: 3 for a in apps}, set()
    while True:
        want = collections.defaultdict(list); [want[there[a]].append(a) for a in some]; bench.run([(name, some, n)] + [(base, few, k) for k, few in sorted(want.items())], first); c = evidence.compare(bench.sides(base, apps), bench.sides(name, apps), shown, sealed)
        log.append({"runs": n, "apps run": len(some), **{k: len(c[k]) for k in ("worse", "open", "better", "perhaps better")}}); bench.say(name, log[-1])
        of = lambda *k: {a for x in k for a, _ in c[x]}; left = sorted(of("open") | (of("perhaps better") if n < 8 else set()) | (of("worse", "better") - beside))  # what is sure needs one round side by side, what is in doubt as many as there are; a gain that stays small isn't run after
        if not left or n >= MOST: c["rounds"] = log; return c
        more = next((x for x in (5, 8, 12, 16) if n < x < MOST), MOST); there.update({a: c["runs"][a][0] + (more - n + 1) // 2 for a in left}); beside |= set(left); n, some = more, left


class Bench:
    """Where the runs come from: the foreman. The selftest has another one"""
    def run(self, wanted, first): foreman.wait([((v, apps, n), {"first": first}) for v, apps, n in wanted])
    def sides(self, version, apps):
        there = [t for t in foreman.tags(version) if (foreman.RESULTS / t).exists()]; out = []
        for t in there:
            if some := {a: evidence.facts(t, a) for a in apps if foreman.done(t, a)}: out.append(some)
        return out
    def say(self, name, line): print(time.strftime("%T"), name, line, flush=True)


def used(version, app):
    """Every Objective-C method that an app used in any of its runs on a version (the witness's companion writes them down), or None"""
    import lzma
    out = set()
    for t in foreman.tags(version):
        if (f := foreman.RESULTS / t / f"{app}.used.xz").exists(): out |= set(lzma.decompress(f.read_bytes()).decode("utf-8", "replace").split("\n"))
    return out or None


def reaches(what, base, app):
    """Can this change matter in this app? False only if all of it are methods, and no object of this app ever got a message of such a name. (+load and +initialize are called by nobody's message)"""
    if what["else"] or not what["methods"] or any(m.endswith((" load]", " initialize]")) for m in what["methods"]): return True
    u = used(base, app); return u is None or bool({m.split(" ", 1)[1].rstrip("]") for m in what["methods"]} & {x.split(" ", 1)[1] for x in u if " " in x})


CONTROLS = 6


def reach(what, base, apps, name=""):
    """(apps in which the change can matter, a few in which it can't). The second ones are run as well: if one of them gets worse, it is the reading of the reach that is wrong, or luck"""
    import hashlib
    near = [a for a in apps if any(reaches(w, base, a) for w in what.values())]; far = sorted(set(apps) - set(near), key=lambda a: hashlib.sha256(f"{name} {a}".encode()).hexdigest()); return near, far[:CONTROLS]


def measure(name, base, cases=()):
    what = since(name, base); s = unseen.sets(); hide = {c["program"]: c["hidden"] for c in cases if "program" in c}; shown = [c["app"] for c in cases if "program" not in c]; rec = {"name": name, "against": base, "repairs": list(what), "began": time.strftime("%F %T")}; to = TRIALS / name
    def end(verdict, why, **more): rec.update(verdict=verdict, why=why, ended=time.strftime("%F %T"), **more); (to / f"against-{base}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False)); print(json.dumps({k: rec[k] for k in ("name", "verdict", "why")}, ensure_ascii=False)[:1500], flush=True); return rec
    if shown: foreman.ask(name, shown, 3, first=0)
    q = programs(name, base, hide); won = dict(collections.Counter(p for p, _ in q["better"])); rec["answers"] = {"won": won, "worse": q["worse"][:200], "open": q["open"][:50], "say something else": q["say something else"]}
    if q["worse"]: return end("harmful", [f"loses answers that were macOS's: {dict(collections.Counter(p for p, _ in q['worse']))}"])
    everyone = sorted({*s["shown"], *s["known"], *shown}); near, far = reach(what, base, everyone, name); near = sorted({*near, *shown}); rec["reach"] = f"it can matter in {len(near)} of {len(everyone)} apps; {len(far)} of the others are run as a control"; print(rec["reach"], flush=True)
    c = settle(name, base, near + [a for a in far if a not in near], shown, begin=5 if len(near) <= 25 else 3); rec["apps"] = {k: x for k, x in c.items() if k not in ("held", "never right", "runs", "doubt")}; rec["apps"]["doubt"] = [[a, f, round(p, 3)] for (a, f), p in sorted(c["doubt"].items(), key=lambda x: -x[1])]; rec["apps"]["held"], rec["apps"]["never right"] = len(c["held"]), len(c["never right"])
    if odd := sorted({a for a, _ in c["worse"]} & set(far)): rec["controls that got worse"] = odd
    rec["cases"] = {}
    for one in cases:
        program = one.get("program"); verdict, reasons = evidence.judge(c, None if program else one["app"], one.get("cause"), answers={k: n for k, n in won.items() if k == program}); rec["cases"][one.get("turn") or one["app"]] = {"verdict": verdict, "why": reasons, "reaches": evidence.level(c, won, program)}
    whole = evidence.whole(c); return end(whole[0], [f"{len(c['worse'])} worse, {len(c['open'])} open, {len(c['better'])} better, {len(c['perhaps better'])} perhaps better, {len(c['held'])} held, {len(c['never right'])} never right, {len(c['not measured'])} not measured", *whole[1]])


def stack(name, base, some):
    """SOME: [(case, patch)]. Together first; if the whole is harmful, the halves: which one it was is found in 2 log n builds, and the others aren't thrown away with it"""
    say = lambda *w: print(time.strftime("%T"), name, *w, flush=True); label = lambda c: c.get("turn") or c["app"]; left = {}
    def attempt(tag, few):
        if why := make(tag, base, [str(p) for _, p in few]): return {"verdict": "doesn't build", "why": why}
        return measure(tag, base, [c for c, _ in few])
    def good(tag, few):
        r = attempt(tag, few); say(tag, r["verdict"], [label(c) for c, _ in few])
        if r["verdict"] in ("harmless", "open"): return few
        if len(few) == 1: left[label(few[0][0])] = {"verdict": r["verdict"], "why": r["why"]}; return []
        k = len(few) // 2; return good(tag + "a", few[:k]) + good(tag + "b", few[k:])
    kept = good(name, some); tag = name
    if left and kept and len(kept) > 1: tag = f"{name}-kept"; r = attempt(tag, kept); say(tag, r["verdict"])  # what was harmless in halves needn't be harmless together
    elif left and kept: tag = next(d.name for d in TRIALS.glob(f"{name}*") if (d / "version.json").exists() and [str(patch(p)) for _, p in kept] == about(d.name)["patches"])
    (TRIALS / name / "stack.json").write_text(json.dumps({"kept": [label(c) for c, _ in kept], "thrown out": left, "version": tag if kept else None}, indent=1, ensure_ascii=False)); say("kept", [label(c) for c, _ in kept], "as", tag if kept else None); return kept, tag


def sealed(name, base):
    """Numbers only: no names, no causes, so that these apps stay unknown to whoever makes repairs"""
    s = unseen.sets()["sealed"]; c = settle(name, base, s, sealed=s, first=6); out = {k: len(c[k]) for k in ("better", "perhaps better", "worse", "open", "held", "never right", "not measured")}; out["apps with something better"] = len({a for a, _ in c["better"]}); out["apps with something worse"] = len({a for a, _ in c["worse"]}); out["apps never measured"] = len(c["why not measured"])
    (TRIALS / name / f"sealed-{base}.json").write_text(json.dumps({**out, "rounds": c["rounds"]}, indent=1)); print(json.dumps(out)); return out


# ---- is the way to a verdict to be trusted? ----
class MadeUp:
    """Apps whose facts come right as often as they are told to. As in the base of 26 December: of 1,210 functions 589 always right, 599 never, 22 come and go; and now and then a run of an app goes wrong altogether"""
    def __init__(self, rnd, hurt=0, to=0.0, apps=76, before=8):
        self.rnd, self.runs, self.calls = rnd, collections.defaultdict(dict), 0; self.p = {}
        for i in range(1210): self.p[f"app{rnd.randrange(apps)}", f"f{i}"] = 1.0 if i < 589 else 0.0 if i < 1188 else rnd.uniform(.05, .95)
        self.q = dict(self.p); self.hurt = rnd.sample([k for k, p in self.p.items() if p == 1.0], hurt)
        for k in self.hurt: self.q[k] = to
        self.run([("base", sorted({a for a, _ in self.p}), before)], 0); self.calls = 0  # the base has run for a while when a repair comes
    def run(self, wanted, first):
        for v, apps, n in wanted:
            p = self.p if v == "base" else self.q
            for i in range(n):
                for a in apps:
                    if a in self.runs[v].setdefault(i, {}): continue
                    self.calls += 1; broken = self.rnd.random() < .004  # the lab itself: one run of 250
                    self.runs[v][i][a] = {"facts": {f: "same" if self.rnd.random() < p[a, f] and not broken else "nothing" for b, f in self.names(a)}, "left out": {}, "causes": []}
    def names(self, app):
        if not hasattr(self, "of"): self.of = collections.defaultdict(list); [self.of[a].append((a, f)) for a, f in self.p]
        return self.of[app]
    def sides(self, version, apps): return [r for r in self.runs[version].values()]
    def say(self, *w): pass


def selftest(times=40):
    import random
    wrong = 0
    for what, hurt, to, want, named in (("the same Darling twice", 0, 0, "harmless", 0), ("one function broken for good", 1, 0.0, "harmful", 1), ("one function works in a third of the runs", 1, .33, None, .9), ("one function works in two thirds of the runs", 1, .67, None, .45), ("four functions work in two thirds of the runs", 4, .67, None, .8)):
        got, seen, cost = collections.Counter(), 0, 0
        for i in range(times):
            b = MadeUp(random.Random(f"{what} {i}"), hurt, to); c = settle("new", "base", sorted({a for a, _ in b.p}), bench=b); got[evidence.whole(c)[0]] += 1; seen += bool({*c["worse"], *c["open"]} & set(b.hurt)); cost += b.calls
        ok = (want is None or got[want] >= .9 * times) and seen >= named * times and (hurt or not got["harmful"]); wrong += not ok; print("ok   " if ok else "WRONG", f"{what}: {dict(got)}" + (f"; the damage is among what was named worse or open in {seen} of {times}" if hurt else "") + f"; {cost / times:.0f} runs of one app each")
    return wrong


if __name__ == "__main__":
    a = sys.argv[1:]; case = lambda f: {"turn": Path(f).resolve().parent.name if Path(f).name == "case.json" else None, **json.loads(Path(f).read_text())}
    if a[:1] == ["begin"] and len(a) == 3: begin(*a[1:])
    elif a[:1] == ["build"] and len(a) > 3: why = build(a[1], a[2], a[3:]); print(why or "built"); sys.exit(bool(why))
    elif a[:1] == ["forget"] and len(a) == 4: why = forget(*a[1:]); print(why or "built"); sys.exit(bool(why))
    elif a[:1] == ["measure"] and len(a) > 2: measure(a[1], a[2], [case(c) for c in a[3:]])
    elif a[:1] == ["stack"] and len(a) > 3: stack(a[1], a[2], [(case(x.split("=", 1)[0]), patch(x.split("=", 1)[1])) for x in a[3:]])
    elif a[:1] == ["sealed"] and len(a) == 3: sealed(*a[1:])
    elif a == ["selftest"]: sys.exit(bool(selftest()))
    else: sys.exit(__doc__)
