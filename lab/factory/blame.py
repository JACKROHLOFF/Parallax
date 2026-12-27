"""blame.py: which of the methods that the factory wrote makes something fail? Finds it by itself, without building anything.

  blame.py TEST...          tests of Darling's own that pass without the factory and fail with it (names as in scratch/all-TAG.tsv: cocotron--appkit-popover-behavior)
  blame.py from TAG         all of them that `regress.sh TAG` found
  blame.py out              writes what the last run found into objc/out.tsv, which the factory leaves out from then on

First the recording is asked (suite/touched.c): all the tests run once more, each writes down every method that it uses. What the factory wrote and the test used is a handful, and the guilty one is nearly always the one
that the fewest passing tests use (touched.py). With those switched off the tests go further, and what they use then comes into question too. 24 of 25 tests were explained like this by the first suspect (24 December 2026).
Only what this doesn't explain is searched for (QUICK=1: is left):

How: a finished library names its methods in a table, and the runtime finds a method by that name. One letter cut off, and nobody calls it any more: Darling's own method, or the class above, answers again.
So a method can be switched off in a copy of the parts by adding 1 to one pointer, and "with which of 20,000 methods does it fail?" takes 15 runs of a few seconds, half of them each time. What it finds is
checked the other way round: with everything else on and only these off, the test passes; and each of them is needed for that.
If it fails with all of them off, it isn't a method: then whole libraries are taken back the same way.

What was written is told by comparing the tables of two builds, so it works between any two sets of parts:  PLAIN (parts-plain), PARTS (parts-dev).
JOBS: 6 sandboxes. Results also in scratch/blame.json. Run through cloud/as-lab.sh (but not "out")."""
import collections, json, os, re, shutil, struct, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = Path(os.environ.get("LAB", "/srv/lab")).resolve(); os.environ.setdefault("LAB", str(LAB)); os.environ.setdefault("S", str(LAB / "scratch"))
for p in (HERE.parent / "mac-suite/tools", HERE / "objc"): sys.path.insert(0, str(p))
import alltests, meta, touched

ARCH = os.environ.get("ARCHS", os.environ.get("ARCH", "arm64")).split()[0]
PLAIN, PARTS = (Path(os.environ.get(n) or LAB / d).resolve() for n, d in (("PLAIN", "parts-plain"), ("PARTS", "parts-dev")))
JOBS, MOST = int(os.environ.get("JOBS") or 6), 8
ROOT, WORK, OUT = "libexec/darling", LAB / "blame", HERE / "objc/out.tsv"
clock = time.time()


def say(*x): print(f"{time.time() - clock:5.0f} s", *x, flush=True)


# ---- what differs between the two builds

class Method:
    """One method, or the two of a property: one without the other would be a fault of our own making"""
    def __init__(self, library, cls, name): self.library, self.cls, self.name, self.places = library, cls, name, []
    def __str__(self): return " and ".join(f"{s}[{self.cls} {n}]" for s, n, _ in self.places)
    def switch(self, folder, off):
        path = folder / ROOT / self.library; path.chmod(0o755)
        with open(path, "r+b") as f:
            for _, _, at in self.places:
                f.seek(at); x = struct.unpack("<Q", f.read(8))[0]
                f.seek(at); f.write(struct.pack("<Q", x + (1 if off else -1)))


class Library:
    def __init__(self, name): self.library = name
    def __str__(self): return self.library
    def switch(self, folder, off):
        to, source = folder / ROOT / self.library, (PLAIN if off else PARTS) / ROOT / self.library
        to.unlink(missing_ok=True)
        if source.exists() or source.is_symlink(): to.parent.mkdir(parents=True, exist_ok=True); subprocess.run(["cp", "-a", "--reflink=auto", source, to], check=True)


def differing():
    """The libraries that differ, each after those of them that it needs"""
    files = {}
    for top in (PLAIN, PARTS):
        for at, _, names in os.walk(top / ROOT):
            for n in names:
                p = Path(at, n)
                if not p.is_symlink(): files.setdefault(str(p.relative_to(top / ROOT)), set()).add(top)
    some = [f for f, tops in files.items() if len(tops) == 1 or not same(PLAIN / ROOT / f, PARTS / ROOT / f)]
    some = [f for f in some if any(p.exists() and p.open("rb").read(4) in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe") for p in (PLAIN / ROOT / f, PARTS / ROOT / f))]
    needs = {f: needed(PARTS / ROOT / f) & set(some) - {f} for f in some}
    order, seen = [], set()
    def add(f, above=()):
        if f in seen or f in above: return
        for n in sorted(needs[f]): add(n, (*above, f))
        if f not in seen: seen.add(f); order.append(f)
    for f in sorted(some): add(f)
    return order


def same(a, b): return a.stat().st_size == b.stat().st_size and a.read_bytes() == b.read_bytes()


def needed(path):
    """What a library loads, as paths below the system's root"""
    if not path.exists(): return set()
    b, out = path.read_bytes(), set()
    if b[:4] == b"\xca\xfe\xba\xbe": n = struct.unpack(">5I", b[8:28]); b = b[n[2]:n[2] + n[3]]
    if b[:4] != b"\xcf\xfa\xed\xfe": return out
    q = 32
    for _ in range(struct.unpack("<I", b[16:20])[0]):
        cmd, size = struct.unpack("<II", b[q:q + 8])
        if cmd & 0x7fffffff in (0xc, 0x18, 0x1f, 0x23): at = q + struct.unpack("<I", b[q + 8:q + 12])[0]; out.add(b[at:b.index(b"\0", at)].decode().lstrip("/"))
        q += size
    return out


def methods(libraries):
    """Every method that is in PARTS and not in PLAIN; the first of two with the same name is ours, because the runtime takes that one"""
    out = []
    for lib in libraries:
        new, old = PARTS / ROOT / lib, PLAIN / ROOT / lib
        if not new.exists(): continue
        had = collections.Counter(x[:3] for x in meta.places(old, ARCH)) if old.exists() else collections.Counter()
        found = list(meta.places(new, ARCH)); count = collections.Counter(x[:3] for x in found); units, seen = {}, collections.Counter()
        for cls, sign, sel, at in found:
            key = cls, sign, sel; seen[key] += 1
            if seen[key] > count[key] - had[key]: continue
            base = re.sub(r"^set([A-Z].*):$", lambda m: m[1], sel); base = re.sub(r"^is(?=[A-Z])", "", base); base = base[:1].lower() + base[1:]
            units.setdefault((cls, sign, base), Method(lib, cls, base)).places.append((sign, sel, at))
        out += [units[k] for k in sorted(units)]
    return out


# ---- running

class Lane:
    """One sandbox with its own copy of the parts"""
    def __init__(self, n):
        self.folder, self.off = WORK / f"parts-{n}", set()
        shutil.rmtree(self.folder, ignore_errors=True); self.folder.parent.mkdir(exist_ok=True)
        subprocess.run(["cp", "-a", "--reflink=auto", PARTS, self.folder], check=True)
    def passes(self, test, off, record=False):
        """(does it pass with these switched off, what it said, the methods it used if they are wanted)"""
        off = set(off)
        for u in self.off - off: u.switch(self.folder, False)  # first everything back: a library that is taken back is another file
        for u in off - self.off: u.switch(self.folder, True)
        self.off = off; tag = f"blame-{self.folder.name}"
        got = test(self.folder, tag if record else "")
        if not record: return got[0] == "ok", got
        f = LAB / f"cache/touched/{tag}/{test.name}-{ARCH}.xz"; used = touched.read(f) if f.exists() else set(); f.unlink(missing_ok=True)
        return got[0] == "ok", got, used


class Test:
    """One of Darling's own tests, on the kind of screen on which it passes without the factory"""
    def __init__(self, name):
        self.name = name.removesuffix(f"-{ARCH}"); self.program = alltests.ALL / ARCH / self.name; self.screen = "2"
    def __call__(self, folder, record=""): return next(iter(alltests.rounds("blame", [self.program], self.screen, 1, MACLAB_PARTS=str(folder), TOUCHED=record).values()), ["NONE", "", "", "the sandbox ended before it"])
    def ready(self):
        """Passes without the factory?"""
        if not self.program.exists(): return "there is no such program (alltests.py builds them)"
        for self.screen in ("2", "1"):
            got = self(PLAIN)
            if got[0] == "ok": return ""
        return f"it fails without the factory too: {got[1]} {got[3][-200:]}"


# ---- searching

class Search:
    def __init__(self):
        self.lanes, self.free, self.lock, self.made, self.open = [], threading.Semaphore(JOBS), threading.Lock(), 0, 1
        self.libraries = differing(); self.methods = methods(self.libraries); self.known, self.runs = [], 0
        self.called, self.index = {f"{sign}{m.cls} {sel}": m for m in self.methods for sign, sel, _ in m.places}, touched.Index()
        say(f"{len(self.libraries)} libraries differ, {sum(len(m.places) for m in self.methods)} methods were written ({len(self.methods)} when the two of a property count as one)")
    def run(self, test, off, record=False):
        with self.free:
            with self.lock: lane = self.lanes.pop() if self.lanes else None; self.runs += 1; self.made += lane is None; n = self.made
            lane = lane or Lane(n)
            try: return lane.passes(test, off, record)
            finally:
                with self.lock: self.lanes.append(lane)

    def one(self, test, some, base):
        """Of some, in their order, the first with which it fails; it passes with all of them off and fails with all on. With sandboxes to spare it tries several places at once."""
        low, high = 0, len(some)  # with only some[:low] on it passes, with some[:high] it fails
        while high - low > 1:
            wide = min(max(1, JOBS // max(1, self.open)), high - low - 1)
            cuts = [low + (high - low) * (j + 1) // (wide + 1) for j in range(wide)]
            with ThreadPoolExecutor(wide) as pool: passed = list(pool.map(lambda k: self.run(test, base | set(some[k:]))[0], cuts))
            for k, ok in zip(cuts, passed):
                if not ok: high = k; break
                low = k
        return some[high - 1]

    def suspects(self, used):
        """What the factory wrote and the test used, first what the fewest passing tests use"""
        some = {}
        for x in used & self.called.keys(): some.setdefault(id(self.called[x]), (self.called[x], []))[1].append(self.index.passing(x))
        return [u for u, n in sorted(some.values(), key=lambda s: (min(s[1]), str(s[0])))]

    def together(self, tests):
        """{test: (guilty ones, what it said)} for those that the recording explains. All tests at once: each says what it used, the first suspect of each is switched off for all of them, and those that go on failing name
        their next one. A handful of rounds, whatever the number of tests"""
        lane, left, off, first, used, done = Lane("all"), {t.name: t for t in tests}, [], {}, {}, {}
        def go(names):
            """Runs these with what is switched off now; what each used is added to what it used before"""
            for u in lane.off - set(off): u.switch(lane.folder, False)
            for u in set(off) - lane.off: u.switch(lane.folder, True)
            lane.off = set(off); got = {}
            for screen in sorted({left[n].screen for n in names}):
                got |= alltests.rounds("blame-all", [left[n].program for n in names if left[n].screen == screen], screen, JOBS, MACLAB_PARTS=str(lane.folder), TOUCHED="blame-all")
            self.runs += 1; passed = set()
            for n in names:
                f = LAB / f"cache/touched/blame-all/{n}-{ARCH}.xz"
                if f.exists(): used.setdefault(n, set()).update(touched.read(f)); f.unlink()
                r = got.get(f"{n}-{ARCH}", ["NONE", "", "", "the sandbox ended before it"]); first.setdefault(n, r)
                if r[0] == "ok": passed.add(n)
            return passed
        fine = go(list(left))
        for n in fine: del left[n]  # it passes with everything the factory wrote
        for round_ in range(2 * MOST):
            asked = [n for n in left if n not in done]
            new = [next((u for u in self.suspects(used.get(n, set())) if u not in off), None) for n in asked]
            if not any(new): break
            off += [u for u in dict.fromkeys(new) if u is not None]
            passed = go([n for n, u in zip(asked, new) if u is not None])
            for n in passed: done[n] = [u for u in off if u in set(self.suspects(used[n]))]
            say(f"round {round_ + 1}: {len(off)} methods switched off, {len(done)} of {len(left)} tests explained")
        # of the methods that are off and that a test used: which does it need off? Each comes back once, for all the tests at once that could do without it
        every = list(off)
        for u in [u for u in every if any(len(done[n]) > 1 and u in done[n] for n in done)]:
            some = [n for n in done if len(done[n]) > 1 and u in done[n]]
            if not some: continue
            off[:] = [x for x in dict.fromkeys(x for n in some for x in done[n]) if x is not u]
            for n in go(some): done[n].remove(u)
        say(f"{len(done)} of {len(left)} tests explained, by {len({u for some in done.values() for u in some})} methods, in {self.runs} rounds")
        return {n: (done[n], first[n]) for n in done}, fine

    def solve(self, test):
        """(the methods or libraries that make it fail, what it said with them, a word if there is none)"""
        if why := test.ready(): return [], None, why
        ok, said = self.run(test, ())
        if ok: return [], None, "it passes with everything the factory wrote"
        guilty, everything = [], self.methods
        while True:
            off = set(guilty); known = [u for u in self.known if u not in off]
            if guilty and self.run(test, off)[0]: break
            if len(guilty) >= MOST: return guilty, said, f"more than {MOST} things make it fail"
            if known and self.run(test, off | set(known))[0]: some = known
            else:
                some = [u for u in everything if u not in off]
                if not self.run(test, off | set(some))[0]:
                    if everything is not self.methods: return guilty, said, "it fails with every library as it was"
                    everything = [Library(x) for x in self.libraries]; guilty = []; continue  # not a method: a library as a whole
            guilty.append(self.one(test, some, off))
            with self.lock: self.known += [guilty[-1]] if guilty[-1] not in self.known else []
        for u in list(guilty):  # each of them needed?
            if len(guilty) > 1 and self.run(test, set(guilty) - {u})[0]: guilty.remove(u)
        return guilty, said, ""


def source(unit):
    """What the factory wrote there, and why"""
    for f in sorted((LAB / "factory/objc").glob(f"*/src/{unit.cls}*.m")):
        if f.stem.split("+")[0] != unit.cls: continue
        report = json.loads((f.parent.parent / "report.json").read_text()) if (f.parent.parent / "report.json").exists() else {}
        x, lines = f.read_text().split("\n"), []
        kinds = report.get("methods", {}).get(unit.cls, {})
        for sign, sel, _ in unit.places:
            first = sel.split(":")[0]
            for n, l in enumerate(x):
                if re.match(re.escape(sign) + r" ?\([^)]*\) ?" + re.escape(first) + r"\b", l) and [w for w in re.findall(r"(\w+):", l)] == sel.split(":")[:-1]:
                    end = next((m for m in range(n, len(x)) if x[m] == "}"), n); lines += [*x[max(0, n - 1) if x[n - 1].startswith("//") else n:end + 1]]; break
            if k := kinds.get(sign + sel): lines.append(f"// {sel}: {': '.join(w for w in k if w)}")
        if lines: return f.parent.parent.name, "\n".join(lines)
    return "", ""


def main(names):
    if names[:1] == ["from"]: names = [n for n, a, b in alltests.differences("plain", names[1]) if a[0] == "ok"]
    fine = {l.split("\t")[0] for l in (HERE / "regress-fine.tsv").read_text().splitlines() if l and l[0] != "#"}
    tests = [Test(n) for n in names if n.removesuffix(f"-{ARCH}") not in fine]
    search, found = Search(), {}
    search.open = len(tests)
    def do(t):
        guilty, said, word = search.solve(t); search.open -= 1; found[t.name] = [(str(u), type(u).__name__) for u in guilty], word, said, guilty
        say(f"{t.name}: {word or ' + '.join(str(u) for u in guilty)}")
    results = {l.split("\t")[0]: l.split("\t") for l in (LAB / "scratch/all-plain.tsv").read_text().splitlines()} if (LAB / "scratch/all-plain.tsv").exists() else {}
    known = [t for t in tests if results.get(f"{t.name}-{ARCH}", ["", ""])[1] == "ok"]
    for t in known:  # the screen on which it passed without the factory, as that run wrote it down
        if m := re.search(r"second try, screen scale (\d)", " ".join(results[f"{t.name}-{ARCH}"])): t.screen = m[1]
    explained, fine = search.together(known) if known else ({}, set())
    for t in tests:
        if t.name in fine: found[t.name] = [], "it passes with everything the factory wrote", None, []
        elif t.name in explained:
            guilty, said = explained[t.name]; found[t.name] = [(str(u), type(u).__name__) for u in guilty], "", said, guilty
            say(f"{t.name}: {' + '.join(str(u) for u in guilty)}")
    rest = [t for t in tests if t.name not in found]; search.open = len(rest)
    if rest and os.environ.get("QUICK"):
        for t in rest: found[t.name] = [], "none of the methods that it uses", ["FAIL", "", "", ""], []; say(f"{t.name}: none of the methods that it uses")
        rest = []
    with ThreadPoolExecutor(JOBS) as pool: list(pool.map(do, rest))
    shutil.rmtree(WORK, ignore_errors=True)
    print(f"\n{len(tests)} tests, {search.runs} runs, {time.time() - clock:.0f} s\n")
    by = {}
    for t, (_, _, said, guilty) in sorted(found.items()):
        for u in guilty: by.setdefault(str(u), (u, []))[1].append((t, said))
    for name, (u, hurt) in sorted(by.items(), key=lambda x: (-len(x[1][1]), x[0])):
        framework, text = source(u) if isinstance(u, Method) else ("", "")
        print(f"== {name} ({framework or u.library})\n{text}")
        for t, said in hurt: print(f"   {t}: {said[1]} {said[3][-260:]}")
    methods = [[source(u)[0], u.cls, sign + sel, hurt[0][0]] for u, hurt in by.values() if isinstance(u, Method) for sign, sel, _ in u.places]
    (LAB / "scratch/blame.json").write_text(json.dumps({"tests": {t: {"guilty": g, "word": w, "said": s} for t, (g, w, s, _) in found.items()}, "methods": methods}, indent=1))
    return any(w for _, w, _, _ in found.values())


def out():
    lines = OUT.read_text().splitlines() if OUT.exists() else ["# FRAMEWORK, CLASS, method, the test of Darling's own that fails with what the factory wrote there (blame.py). A rule that learns better takes its line out."]
    have = {tuple(l.split("\t")[:3]) for l in lines}
    new = [m for m in json.loads((LAB / "scratch/blame.json").read_text())["methods"] if tuple(m[:3]) not in have]
    with OUT.open("w") as f: f.write("\n".join([lines[0], *sorted(lines[1:] + ["\t".join(m) for m in new])]) + "\n")
    print(f"{len(new)} methods more in {OUT.name}, {len(lines) - 1 + len(new)} in all")


if __name__ == "__main__": sys.exit(out() if sys.argv[1:] == ["out"] else main(sys.argv[1:]))
