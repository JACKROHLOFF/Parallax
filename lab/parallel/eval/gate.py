#!/usr/bin/env python3
"""gate PATCH...: may this change go in? Puts the patches on a private copy of the base, compiles, asks macOS's recorded calls and Darling's own test programs, and prints ONE line of JSON (README.md names every field). Nothing outside its own
folder is touched; any number can run at once. Exit code: 0 pass, 3 read (a reader has to look: see flags), 4 nothing (does no harm, helps nowhere that is measured), 1 reject, 2 the gate itself failed.

  gate base                    once per machine and after each merge: freezes $TREE and $WORK (bare/new.sh made them) as the base and measures it; about 6 minutes
  gate check                   can this base be trusted? asks a known-bad change and a harmless one (gate base does it itself)
  gate measure --sessions      the factory's sessions alone, if calls and tests are measured already;   gate sessions  which functions run in them
  gate programs                after gate base --measured: compiles and runs every test program once here and keeps them (about 8 minutes; without it each gate compiles its tests anew)
  gate PATCH...                quick: only the calls and test programs that the change can reach
  gate --full PATCH...         everything, with the sealed part: before a merge
  gate --reverse PATCH...      for a change that is in the base already: takes it out and says what it brought (won) and what it cost (lost)
  gate --dir FOLDER            the patches of a folder in their order;   --diff TREE  what a changed tree has beyond the base
  --calls-only, --classes A,B, --tests WORD,WORD, --folder DIR (test programs that lie elsewhere, asked on both sides), --keep, --say (a few words for people on stderr), --base FOLDER ($GATE_BASE, ~/gate-base)"""
import argparse, atexit, collections, ctypes, fcntl, functools, glob, hashlib, json, os, pickle, re, shutil, signal, subprocess, sys, tempfile, threading, time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

T0 = time.time(); sys.dont_write_bytecode = True; EVAL = Path(__file__).resolve().parent; BARE = EVAL.parent / "bare"; sys.path[:0] = [str(EVAL), str(BARE)]; from reach import TESTS, Reach
SLOW = json.loads((EVAL / "slow.json").read_text()) if (EVAL / "slow.json").exists() else {}   # calls and sessions that ended or never ended the last time: only a hint, so that the first measurement of a new base needn't wait for each in turn
NPROC = os.cpu_count(); SLOTS = int(os.environ.get("GATE_SLOTS", NPROC * 2)); HOME = "/Users/bare"
libc = ctypes.CDLL(None, use_errno=True)


class Gone(Exception): pass


def mount(kind, source, at, flags=0, data=""):
    if libc.mount(source.encode(), at.encode(), kind.encode() if kind else None, flags, data.encode() or None): raise OSError(ctypes.get_errno(), f"mount {kind or 'bind'} {source} at {at}: {os.strerror(ctypes.get_errno())}")


# ---- one computer, many gates: a program of the guest only starts when one of the slots is free

class Slot:
    def __init__(self, base): self.files = [f"{base}/slots/{i}" for i in range(SLOTS)]
    def __enter__(self):
        while True:
            for f in self.files:
                fd = os.open(f, os.O_RDWR | os.O_CREAT, 0o666)
                try: fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB); return Held(fd)
                except BlockingIOError: os.close(fd)
            time.sleep(0.02)
    def __exit__(self, *a): pass


class Held:
    def __init__(self, fd): self.fd = fd
    def free(self): os.close(self.fd)


def sh(command, **k): return subprocess.run(command, capture_output=True, text=True, errors="replace", **k)


# ---- the base

class Base:
    def __init__(self, folder): self.at = Path(folder); self.meta = json.loads((self.at / "base.json").read_text()); self.tree, self.work = self.meta["TREE"], self.meta["WORK"]
    @functools.cached_property
    def facts(self): return pickle.loads((self.at / "facts.pickle").read_bytes())
    @functools.cached_property
    def measured(self): return pickle.loads((self.at / "measured.pickle").read_bytes())


def tree_id(tree):
    """What the tree holds, whoever unpacked it."""
    h = hashlib.sha256()
    for a in (["ls-files", "-s"], ["diff", "HEAD"]): h.update(subprocess.run(["git", "-C", tree, *a], capture_output=True).stdout)
    return h.hexdigest()[:12]


def fingerprint(tree):
    h = hashlib.sha256(); h.update(sh(["git", "-C", tree, "rev-parse", "HEAD"]).stdout.encode()); h.update(subprocess.run(["git", "-C", tree, "diff", "HEAD"], capture_output=True).stdout)
    for x in sorted(sh(["git", "-C", tree, "ls-files", "-o", "--exclude-standard"]).stdout.split("\n")):
        if x and os.path.isfile(f"{tree}/{x}"): h.update(x.encode()); h.update(Path(tree, x).read_bytes())
    for f in sorted(BARE.glob("*")):
        if f.suffix in (".py", ".cpp", ".c", ".h", ".m", ".sh"): h.update(f.read_bytes())
    return h.hexdigest()[:12]


METHOD = re.compile(r"^(?:\S+?\.o): *\S+ [tT] ([-+])\[(\w+)(?:\((\w*)\))? (\S+)\]$")


def methods_in(objects):
    """object -> {(class, category, sign+selector)}"""
    out = {o: set() for o in objects}; objects = list(objects)
    for i in range(0, len(objects), 400):
        for l in subprocess.run(["llvm-nm", "-A", "--defined-only", "--no-sort", *objects[i:i + 400]], capture_output=True, text=True, errors="replace").stdout.splitlines():
            if m := METHOD.match(l): out[l.split(": ", 1)[0]].add((m[2], m[3] or "", m[1] + m[4]))
    return out


def twice(objects):
    """Methods that are written twice, as bare/twice.py counts them."""
    found = collections.defaultdict(set)
    for o, ms in objects.items():
        lib, f = o.split("/obj/", 1)[1].split("/", 1)
        for cls, cat, sel in ms: found[cls, sel].add((cat, f))
    return {k for k, at in found.items() if len(at) > 1 and k[1] not in ("+load", "+initialize") and not ("" in {c for c, _ in at} and len({c for c, _ in at}) < 2)}


def deps(work, tree):
    """source or header in the tree -> the objects made from it"""
    out = collections.defaultdict(set); root = os.path.realpath(tree); real = functools.lru_cache(None)(lambda x: os.path.relpath(os.path.realpath(x), root))
    for d in glob.glob(f"{work}/obj/*/*.o.d"):
        for x in open(d).read().replace("\\\n", " ").split()[1:]:
            if x.startswith(tree + "/"): out[real(x)].add(d[:-2])
    return dict(out)


def build_facts(tree, work):
    """What every run would otherwise read again: which object holds what, and each recorded call with its part."""
    os.environ.update(TREE=tree, WORK=work); import imitation, lib; imitation.seen(); questions(work)   # (what macOS was ever seen to answer, and the factory's questions, lie beside the objects)
    objects = methods_in(sorted(glob.glob(f"{work}/obj/*/*.o"))); parents = {}
    for l in open(f"{work}/calls/survey.tsv"):
        r = l.rstrip("\n").split("\t")
        if r[0] == "C": parents[r[2]] = r[3]
    table = {}
    for g in ("foundation", "appkit"):
        shown = lib.shown(g); table[g] = {n: (c.cls, c.sign + c.selector, lib.part(c), c.odd, c.fine, c.mac, c.mac is not None and c.mac not in shown[c.method], c.receiver, c.arguments) for n, c in lib.calls(g).items()}
    return {"objects": objects, "twice": twice(objects), "deps": lib.Deps(deps(work, tree)), "parents": parents, "calls": table, "clean": [(p.pattern, p.flags, w) for p, w in lib.against("foundation")["OUTSIDE"]]}


# ---- asking

class Place:
    """Runs programs of the guest: view "new" is the changed tree, "base" the frozen one, both under the paths they were built with. Each program has the guest's disk for itself, as it was."""
    def __init__(self, base, run): self.base, self.run = base, run; self.tmp = f"{run}/tmp"; os.makedirs(self.tmp, exist_ok=True); self.count = 0
    def command(self, view, program, *arguments):
        self.count += 1; d = f"{self.tmp}/{os.getpid()}-{self.count}-{time.monotonic_ns()}"; b, w, t = self.base.at, self.base.work, self.base.tree
        script = f"mkdir -p {d}/u {d}/w && " + (f"mount --bind {b}/tree {t} && mount --bind {b}/work {w} && " if view == "base" else f"mount --bind {b}/tree {t} && mount --bind {b}/work/obj {w}/obj && " if view == "base objects" else "") + f"mount -t overlay overlay -o lowerdir={w}/root,upperdir={d}/u,workdir={d}/w {w}/root && exec \"$@\""
        return ["unshare", "-m", "sh", "-c", script, "sh", program, *map(str, arguments)], d
    def start(self, view, program, *arguments, **k):
        command, d = self.command(view, program, *arguments); job = subprocess.Popen(command, stdin=subprocess.DEVNULL, start_new_session=True, **k); job.disk = d; return job
    def done(self, job):
        try: os.killpg(job.pid, signal.SIGKILL)
        except ProcessLookupError: pass
        job.wait(); subprocess.run(["rm", "-rf", job.disk])


def pieces(table, only, ends):
    """Which calls share a process: those of one class that also shared one on macOS (on_mac.sh: 24 equal pieces, a new process after each call that ended one), cut again where the base's program ends anyway. So an answer that follows
    from an earlier call has the same past here as there, and the pieces are the same in every run, however many calls are asked and whatever a change repairs."""
    by = collections.OrderedDict(); step = (len(table) + 23) // 24
    for n, c in table.items():
        if only is None or c[0] in only: by.setdefault((c[0], n // step), []).append(n)
    out = []
    for ids in by.values():
        now = []
        for n in ids:
            now.append(n)
            if n in ends or (table[n][5] if table[n][5] is not None else "ends").startswith(("ends", "no end")): out.append((now[0], n + 1)); now = []
        if now: out.append((now[0], now[-1] + 1))
    return out


SHAKER = threading.Lock()


def shaker():
    with SHAKER: return made_shaker()   # (two threads ask for it at once, the first time on a computer)


@functools.lru_cache(None)
def made_shaker():
    source = EVAL / "shake.c"; out = os.path.expanduser(f"~/.cache/gate/shake-{hashlib.sha256(source.read_bytes()).hexdigest()[:12]}.so")
    if not os.path.exists(out): os.makedirs(os.path.dirname(out), exist_ok=True); subprocess.run(["cc", "-O2", "-shared", "-fPIC", source, "-o", f"{out}.{os.getpid()}"], check=True); os.rename(f"{out}.{os.getpid()}", out)
    return out


def shaken(view):
    """"new shaken", "base shaken": the same program on a heap where nothing lies by accident (shake.c): an answer that is read from memory which the program never wrote, or beyond its own block, changes with it."""
    view, _, how = view.partition(" shaken"); return view, ({"LD_PRELOAD": shaker(), "SHAKE": how.strip() or "64"} if _ else {})


def ask_piece(place, slots, view, group, span):
    at, end = span; found = {}; work = place.base.work; fails = 0; view, how = shaken(view)
    while at < end:
        with slots as held:
            job = place.start(view, f"{work}/root{HOME}/gate/{group}", f"{work}/calls/{group}.cases", at, end, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd="/", env={**os.environ, "HOME": HOME, "TZ": "UTC", **how})
            now, over = None, False
            for raw in job.stdout:
                l = raw.decode("utf-8", "replace").rstrip("\n")
                if l[:1] == "@" and l[1:].isdigit(): now = int(l[1:])
                elif l[:1] == "=" and "\t" in l:
                    n, said = l[1:].split("\t", 1)
                    if n.isdigit(): found[int(n)] = said; now = None
                elif l == "END": over = True
            code = job.wait(); place.done(job); held.free()
        if over and now is None: break
        if now is None:
            done = [n for n in found if at <= n < end]
            if not done:
                fails += 1
                if fails > 2: found.update({n: "doesn't start" for n in range(at, end)}); break
                continue
            at = max(done) + 1; continue
        sign = -code if code < 0 else code - 128 if code > 128 else None
        found[now] = "no end" if sign == signal.SIGALRM else f"ends ({signal.Signals(sign).name if sign and sign in set(signal.Signals) else code})"; at = now + 1
    return found


def ask(place, slots, view, group, only, table, ends, holding=None, after=()):
    """holding: only these calls count; each piece is asked up to the last of them (or to its end behind one of after), so that they have the same past as in the whole run"""
    spans = []
    for a, b in pieces(table, only, ends):
        if holding is not None:
            inside = [n for n in holding if a <= n < b]
            if not inside: continue
            if not any(a <= n < b for n in after): b = max(inside) + 1
        spans.append((a, b))
    with ThreadPoolExecutor(SLOTS) as pool: found = {k: v for some in pool.map(lambda s: ask_piece(place, slots, view, group, s), spans) for k, v in some.items()}
    return found


# ---- the factory's recordings: sessions of several steps about one object (factory/objc/learned; fresh and fresh2: histories drawn at random, which no rule was made from)

RECORDINGS = ("learned", "learned/fresh", "learned/fresh2")


def questions(work):
    """Written down once with the base: what is asked, and what macOS said, with the part of each session."""
    import lib; ask = lib.asker(); out = {}; os.makedirs(f"{work}/recorded", exist_ok=True)
    env = {**os.environ, "TREE": os.environ["TREE"], "WORK": work}; subprocess.run(["bash", str(BARE / "guest.sh"), str(lib.OBJC / "probe.m"), f"{work}/recorded/probe.o"], check=True, env=env)
    for f in ("Foundation", "AppKit"):
        for r in RECORDINGS:
            head, sessions = lib.sessions(f, r); name = f"{f}-{r.split('/')[-1]}"; ask.write(Path(f"{work}/recorded/{name}"), {**head, "load": []}, sessions)
            out[name] = {s["id"]: (s["c"], s["m"], s["q"], lib.session_part(f, s, r), s["said"], s.get("end")) for s in sessions}
    Path(f"{work}/recorded/sessions.pickle").write_bytes(pickle.dumps((out, ask.immutable())))


def ask_sessions(place, slots, view, name, span, trace=None):
    at, end = span; found = {}; work = place.base.work; silent = 0; view, how = shaken(view)
    while at < end:
        with slots as held:
            job = place.start(view, f"{work}/root{HOME}/gate/probe", f"{work}/recorded/{name}", at, end, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd="/", env={**os.environ, "HOME": HOME, "TZ": "UTC", **how, **({"BARE_TRACE": trace} if trace else {})}); now, over, killed = None, False, []
            beat = [time.monotonic()]; stop = threading.Event()
            def watch():
                while not stop.wait(2):
                    if time.monotonic() - beat[0] > 90: killed.append(1); os.killpg(job.pid, signal.SIGKILL); return
            threading.Thread(target=watch, daemon=True).start()
            for raw in job.stdout:
                beat[0] = time.monotonic(); l = raw.decode("utf-8", "replace").rstrip("\n")
                if l[:1] == "@" and l[1:].isdigit(): now = int(l[1:]); found[now] = {"said": []}
                elif l[:1] == "=" and "\t" in l and now is not None:
                    n, said = l[1:].split("\t", 1)
                    if n == str(now): now = None
                    elif n.startswith(f"{now}."):
                        try: found[now]["said"].append(json.loads(said))
                        except ValueError: found[now]["said"].append({"broken": said[:200]})
                elif l == "END": over = True
            code = job.wait(); stop.set(); place.done(job); held.free()
        if over: break
        if now is None:
            done = [n for n in found if at <= n < end]; silent += 1
            if not done and silent > 3: break
            if done: at = max(done) + 1; silent = 0
            continue
        sign = code - 128 if code > 128 else -code if code < 0 else None
        found[now]["end"] = "no end" if sign == signal.SIGALRM or killed else signal.Signals(sign).name if sign and sign in set(signal.Signals) else f"code {code}"; at = now + 1; silent = 0
    return found


class Recorded:
    def __init__(self, base, place, slots):
        import lib, world
        self.slow = {k: set(x) for k, x in {**SLOW.get("sessions", {}), **(base.measured.get("rec_ends", {}) if (base.at / "measured.pickle").exists() else {})}.items()}
        self.place, self.slots = place, slots; self.sessions, self.fixed = pickle.loads(Path(f"{base.at}/work/recorded/sessions.pickle").read_bytes()); self.differences = lib.asker().differences
        world.program(f"{HOME}/gate/probe", [f"{base.work}/recorded/probe.o"])
    def ask(self, view, name, only=None, holding=None, trace=None):
        """(session, step) -> right or wrong. holding: only the forties in which these sessions are"""
        ids = sorted(i for i, s in self.sessions[name].items() if only is None or s[0].split("+")[0] in only); every = sorted(self.sessions[name]); at = {i: k // 40 for k, i in enumerate(every)}; spans = collections.OrderedDict()   # the same forty beside each other in every run
        if holding is not None: want = {at[i] for i in holding}; ids = [i for i in ids if at[i] in want]
        for i in ids: spans.setdefault((at[i], self.sessions[name][i][0]) if only is not None else at[i], []).append(i)
        cut = []   # and cut behind each session that never ends on the base: what comes after it starts anew anyway, and needn't wait
        for ids_ in spans.values():
            now = []
            for i in ids_:
                now.append(i)
                if i in self.slow.get(name, ()): cut.append(now); now = []
            if now: cut.append(now)
        with ThreadPoolExecutor(SLOTS) as pool: got = {k: v for some in pool.map(lambda s: ask_sessions(self.place, self.slots, view, name, (s[0], s[-1] + 1), trace and f"{trace}/{name}@{at[s[0]]}"), cut) for k, v in some.items()}
        self.ended = {i for i, g in got.items() if g.get("end")}; out = {}
        for i in ids:
            said, end = self.sessions[name][i][4:6]; g = got.get(i, {"said": []})
            for k, x in enumerate(said):
                if x == {"varies": 1}: continue
                out[i, k] = not self.differences(x, g["said"][k] if k < len(g["said"]) else {"none": g.get("end", "answer")}, self.fixed)
            if end: out[i, -1] = g.get("end") == end
        return out


def trace_sessions(o, say):
    """Which functions run in which forty sessions: work/cover/sessions.pickle"""
    import array, reach
    base = Base(o.base); run = enter(base, o); place, slots = Place(base, run), Slot(base.at); os.environ.update(TREE=base.tree, WORK=base.work); programs(base.work, ("appkit",)); recorded = Recorded(base, place, slots); os.makedirs(f"{run}/trace"); users, start = collections.defaultdict(set), None; units = []
    for name in recorded.sessions:
        recorded.ask("new", name, trace=f"{run}/trace"); found = collections.defaultdict(set)
        for f in Path(run, "trace").iterdir():
            file, names, _runs = reach.one(str(f)); found[int(file.split("@")[1].split(".")[0])] |= set(names); f.unlink()
        for k, names in found.items(): start = set(names) if start is None else start & names; units.append((name, k)); [users[n].add(len(units) - 1) for n in names]
        say(name, "traced")
    out = pickle.dumps({"units": units, "users": {n: array.array("H", sorted(u)) for n, u in users.items() if n not in start}, "start": start}, 4)
    for at in (Path(base.at, "work"), Path(base.work)): (at / "cover").mkdir(exist_ok=True); (at / "cover/sessions.pickle").write_bytes(out)
    leave(run)


def cleaner(facts):
    rules = [(re.compile(p, f), w) for p, f, w in facts["clean"]]
    def clean(s):
        for p, w in rules: s = p.sub(w, s)
        return s
    return clean


def judge(table, clean, answers): return {n: table[n][4] or clean(a) == table[n][5] for n, a in answers.items() if n in table and table[n][5] is not None}


def programs(work, names):
    import world
    real = glob.glob; world.glob = type("G", (), {"glob": staticmethod(functools.lru_cache(None)(real))})
    for g in names: world.names = (world.BASE if g == "foundation" else world.APP).split(","); world.program(f"{HOME}/gate/{g}", [f"{work}/calls/{g}.o"])   # Foundation's calls run without AppKit, as they did on macOS
    world.names = world.APP.split(","); write, made, one = world.program, {}, threading.Lock()
    def program(path, objects, extra=(), inside={}):   # a test is started several times at once: its list is written once
        with one:
            if path not in made: made[path] = write(path, objects, extra, inside)
            return made[path]
    world.program = program
    return world


# ---- Darling's own test programs, with the words of bare/tests.py

class Tests:
    def __init__(self, base, place, slots):
        code = (BARE / "tests.py").read_text(); os.environ.setdefault("LIMIT", "10"); a = {"__file__": str(BARE / "tests.py"), "__name__": "tests"}; old, sys.argv = sys.argv, ["tests.py", "\0"]  # no program has this in its name
        head = code[:code.index("BUILT, EXTRA = 0, {}")]; exec(compile(head, "tests", "exec"), a); sys.argv = old; a["BUILT"] = 0
        self.a, self.place, self.slots, self.tree = a, place, slots, base.tree; self.view = "new"; a["run"] = self.run; self.locks, self.built, self.one_lock, self.owned, self.changed = collections.defaultdict(threading.Lock), set(), threading.Lock(), set(), set()
    def names(self): return sorted(f"{f}/{x}".replace(self.tree + "/src/", "") for f in self.a["folders"] if os.path.isdir(f) for x in os.listdir(f) if x.endswith((".m", ".c", ".mm")))
    def run(self, command, timeout, **k):
        k.pop("stdin", None); k = {x: v for x, v in k.items() if x in ("cwd", "env", "text", "errors")}
        view, w = self.view, self.place.base.work
        if view == "base" and (os.path.basename(command[0]) in self.changed or not os.path.exists(command[0].replace(w, f"{self.place.base.at}/work", 1))):   # a program that the base has never seen, or that the change wrote anew: the same one, on the base's libraries. So a test that asks for less wins nothing
            view = "base objects"; own = command[0] + "-base"; keep = [l for l in open(command[0] + ".list") if not l.startswith(w + "/obj/") or os.path.exists(l.strip().replace(w, f"{self.place.base.at}/work", 1))]
            command = [own]
            with self.one_lock:   # both ages ask for it at once: written once, or the second starts on half a list
                if own not in self.owned: open(own + ".list", "w").writelines(keep); open(own, "w").write(f"#!{w}/bare @{own}.list\n"); os.chmod(own, 0o755); self.owned.add(own)
        with self.slots as held:
            job = self.place.start(view, *command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **k)
            try: out, err = job.communicate(timeout=timeout)
            except subprocess.TimeoutExpired as e:
                self.place.done(job); raise subprocess.TimeoutExpired(command, timeout, *(x.encode() if isinstance(x, str) else x for x in (e.stdout, e.stderr))) from None
            finally: self.place.done(job); held.free()
        code = job.returncode
        if code in (126, 127) and view != "new": raise Gone(f"the base's own {os.path.basename(command[0])} doesn't start: {(err or '')[-200:]}")   # else its silence would look like a failure of the base, and hide what the change broke
        return subprocess.CompletedProcess(command, 128 - code if code > 128 else code, out, err)   # sh hands on 128 + signal
    def one(self, name, age):
        with self.locks[name]:   # the first of the two compiles it
            if name not in self.built: self.built.add(name); return self.really(name, age)
        return self.really(name, age)
    def really(self, name, age): p, r, said = self.a["one"](os.path.join(self.tree, "src", name), {"BARE_SDK": "10.14"} if age == "2018" else {}); return r, said
    def many(self, jobs):
        with ThreadPoolExecutor(SLOTS) as pool: return dict(zip(jobs, pool.map(lambda j: self.one(*j), jobs)))


def make_base(o):
    tree, work = os.path.realpath(os.environ.get("TREE", os.path.expanduser("~/darling-tree"))), os.path.realpath(os.environ.get("WORK", os.path.expanduser("~/bare-work"))); at = Path(o.base); new = Path(str(at) + ".new")
    if not Path(work, "bare").exists(): raise Gone(f"{work} isn't made yet: bare/new.sh first")
    env = {**os.environ, "TREE": tree, "WORK": work}; say = lambda *w: print(f"{time.time() - T0:4.0f} s", *w, file=sys.stderr, flush=True)
    failed = compile_all(tree, work); say(f"compiled; {len(failed)} files don't")
    for g in ("foundation", "appkit"):
        if not Path(work, "calls", f"{g}.o").exists(): subprocess.run([BARE / "calls.sh", g, "NSNull"], env={**env, "TOP": "0"}, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["rm", "-rf", new], check=True); os.makedirs(new / "slots"); os.environ.update(env); (new / "base.json").write_text(json.dumps({"TREE": tree, "WORK": work, "id": fingerprint(tree), "failed": sorted(failed)})); (new / "facts.pickle").write_bytes(pickle.dumps(build_facts(tree, work))); say("facts")
    subprocess.run(["cp", "-a", tree, new / "tree"], check=True); subprocess.run(["cp", "-a", work, new / "work"], check=True); say("copied")
    subprocess.run(["rm", "-rf", at], check=True); os.rename(new, at); take(o, say) if o.measured else measure_base(o, say)


def pack(o, file):
    """What was measured, for another computer with the same tree: gate base --measured FILE there saves the half hour."""
    base = Base(o.base); Path(base.at, "measured.json").write_text(json.dumps({"tree": tree_id(f"{base.at}/tree"), "id": base.meta["id"], "failed": base.meta["failed"]}))
    subprocess.run(["tar", "-C", base.at, "-cJf", file, "measured.json", "measured.pickle", "work/cover/index.pickle", "work/cover/users.bin", *[x for x in ("work/cover/sessions.pickle", *(f"work/tests/{f.name}" for f in sorted((base.at / "work/tests").glob("*.o")))) if (base.at / x).exists()]], check=True, env={**os.environ, "XZ_OPT": "-T0 -6"})


def take(o, say):
    import reach
    base = Base(o.base); subprocess.run(["tar", "-C", base.at, "--no-same-owner", "-xf", os.path.realpath(o.measured), "measured.json"], check=True); theirs, mine = json.loads(Path(base.at, "measured.json").read_text()), tree_id(f"{base.at}/tree")
    if theirs["tree"] != mine: raise Gone(f"{o.measured} was measured on another tree ({theirs['tree']}, here {mine}); gate measure does it here")
    if theirs["failed"] != base.meta["failed"]: say(f"careful: {len(theirs['failed'])} files didn't compile there, {len(base.meta['failed'])} here")
    subprocess.run(["tar", "-C", base.at, "--no-same-owner", "-xf", os.path.realpath(o.measured)], check=True); run = enter(base, o); os.environ.update(TREE=base.tree, WORK=base.work); programs(base.work, ("foundation", "appkit"))
    with ProcessPoolExecutor(4) as pool: marks = {p: (m, f) for p, m, f in pool.map(reach.mark, [str(p) for p in Path(base.work, "obj").glob("*/*.o")], chunksize=16)}
    [os.utime(f) for f in Path(base.at, "work/tests").glob("*.o")]   # (newer than the tree here, or every program is compiled again)
    Path(base.at, "work/cover/marks.pickle").write_bytes(pickle.dumps(marks, 4)); subprocess.run(["cp", "-a", f"{base.work}/root{HOME}/gate", f"{base.at}/work/root{HOME}/"], check=True)
    # a sample is asked here: the numbers are only as good here as they are the same
    place, slots, clean = Place(base, run), Slot(base.at), cleaner(base.facts); off = asked = 0
    for g, some in (("foundation", {"NSString", "NSDate", "NSNumberFormatter", "NSURL"}), ("appkit", {"NSButton", "NSColor", "NSTableView", "NSTextView"})):
        got = judge(base.facts["calls"][g], clean, ask(place, slots, "new", g, some, base.facts["calls"][g], base.measured["ends"][g])); asked += len(got); off += sum(ok != base.measured["calls"][g][n][-1] for n, ok in got.items())
    leave(run); say(f"measured elsewhere; asked again here: {asked - off} of {asked} answers the same")
    if off > asked / 200: raise Gone("this computer answers differently; gate measure does it here")


def measure_base(o, say):
    base = Base(o.base); run = enter(base, o); place, slots = Place(base, run), Slot(base.at); os.environ.update(TREE=base.tree, WORK=base.work); programs(base.work, ("foundation", "appkit"))
    subprocess.run(["cp", "-a", f"{base.work}/root{HOME}/gate", f"{base.at}/work/root{HOME}/"], check=True)   # (the base's own programs, for asking it again)
    clean, out = cleaner(base.facts), {"calls": {}, "ends": {}, "tests": {}, "said": {}, "recorded": {}, "runs": o.runs}
    if (base.at / "measured.pickle").exists(): out.update(base.measured)
    for g in ("foundation", "appkit"):
        if o.tests_only: continue
        table = base.facts["calls"][g]; ends, counts = set(out["ends"].get(g, ())) or set(SLOW.get("calls", {}).get(g, ())), []
        seen = collections.defaultdict(list)
        for k in range(o.runs):
            answers = ask(place, slots, "new", g, None, table, ends); ends = ends if k else {n for n, a in answers.items() if a == "no end" or a.startswith("ends")}   # what ended in the first run cuts all that follow
            for n, ok in judge(table, clean, answers).items(): seen[n].append(ok)
            out["calls"][g] = {n: tuple(v) for n, v in seen.items()}; counts.append(sum(ok[-1] for n, ok in seen.items() if not table[n][3])); say(g, f"run {k + 1}: {counts[-1]} of {sum(not table[n][3] for n in seen)} right")
        out["calls"][g] = {n: tuple(v) for n, v in seen.items()}; out["ends"][g] = ends; out["said"][g] = {n: clean(a) for n, a in answers.items()}
        os.environ["BARE_TRACE"] = f"{run}/trace/{g[0]}"; os.makedirs(f"{run}/trace", exist_ok=True); ask(place, slots, "new", g, None, table, ends); del os.environ["BARE_TRACE"]; say(g, "traced")
    if not o.tests_only: out["accident"] = accidents(place, slots, base, clean, out, say)
    (base.at / "measured.pickle").write_bytes(pickle.dumps(out))
    if not o.tests_only: import reach; say(reach.save(f"{run}/trace", base.work, {})); subprocess.run(["cp", "-a", f"{base.work}/cover", f"{base.at}/work/"], check=True); say("usable for calls (--calls-only)")
    if not o.calls_only:
        tests = Tests(base, place, slots); names = tests.names(); prepare_tests(tests, names)
        seen = collections.defaultdict(list)
        for k in range(o.test_runs):
            if not k and not o.tests_only: os.environ["BARE_TRACE"] = f"{run}/trace/t"
            else: os.environ.pop("BARE_TRACE", None)
            jobs = [(n, a) for n in names for a in ("today", "2018") if not seen.get((n, a)) or seen[n, a][0] not in ("skip", "needs")]
            for j, (r, said) in tests.many(jobs).items(): seen[j].append(r)
            say(f"tests run {k + 1}:", *(f"{a}: {sum(v[-1] == 'ok' for (n, x), v in seen.items() if x == a)} ok," for a in ("today", "2018")))
        os.environ.pop("BARE_TRACE", None); settle(tests, seen, say); out["tests"] = {k: tuple(v) for k, v in seen.items()}; (base.at / "measured.pickle").write_bytes(pickle.dumps(out))
        os.environ.pop("BARE_TRACE", None)
        if not o.tests_only: import reach; say(reach.save(f"{run}/trace", base.work, {re.sub(r"\W", "_", os.path.relpath(os.path.join(base.tree, "src", n), tests.a["folders"][0])): n for n in names})); subprocess.run(["cp", "-a", f"{base.work}/cover", f"{base.at}/work/"], check=True)
        for x in ("tests", f"root{HOME}/bin"): subprocess.run(["cp", "-a", f"{base.work}/{x}", os.path.dirname(f"{base.at}/work/{x}")], check=False)   # (ready for asking the base again)
    if not o.tests_only:
        recorded = Recorded(base, place, slots); out["recorded"] = {}
        for name in recorded.sessions: out["recorded"][name] = a = recorded.ask("new", name); out.setdefault("rec_ends", {})[name] = recorded.ended; say(f"{name}: {sum(a.values())} of {len(a)} right")
        (base.at / "measured.pickle").write_bytes(pickle.dumps(out))
    leave(run)


def measure_sessions(o, say):
    """The factory's sessions alone, on a base whose calls and tests are measured already."""
    base = Base(o.base); run = enter(base, o); os.environ.update(TREE=base.tree, WORK=base.work); programs(base.work, ("foundation", "appkit")); out = base.measured; recorded = Recorded(base, Place(base, run), Slot(base.at)); got, ends = {}, {}
    for name in recorded.sessions: got[name] = a = recorded.ask("new", name); ends[name] = recorded.ended; say(f"{name}: {sum(a.values())} of {len(a)} right")
    keep(base, recorded=got, rec_ends=ends); leave(run)


def keep(base, **parts):
    """Writes parts of what was measured; the rest stays as it is now, for two measurements may run side by side."""
    with open(base.at / "measured.lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX); at = base.at / "measured.pickle"; now = pickle.loads(at.read_bytes()); now.update(parts); (base.at / "measured.new").write_bytes(pickle.dumps(now)); os.rename(base.at / "measured.new", at)


def make_programs(o, say):
    """Compiles and runs every test program once on this base and keeps the programs: a base measured elsewhere has none, and each gate would compile hundreds anew. Says which tests answer otherwise here than where the base was measured, and adds this run to theirs."""
    base = Base(o.base); run = enter(base, o); os.environ.update(TREE=base.tree, WORK=base.work); programs(base.work, ("foundation", "appkit")); out = base.measured; tests = Tests(base, Place(base, run), Slot(base.at)); names = tests.names(); prepare_tests(tests, names); say("headers read")
    got = tests.many([(n, a) for n in names for a in ("today", "2018") if out["tests"].get((n, a), ("",))[0] not in ("skip", "needs")]); off = [j for j, (r, _) in got.items() if j in out["tests"] and r not in out["tests"][j]]
    for _ in range(2):   # asked again before it counts: a busy minute isn't a difference
        for j, (r, _s) in tests.many(off).items(): got[j] = (r, _s) if r not in out["tests"][j] else (out["tests"][j][-1], "")
        off = [j for j in off if got[j][0] not in out["tests"][j]]
    for j, (r, _) in got.items(): out["tests"][j] = (*out["tests"].get(j, ()), r)
    keep(base, tests=out["tests"]); os.makedirs(f"{base.at}/work/root{HOME}/bin", exist_ok=True)
    for x in ("tests", f"root{HOME}/bin"): subprocess.run(["cp", "-a", f"{base.work}/{x}", os.path.dirname(f"{base.at}/work/{x}")], check=True)
    leave(run); say(f"{len(got)} runs of {len(names)} programs; {len(off)} always answer otherwise here than where they were measured: {', '.join(sorted({n.split('/')[-1] + ' (' + got[n, a][0] + ')' for n, a in off})[:30])}")


def settle(tests, seen, say):
    """The first run was traced, and slower for it: what it says otherwise than the second is asked three times more, untraced, and the traced answer counts no longer."""
    odd = [j for j, v in seen.items() if len(set(v)) > 1]
    for _ in range(3):
        for j, (r, said) in tests.many(odd).items(): seen[j].append(r)
    for j in odd: del seen[j][0]
    say(f"{len(odd)} of the test programs said two things; {sum(len(set(seen[j])) > 1 for j in odd)} still do when nobody listens: {', '.join(sorted({n.split('/')[-1] for n, a in odd if len(set(seen[n, a])) > 1})[:12])}")


def settle_base(o, say):
    base = Base(o.base); run = enter(base, o); os.environ.update(TREE=base.tree, WORK=base.work); programs(base.work, ("foundation", "appkit")); out = base.measured; seen = {k: list(v) for k, v in out["tests"].items()}; tests = Tests(base, Place(base, run), Slot(base.at)); prepare_tests(tests, sorted({n for (n, _), v in seen.items() if len(set(v)) > 1})); settle(tests, seen, say)
    keep(base, tests={k: tuple(v) for k, v in seen.items()}); leave(run)


def accidents(place, slots, base, clean, out, say):
    """The answers that hang on what lies in the heap by accident: asked on two shaken heaps. {group: {call: (as it is, shaken, shaken)}}, those that differ between the two as well, or are right in one place and not in the other"""
    found = {}
    for g in ("foundation", "appkit"):
        table = base.facts["calls"][g]; got = [ask(place, slots, f"new shaken {b}", g, None, table, out["ends"][g]) for b in (64, 65)]; got = [{n: clean(a) for n, a in x.items()} for x in got]; plain = out["said"][g]; right = lambda n, a: table[n][4] or a == table[n][5]
        moving = {n for n in plain if len({plain[n], *(x.get(n) for x in got)}) > 1}; found[g] = {n: (plain[n], *(x.get(n) for x in got)) for n in sorted(moving)}
        say(g, f"on a shaken heap: {len(moving)} answers move (times and random names among them), {sum(right(n, plain[n]) and not all(right(n, x.get(n)) for x in got) for n in moving)} are right only by accident")
    return found


def check(o):
    """Can this base be trusted? A change that is known to break a test has to be refused (it is what a base without its own programs once let through), and one that only adds a comment has to be nothing."""
    base = Base(o.base); at = "src/external/foundation/src/NSNumberFormatter.m"; first = Path(base.at, "tree", at).read_text(errors="surrogateescape").split("\n")[0]; told = {}
    with tempfile.TemporaryDirectory() as d:
        Path(d, "comment.patch").write_text(f"--- a/{at}\n+++ b/{at}\n@@ -1,1 +1,1 @@\n-{first}\n+{first} // harmless\n", errors="surrogateescape")
        for p, want in ((EVAL / "known-bad/11-a-lost-test.patch", "reject"), (Path(d, "comment.patch"), "nothing")):
            v = json.loads(sh([str(EVAL / "gate"), "--base", str(o.base), str(p)], env={**os.environ, "GATE_WHO": "check"}).stdout or "{}"); told[p.stem] = v.get("verdict", "no answer"); good = told[p.stem] == want and (want != "reject" or any("test programs lost" in r for r in v["reasons"])) and not v.get("base_differs")
            if not good: raise Gone(f"this base can't be trusted: {p.name} should be {want} and is {told[p.stem]}: {v.get('reasons')} {v.get('base_differs')}")
    print(f"the base can be trusted: {told}", file=sys.stderr, flush=True)


def shake_base(o, say):
    base = Base(o.base); run = enter(base, o); os.environ.update(TREE=base.tree, WORK=base.work); programs(base.work, ("foundation", "appkit")); out = base.measured; out["accident"] = accidents(Place(base, run), Slot(base.at), base, cleaner(base.facts), out, say)
    (base.at / "measured.pickle").write_bytes(pickle.dumps(out)); leave(run)


def prepare_tests(tests, names):
    import world
    extra = {}
    for n in names: extra.update({x: None for x in world.more(open(os.path.join(tests.tree, "src", n), errors="replace").read())})
    if extra: subprocess.run([sys.executable, str(BARE / "cc.py"), *sum((world.LATER[x][1] for x in extra), [])], check=True, env={**os.environ, "SHOW": "0"}, capture_output=True)
    for arc in "01":
        h, pch = f"{os.environ['WORK']}/tests/all.h", f"{os.environ['WORK']}/tests/arc{arc}.pch"
        if not os.path.exists(pch): open(h, "w").write("#import <AppKit/AppKit.h>\n"); subprocess.run(["bash", str(BARE / "guest.sh"), h, pch, "-x", "objective-c-header", *(["-fobjc-arc"] if arc == "1" else [])], check=True)


# ---- the private copy

def enter(base, o):
    runs = base.at / "runs"; runs.mkdir(exist_ok=True)
    for old in runs.iterdir():   # what a killed gate left
        if not os.path.exists(f"/proc/{old.name.split('-')[0]}"): subprocess.run(["rm", "-rf", old])
    run = f"{runs}/{os.getpid()}-{time.monotonic_ns()}"
    for x in ("tree", "work"): os.makedirs(f"{run}/{x}/u"); os.makedirs(f"{run}/{x}/w")
    os.unshare(os.CLONE_NEWNS); mount("", "none", "/", 0x4000 | 0x40000)   # MS_REC | MS_PRIVATE: nobody else sees what follows
    for x, at in (("tree", base.tree), ("work", base.work)): os.makedirs(at, exist_ok=True); mount("overlay", "overlay", at, 0, f"lowerdir={base.at}/{x},upperdir={run}/{x}/u,workdir={run}/{x}/w")
    os.makedirs(f"{run}/tmp"); mount("tmpfs", "tmpfs", f"{run}/tmp", 0, "size=3g"); o.run = run; return run


def leave(run):
    for at in (run + "/tmp",): libc.umount2(at.encode(), 2)
    subprocess.run(["rm", "-rf", run])


def compile_all(tree, work, targets=()):
    r = subprocess.run([sys.executable, str(BARE / "cc.py"), *targets], capture_output=True, text=True, env={**os.environ, "TREE": tree, "WORK": work, "SHOW": "400", "PYTHONPATH": str(BARE)})
    if "files," not in r.stderr: raise Gone("cc.py: " + r.stderr[-300:])
    return {l.split()[0]: l.strip()[:300] for l in r.stderr.splitlines() if l.startswith("   ")}


# ---- the verdict

ROOTS = ("", "src/external/cocotron/", "src/external/foundation/", "src/external/corefoundation/", "src/external/cfnetwork/", "src/external/metal/deps/mslc/", "src/external/OpenSwiftUI/", "src/")


def rooted(patch, tree, folder):
    """The same patch with paths from the top of the tree: some lanes write theirs from the folder of one library."""
    text = Path(patch).read_text(errors="surrogateescape"); first = [x for x in re.findall(r"(?m)^--- (?:a/)?([^\t\n]+)", text) if x != "/dev/null"]; root = next((r for r in ROOTS if first and os.path.exists(f"{tree}/{r}{first[0]}")), "")
    if not root: return patch
    text = re.sub(r"(?m)^(--- |\+\+\+ )(?!/dev/null)([ab]/)?", lambda m: m[1] + (m[2] or ("a/" if m[1] == "--- " else "b/")) + root, text); text = re.sub(r"(?m)^diff --git a/(\S+) b/(\S+)", lambda m: f"diff --git a/{root}{m[1]} b/{root}{m[2]}", text); text = re.sub(r"(?m)^(rename|copy) (from|to) ", lambda m: m[0] + root, text)
    out = f"{folder}/{os.path.basename(patch)}"; Path(out).write_text(text, errors="surrogateescape"); return out


def touched_by(patches):
    out = []
    for p in patches:
        for l in open(p, errors="surrogateescape"):
            if m := re.match(r"(?:\+\+\+ b/|--- a/|rename to |rename from )(.*?)\t?$", l.rstrip("\n")): out.append(m[1])
    return sorted(set(out))


def reach(facts, changed, added):
    """The classes whose answers a change of these objects can alter: those written in them and everything below; None: can't be said (a C file), so all."""
    names = {c for o in changed for c, _, _ in facts["objects"].get(o, set()) | added.get(o, set())}; plain = [o for o in changed if not (facts["objects"].get(o) or added.get(o))]
    below = collections.defaultdict(set)
    for c, p in facts["parents"].items(): below[p].add(c)
    todo, all_ = list(names), set(names)
    while todo:
        for c in below[todo.pop()]:
            if c not in all_: all_.add(c); todo.append(c)
    return names, all_, plain


def gate(o):
    base = Base(o.base); facts, measured = base.facts, base.measured; v = collections.OrderedDict(gate=1, base=base.meta["id"], mode=("full" if o.full else "quick") + (" reverse" if o.reverse else ""), patches=[], verdict="error", reasons=[]); run = enter(base, o); os.environ.update(TREE=base.tree, WORK=base.work)
    v["patches"] = [{"file": os.path.basename(p), "sha": hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]} for p in o.patches]; say = lambda *w: o.say and print(f"{time.time() - T0:5.1f} s", *w, file=sys.stderr, flush=True)
    def end(verdict, *why): v["verdict"] = verdict; v["reasons"] += why; v["seconds"] = round(time.time() - T0, 1); return v
    # applies
    o.patches = [rooted(p, base.tree, run) for p in o.patches]
    for p in reversed(o.patches) if o.reverse else o.patches:
        r = sh(["git", "apply", "--whitespace=nowarn", *(["-R"] if o.reverse else []), p], cwd=base.tree, env={**os.environ, "GIT_DIR": "/dev/null", "GIT_CEILING_DIRECTORIES": os.path.dirname(base.tree)})
        if r.returncode:   # as lanes.sh lays it: with moved context, if every part finds its place
            loose = ["patch", "-p1", "-F3", "-N", "-s", "--no-backup-if-mismatch", *(["-R"] if o.reverse else []), "-i", p]; t = sh([*loose, "--dry-run"], cwd=base.tree)
            if t.returncode and o.reverse: v["applies"] = False; v["evidence"] = "none"; return end("error", "can't be taken out by itself: later changes stand on it")
            if t.returncode: v["applies"] = False; v["evidence"] = "none"; return end("reject", f"doesn't apply: {os.path.basename(p)}: {r.stderr.strip().splitlines()[0][:200] if r.stderr.strip() else r.returncode}")
            sh(loose, cwd=base.tree); v["shifted"] = v.get("shifted", []) + [os.path.basename(p)]
    v["applies"] = True; touched = touched_by(o.patches); v["touched"] = len(touched); say("applied")
    # compiled
    index = json.load(open(f"{base.work}/index.json")); by_source = collections.defaultdict(set)
    for t, xs in index.items():
        for s, *_ in xs: by_source[os.path.relpath(s, base.tree)].add(t)
    objs = {x for f in touched for x in facts["deps"].get(f, ())}; targets = {x.split("/obj/")[1].split("/")[0] for x in objs}; new_files = [f for f in touched if f not in facts["deps"] and f in by_source]; targets |= {t for f in new_files for t in by_source[f]}
    before = {p: os.path.getmtime(p) for p in objs if os.path.exists(p)}
    failed = compile_all(base.tree, base.work, sorted(targets)) if targets else {}; fresh = {k: x for k, x in failed.items() if k not in base.meta["failed"]}
    changed = {p for t in targets for p in glob.glob(f"{base.work}/obj/{t}/*.o") if os.path.getmtime(p) > T0 - 1}
    unseen = [f for f in touched if f.endswith((".m", ".c", ".mm", ".cpp", ".h", ".inc", ".S")) and f not in facts["deps"] and f not in by_source and "/tests/" not in f]
    v["compiled"] = {"objects": len(changed), "failed": list(fresh.values()), "not_built_here": unseen}; say(f"{len(changed)} objects compiled")
    if fresh and o.reverse: v["evidence"] = "none"; return end("error", "can't be taken out by itself: without it other files don't compile")
    if fresh: v["evidence"] = "none"; return end("reject", f"{len(fresh)} files don't compile")
    if not changed and not any("/tests/" in f for f in touched): v["evidence"] = "none"; return end("nothing", "no object that runs here changes")
    v["evidence"] = "compiled"
    # methods written twice
    added = methods_in(changed) if changed else {}; now = {k: x for k, x in facts["objects"].items() if os.path.exists(k)}; now.update(added); two = sorted(f"{c} {s}" for c, s in twice(now) - facts["twice"]); v["twice"] = two
    # what the change can reach
    place, slots = Place(base, run), Slot(base.at); clean = cleaner(facts); programs(base.work, ("foundation", "appkit")); v["answers"] = {}; v["work_lost"], v["work_won"], v["unsteady"], v["base_differs"] = [], [], [], []; total = collections.Counter()
    reached = Reach(base.work); calls, after, near_tests, functions, came, wide, selectors = reached.of(changed); v["functions"] = len(functions) + len(came); everything = o.full or bool(wide); extra = set(filter(None, (o.classes or "").split(",")))
    if wide: v["wide"] = sorted(wide)[:6]
    say(f"{len(functions)} functions differ, {len(came)} methods came or went: {len(calls['foundation'])} + {len(calls['appkit'])} calls and {len(near_tests)} tests run through them", *(["WIDE", *sorted(wide)[:3]] if wide else []))

    def weigh(key, asked, known, first, again, tell, count):
        """asked: names; known: earlier answers of the base (right or not); again(names) -> [(view, answers)]. Fills count[part][won|lost|unsteady]."""
        suspect = [n for n in asked if first.get(n, False) not in known[n] or len(set(known[n])) > 1]
        if not suspect: return
        got = again(suspect)
        for n in suspect:
            a = [first.get(n, False)] + [x.get(n, False) for view, x in got if view[0] == "n"]; b = [x.get(n, False) for view, x in got if view[0] == "b"]
            if len(set(a + b)) == 1:   # the same as the base today
                if not any(b) and all(known[n]): v["base_differs"].append(n[0] if isinstance(n, tuple) and isinstance(n[0], str) else n)   # measured right, and now wrong without the change as well: said aloud, for a change could hide behind it
                continue
            what = "won" if all(a) and not any(b) else "lost" if a.count(False) >= 2 and all(b) and all(known[n]) or not any(a) and all(b) else "unsteady"
            if o.reverse: what = {"won": "lost", "lost": "won"}.get(what, what)   # what goes when the change is taken out is what it brought
            tell(n, what, count)

    # macOS's recorded calls
    gained, halves = [], []
    for g in ("foundation", "appkit"):
        table = facts["calls"][g]; known = measured["calls"][g]; ends = measured["ends"][g]
        hold = None if everything else {n for n in table if n in calls[g] or table[n][1][1:] in selectors or table[n][0] in extra}
        if hold is not None and not hold: continue
        put = lambda view, holding: judge(table, clean, ask(place, slots, view, g, None, table, ends, holding, after[g]))
        raw = ask(place, slots, "new", g, None, table, ends, hold, after[g]); first = judge(table, clean, raw); asked = [n for n in known if hold is None or n in hold]; count = {p: collections.Counter() for p in ("work", "near", "far", "sealed")}
        for n in asked: count[table[n][2]]["asked"] += not table[n][3]
        def again(suspect):
            with ThreadPoolExecutor(4) as four: return list(four.map(lambda view: (view, put(view, set(suspect))), ("new", "base", "new shaken", "base shaken")))   # what is right only while the heap lies as it does is neither won nor lost
        def tell(n, what, count):
            cls, sel, part, odd, fine, mac, new, receiver, arguments = table[n]
            if odd: count[part]["odd_" + what] += 1; return
            count[part][what] += 1
            if what == "won" and part == "near" and new: count[part]["won_new"] += 1
            if part != "sealed" or o.full: total[what] += 1; total["proof_" + what] += part != "work"
            if what == "won" and part == "work" and sel[0] == "-" and ":" not in sel: gained.append((g, cls, sel[1:], mac))
            if part == "work" and what in ("won", "lost", "unsteady"): v[{"won": "work_won", "lost": "work_lost", "unsteady": "unsteady"}[what]].append(f"{g} {n} {cls} {sel} #{receiver} {', '.join(x[:40] for x in arguments)}".strip())
        weigh(g, asked, known, first, again, tell, count); halves += half(g, table, clean, {**measured["said"].get(g, {}), **{n: clean(a) for n, a in raw.items()}}, [x for x in gained if x[0] == g]) if gained and not o.reverse else []
        if not o.full: count.pop("sealed")
        v["answers"][g] = {p: dict(c) for p, c in count.items() if c["asked"]}; say(g, v["answers"][g])
    # the factory's recordings
    if (o.full or o.sessions) and measured.get("recorded"):
        recorded = Recorded(base, place, slots); v["sessions"] = {}; names = {c for x in changed for c, _, _ in facts["objects"].get(x, set()) | added.get(x, set())}; store = Path(base.work, "cover/sessions.pickle"); forties = None
        if not everything and store.exists():
            traced = pickle.loads(store.read_bytes()); forties = collections.defaultdict(set)
            for n in functions | {n for n in traced["users"] if selectors and (m := re.search(r"\t[-+]\[\S+ (\S+)\]$", n)) and m[1] in selectors}:
                for u in traced["users"].get(n, ()): forties[traced["units"][u][0]].add(traced["units"][u][1])
        for name in recorded.sessions:
            hold = None
            if forties is not None:   # and those that send a message which came or went
                order = sorted(recorded.sessions[name]); hold = {i for k, i in enumerate(order) if k // 40 in forties.get(name, ()) or selectors and recorded.sessions[name][i][1].lstrip("+-") in selectors}
                if not hold: continue
            known = {k: (x,) for k, x in measured["recorded"][name].items()}; only = None if everything or hold is not None else names; first = recorded.ask("new", name, only, hold); asked = list(first); count = {p: collections.Counter() for p in ("work", "near", "far", "sealed")}
            for n in asked: count[recorded.sessions[name][n[0]][3]]["asked"] += 1
            def again(suspect):
                these = {n[0] for n in suspect}
                with ThreadPoolExecutor(4) as four: return list(four.map(lambda view: (view, recorded.ask(view, name, only, these)), ("new", "base", "new shaken", "base shaken")))
            def tell(n, what, count):
                part = recorded.sessions[name][n[0]][3]; count[part][what] += 1
                if part != "sealed" or o.full: total["sessions_" + what] += 1; total["sessions_proof_" + what] += part != "work"
            weigh(name, asked, known, first, again, tell, count)
            if not o.full: count.pop("sealed")
            v["sessions"][name] = {p: dict(c) for p, c in count.items() if c["asked"]}; say(name, v["sessions"][name])
    # test programs
    if not o.calls_only and measured["tests"]:
        tests = Tests(base, place, slots); all_ = tests.names(); known = measured["tests"]; mine = [f[4:] for f in touched if "/tests/" in f and f[4:] in all_]
        tests.changed = {re.sub(r"\W", "_", os.path.relpath(os.path.join(base.tree, "src", n), tests.a["folders"][0])) for n in mine}
        if o.folder: more = [str(x) for x in sorted(Path(os.path.realpath(o.folder)).glob("*")) if x.suffix in (".m", ".c", ".mm")]; all_ = all_ + more; mine += more
        if o.full: chosen = all_
        else:
            words = [w for w in (o.tests or "").split(",") if w]; look = re.compile(r"\b(" + "|".join(re.escape(x.split(":")[0]) for x in selectors if len(x.split(":")[0]) > 3) + r")\b") if any(len(x.split(":")[0]) > 3 for x in selectors) else None; close = collections.Counter()
            for f in functions:
                us = [u for u in reached.users(f) if u >= TESTS]
                for u in us: close[reached.tests[u]] += 1 / len(us)   # a test that few others share a function with is the nearest
            ranked = [n for n in all_ if n in near_tests or n in mine or any(w in n for w in words) or (n, "today") not in known or look and look.search(open(os.path.join(base.tree, "src", n), errors="replace").read())]
            ranked.sort(key=lambda n: (n not in mine, not any(w in n for w in words), -close[n], n)); chosen = ranked[:max(o.most, len(mine))]; v["tests_left"] = len(ranked) - len(chosen)
        prepare_tests(tests, chosen); jobs = [(n, a) for n in chosen for a in ("today", "2018") if known.get((n, a), ("",))[0] not in ("skip", "needs")]; first = {j: r[0] == "ok" for j, r in tests.many(jobs).items()}; v["tests"] = {a: {"asked": 0, "won": [], "lost": [], "unsteady": []} for a in ("today", "2018")}
        for n, a in jobs: v["tests"][a]["asked"] += 1
        fresh_ones = [j for j in jobs if j not in known and not os.path.isabs(j[0])]   # programs that came with the change: the base has never heard of them
        for j in fresh_ones: v["tests"][j[1]]["won" if first[j] else "lost" if j[1] == "today" else "unsteady"].append(j[0] + (" (new)" if first[j] else " (new, and fails)"))
        old = {j: tuple(x == "ok" for x in known[j]) if j in known else (None,) for j in jobs}
        def again(suspect):
            out = []
            for view in ("new", "base", "new", "base"): tests.view = view; out.append((view, {j: r[0] == "ok" for j, r in tests.many(suspect).items()}))
            tests.view = "new"; return out
        def tell(j, what, count): v["tests"][j[1]][what].append(j[0])
        weigh("tests", [j for j in jobs if j not in fresh_ones], old, first, again, tell, None)
        for a in ("today", "2018"): say("tests", a, {k: len(x) if isinstance(x, list) else x for k, x in v["tests"][a].items()})
    ran = any(c.get("asked") for g in v["answers"].values() for c in g.values()) or any(t["asked"] for t in v.get("tests", {}).values()); v["evidence"] = "light test" if ran and (functions or came) else "compiled"
    # what a reader has to see
    try:
        import imitation; v["flags"] = imitation.flags(o.patches, str(base.at / "tree") if o.reverse else base.tree, v)
    except ImportError: v["flags"] = None
    v["flags"] = (v["flags"] or []) + halves
    tests_lost = [f"{n} ({a})" for a, t in v.get("tests", {}).items() for n in t["lost"]]; tests_won = sum(len(t["won"]) for t in v.get("tests", {}).values()); v["total"] = dict(total)
    lost, won = total["lost"] + total["sessions_lost"], total["won"] + total["sessions_won"]
    if lost: v["reasons"].append(f"{lost} answers lost")
    if tests_lost: v["reasons"].append(f"{len(tests_lost)} test programs lost")
    if two: v["reasons"].append(f"{len(two)} methods written twice")
    only_tests = bool(touched) and all("/tests/" in f for f in touched); measure = [f for f in v["flags"] if f["kind"] == "measure"]
    out = end("reject") if v["reasons"] else end("read", "changes tests only: a reader has to say whether macOS's word carries it") if only_tests and measure else end("nothing", "nothing that is asked here runs through the change" if not ran else "no recorded answer and no test program tells the difference") if not won and not tests_won else end("read", f"{len(real)} flags") if (real := [f for f in v["flags"] if f["kind"] != "unwitnessed"]) else end("pass")
    # a quick run is complete when nothing was left out that the change can reach: every recorded call, every forty sessions and every test program that runs one of its functions
    left = [w for w, x in (("what it reaches can't be told from the functions", bool(wide) and not o.full), (f"{v.get('tests_left')} more test programs run through it", v.get("tests_left")), (f"{len(v['base_differs'])} answers or tests that the measured base had right are wrong on it now: measure it again", v["base_differs"]), ("test programs", o.calls_only or not measured["tests"]), ("the factory's sessions", not (o.full or o.sessions) or not measured.get("recorded"))) if x]
    v["complete"] = not left; v["not_asked"] = left
    note(base, out); return out


def half(g, table, clean, said, gained):
    """A value that is right now and still can't be set: macOS's setter changes it in the recording, ours doesn't. However it is written, the getter then repeats one state."""
    out = []; setters = collections.defaultdict(list)
    for n, c in table.items():
        if c[1].startswith("-set") and c[5] and c[5].startswith("void ") and c[2] == "work" and not c[3]: setters[c[0], c[1][4:-1]].append(n)
    for _, cls, name, mac in {(x[0], x[1], x[2], x[3]) for x in gained}:
        stems = {name, re.sub("^is", "", name)}; key = next((s[:1].upper() + s[1:] for s in stems if (cls, s[:1].upper() + s[1:]) in setters), None)
        if not key: continue
        tell = re.compile(rf"(?:^void |; )(?:is)?(?:{key}|{key[:1].lower() + key[1:]})=([^;]*)"); moved = [n for n in setters[cls, key] if tell.search(table[n][5])]; deaf = [n for n in moved if not tell.search(said.get(n) or "")]
        if moved and len(deaf) == len(moved): out.append({"kind": "half", "at": f"-[{cls} {name}]", "why": f"right in the recorded state ({mac[:60]}), but macOS's set{key}: changes it in {len(moved)} recorded calls and here it changes nothing"})
    return out


def note(base, v):
    """Every look leaves a line in the base's looks.jsonl, chained to the one before: whoever asks a hundred times and keeps the best has worked on the proof part, and held.py counts from here what holds for each hour."""
    line = {"at": int(time.time()), "who": os.environ.get("GATE_WHO", ""), "base": v["base"], "mode": v["mode"], "complete": v.get("complete", True), "patches": v["patches"], "verdict": v["verdict"], "reasons": v["reasons"], "total": v.get("total", {}), "tests": {a: {k: len(x) if isinstance(x, list) else x for k, x in t.items()} for a, t in v.get("tests", {}).items()}, "flags": len(v.get("flags") or []), "seconds": v["seconds"]}
    with open(base.at / "looks.jsonl", "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.seek(0); last = collections.deque(f, 1); line["after"] = hashlib.sha256(last[0].encode()).hexdigest()[:12] if last else ""; f.write(json.dumps(line) + "\n")


def main():
    p = argparse.ArgumentParser(prog="gate", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("patches", nargs="*"); p.add_argument("--full", action="store_true"); p.add_argument("--reverse", action="store_true"); p.add_argument("--dir"); p.add_argument("--diff"); p.add_argument("--classes"); p.add_argument("--tests"); p.add_argument("--folder"); p.add_argument("--sessions", action="store_true"); p.add_argument("--most", type=int, default=120); p.add_argument("--complete", action="store_true"); p.add_argument("--measured")
    p.add_argument("--calls-only", action="store_true"); p.add_argument("--tests-only", action="store_true"); p.add_argument("--keep", action="store_true"); p.add_argument("--say", action="store_true"); p.add_argument("--base", default=os.environ.get("GATE_BASE", os.path.expanduser("~/gate-base"))); p.add_argument("--runs", type=int, default=3); p.add_argument("--test-runs", type=int, default=2); o = p.parse_args(); o.run = None
    if o.complete: o.sessions = True; o.most = 1 << 30
    if o.patches == ["base"]:
        make_base(o)
        if not o.calls_only and o.test_runs: check(o)
        return 0
    if o.patches == ["programs"]: make_programs(o, lambda *w: print(f"{time.time() - T0:4.0f} s", *w, file=sys.stderr, flush=True)); return 0
    if o.patches == ["check"]: check(o); return 0
    if o.patches == ["sessions"]: trace_sessions(o, lambda *w: print(f"{time.time() - T0:4.0f} s", *w, file=sys.stderr, flush=True)); return 0
    if o.patches[:1] == ["pack"]: pack(o, os.path.realpath(o.patches[1])); return 0
    if o.patches == ["settle"]: settle_base(o, lambda *w: print(f"{time.time() - T0:4.0f} s", *w, file=sys.stderr, flush=True)); return 0
    if o.patches == ["shake"]: shake_base(o, lambda *w: print(f"{time.time() - T0:4.0f} s", *w, file=sys.stderr, flush=True)); return 0
    if o.patches == ["measure"]: (measure_sessions if o.sessions else measure_base)(o, lambda *w: print(f"{time.time() - T0:4.0f} s", *w, file=sys.stderr, flush=True)); return 0
    signal.signal(signal.SIGTERM, lambda *a: sys.exit(2)); code = 2; v = {}
    try:
        if o.dir: o.patches = sorted(glob.glob(o.dir + "/*.patch"))
        if o.diff:
            b = Base(o.base); f = tempfile.NamedTemporaryFile(suffix=".patch", delete=False); atexit.register(os.unlink, f.name)
            f.write(re.sub(rb"(?m)^(diff --git |--- |\+\+\+ )(.*)$", lambda m: m[0].replace(f"a{b.at}/tree/".encode(), b"a/").replace(f"b{os.path.realpath(o.diff)}/".encode(), b"b/").replace(f"a{os.path.realpath(o.diff)}/".encode(), b"a/").replace(f"b{b.at}/tree/".encode(), b"b/"), subprocess.run(["git", "diff", "--no-index", "--binary", f"{b.at}/tree/src", f"{os.path.realpath(o.diff)}/src"], capture_output=True).stdout)); f.close(); o.patches = [f.name]
        o.patches = [os.path.realpath(x) for x in o.patches]
        if not o.patches: raise Gone("no patch")
        v = gate(o); code = {"pass": 0, "read": 3, "nothing": 4, "reject": 1}.get(v["verdict"], 2)
    except (Gone, OSError, subprocess.SubprocessError, KeyError, ValueError) as e: v = {"gate": 1, "verdict": "error", "reasons": [f"{type(e).__name__}: {e}"[:400]], "seconds": round(time.time() - T0, 1)}; o.say and __import__("traceback").print_exc()
    finally:
        if o.run and not o.keep: leave(o.run)
    print(json.dumps(v)); return code


if __name__ == "__main__": sys.exit(main())
