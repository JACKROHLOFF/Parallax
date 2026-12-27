"""cover.py: which of Darling's functions each recorded call of macOS and each of Darling's test programs runs through, as one store under WORK/cover, for impact.py and for whoever looks for causes. In env.sh's setting.

  python3 cover.py save    after full.sh: reads the traces (WORK/trace) and the answers, fingerprints every object file, and writes the store; about a minute
  python3 cover.py who '-[NSBox setTitle:]'    the calls and tests that run through a function

In a program:  import cover; c = cover.Cover(); c.name[i] (function i: "file<TAB>name"), c.calls["appkit"][16405] (array of i), c.start (what every program runs before its first call), c.tests["external/.../x.m"], c.users(i) -> {(group, number)}, {test},
c.answers[group][number], c.mac[group][number] (both cleaned as compat/calls/against.py does), c.unsteady[group] (calls that answer differently from run to run), c.case[group][number] -> [class, sign, selector, receiver, arguments...]"""
import array, collections, functools, lzma, os, pickle, re, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import objects

HERE = Path(__file__).resolve().parent; CALLS = HERE.parents[1] / "compat/calls"; TREE, WORK = os.environ["TREE"], os.environ["WORK"]; HOME = Path(WORK, "cover"); GROUPS = {"foundation": "f", "appkit": "a"}
code = (CALLS / "against.py").read_text(); OUTSIDE = re.search(r"^OUTSIDE = \[.*?^ .*?\]\n", code, re.S | re.M); space = {"re": re}; exec(OUTSIDE[0] if OUTSIDE else code[code.index("OUTSIDE = ["):code.index("def lines")], space); OUTSIDE = space["OUTSIDE"]


def clean(s):
    for pattern, word in OUTSIDE: s = pattern.sub(word, s) if s else s
    return s


def answers(path): return {int(a): clean(b) for a, b in (l.split("\t", 1) for l in (lzma.open(path).read() if str(path).endswith(".xz") else open(path, "rb").read()).decode("utf-8", "replace").splitlines() if "\t" in l)}


def recording(g):
    """macOS's answers, with the slip of AppKit's calls 16908 to 16999 put right (the evaluation guard's verdict of 25 December: eval/lib.py)"""
    right = Path(WORK, "calls", f"{g}.macos.tsv"); return right if right.exists() else CALLS / f"macos/{g}.tsv.xz"


def one(path):
    """One process: names, [(number, [index in names])]"""
    names, put, runs = [], {}, []
    for l in open(path, errors="replace"):
        if l[0] == "f": _, i, n = l.rstrip("\n").split(" ", 2); put[i] = len(names); names.append(n)
        elif l[0] == "r": w = l.split(); runs.append((int(w[1]), array.array("I", [put[x] for x in w[2:]])))
    return os.path.basename(path), names, runs


def mark(path):
    try: return path, os.path.getmtime(path), objects.functions(path)
    except Exception as e: return path, 0, repr(e)


def objects_now(): return [str(p) for p in Path(WORK, "obj").glob("*/*.o")]


def save():
    t0 = time.time(); HOME.mkdir(exist_ok=True); known, name = {}, []; calls, order, start, tests = {g: {} for g in GROUPS}, [], None, collections.defaultdict(set); files = [str(p) for p in Path(WORK, "trace").iterdir()]
    back = {v: k for k, v in GROUPS.items()}; listed = {re.sub(r"\W", "_", os.path.relpath(f"{TREE}/src/{l.split(chr(9))[0]}", f"{TREE}/src/external/cocotron/tests")): l.split("\t")[0] for l in open(f"{WORK}/tests.tsv")}
    with ProcessPoolExecutor(4) as pool:
        for file, names, runs in pool.map(one, files, chunksize=8):
            for n in names:
                if n not in known: known[n] = len(name); name.append(n)
            to = [known[n] for n in names]; kind, _, rest = file.partition(".")
            if kind in back:
                g = back[kind]; seq = []
                for number, xs in runs:
                    if number < 0: s = {to[x] for x in xs}; start = {**(start or {}), g: s if not (start or {}).get(g) else start[g] & s}; continue
                    calls[g][number] = array.array("I", sorted(to[x] for x in xs)); seq.append(number)
                order.append((g, seq))
            else:
                test = listed.get(rest.rpartition(".")[0])
                if test: tests[test] |= {to[x] for _, xs in runs for x in xs}
        marks = {p: (m, f) for p, m, f in pool.map(mark, objects_now(), chunksize=16)}
    pickle.dump({"name": name, "calls": calls, "order": order, "start": start, "tests": {k: array.array("I", sorted(v)) for k, v in tests.items()}, "results": {l.split("\t")[0]: l.rstrip("\n").split("\t")[1:] for l in open(f"{WORK}/tests.tsv")}}, open(HOME / "cover.pickle", "wb"), 4)
    pickle.dump(marks, open(HOME / "marks.pickle", "wb"), 4); first = {g: answers(f"{WORK}/calls/{g}.first.tsv") for g in GROUPS}; now = {g: answers(f"{WORK}/calls/{g}.tsv") for g in GROUPS}
    pickle.dump({"answers": now, "unsteady": {g: {n for n in now[g] if first[g].get(n) != now[g][n]} for g in GROUPS}}, open(HOME / "answers.pickle", "wb"), 4)
    print(f"{len(name)} functions ran; {sum(map(len, calls.values()))} calls, {len(tests)} tests, {len(marks)} object files; {time.time() - t0:.0f} s")


class Cover:
    def __init__(self):
        for f in ("cover", "answers"): self.__dict__.update(pickle.load(open(HOME / f"{f}.pickle", "rb")))
        self.number = {n: i for i, n in enumerate(self.name)}; self.mac = {g: answers(recording(g)) for g in GROUPS}
        self.case = {g: {int(f[0]): f[1:] for f in (l.rstrip("\n").split("\t") for l in open(f"{WORK}/calls/{g}.cases", encoding="utf-8"))} for g in GROUPS}

    @functools.cached_property
    def inverse(self):
        out = collections.defaultdict(list)
        for g, cs in self.calls.items():
            for n, xs in cs.items():
                for x in xs: out[x].append((g, n))
        return out

    @functools.cached_property
    def inverse_tests(self):
        out = collections.defaultdict(list)
        for t, xs in self.tests.items():
            for x in xs: out[x].append(t)
        return out

    def users(self, i): return set(self.inverse.get(i, ())), set(self.inverse_tests.get(i, ()))


if __name__ == "__main__":
    if sys.argv[1:2] == ["save"]: save()
    else:
        c = Cover()
        for i, n in enumerate(c.name):
            if n.split("\t")[1] == sys.argv[2]: a, b = c.users(i); print(n, "at every start" if any(i in s for s in c.start.values()) else "", len(a), "calls", len(b), "tests"); print("  " + ", ".join(sorted({" ".join(c.case[g][x][:3]) for g, x in a})[:20])); print("  " + ", ".join(sorted(os.path.basename(x) for x in b)[:20]))
