"""reach.py: which recorded calls and test programs can a change alter? From ../trace: every function of Darling that ran in a call or test was written down when the base was measured (gate base), and objects.py compares two builds function by function.
The store is laid out for a reader that needs a few functions out of 60,000 and wants them at once: WORK/cover/index.pickle (function -> place and length) and WORK/cover/users.bin (the numbers: 0.. Foundation's calls, 100,000.. AppKit's, 200,000.. tests)."""
import array, collections, os, pickle, re, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

TRACE = Path(__file__).resolve().parent.parent / "trace"; sys.path.append(str(TRACE)); import objects
AT = {"foundation": 0, "appkit": 100000}; TESTS = 200000
ONCE = re.compile(r"\t\+\[\S+ (initialize|load|shared\w*|default\w*)\]$|_block_invoke|\t__?Z?\w*(once|init|cache)", re.I)   # what runs once in a process also decides what comes after it there


def one(path):
    names, put, runs = [], {}, []
    for l in open(path, errors="replace"):
        if l[0] == "f": _, i, n = l.rstrip("\n").split(" ", 2); put[i] = len(names); names.append(n)
        elif l[0] == "r":
            w = l.split()
            runs.append((int(w[1]), [put[x] for x in w[2:] if x in put]))
    return os.path.basename(path), names, runs


def mark(path):
    try: return path, os.path.getmtime(path), objects.functions(path)
    except Exception as e: return path, 0, repr(e)


def save(folder, work, tests):
    """folder: the traces, f.PID, a.PID and t.NAME.PID; tests: what NAME stands for"""
    users, name, start, at = [], {}, {}, {t: TESTS + i for i, t in enumerate(sorted(set(tests.values())))}; out = Path(work, "cover"); out.mkdir(exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        for file, names, runs in pool.map(one, [str(p) for p in Path(folder).iterdir()], chunksize=8):
            to = []
            for n in names:
                if n not in name: name[n] = len(users); users.append(array.array("I"))
                to.append(name[n])
            kind, _, rest = file.partition("."); group = {"f": "foundation", "a": "appkit"}.get(kind)
            if group:
                for number, xs in runs:
                    if number < 0: s = {to[x] for x in xs}; start[group] = s if group not in start else start[group] & s; continue
                    for x in set(xs): users[to[x]].append(AT[group] + number)
            elif (t := tests.get(rest.rpartition(".")[0])) is not None:
                for x in {x for _, xs in runs for x in xs}: users[to[x]].append(at[t])
        marks = {p: (m, f) for p, m, f in pool.map(mark, [str(p) for p in Path(work, "obj").glob("*/*.o")], chunksize=16)}
    index, place = {}, 0
    with open(out / "users.bin", "wb") as f:
        for n, i in name.items(): u = array.array("I", sorted(set(users[i]))); u.tofile(f); index[n] = (place, len(u)); place += len(u)
    back = {i: n for n, i in name.items()}
    (out / "index.pickle").write_bytes(pickle.dumps({"index": index, "tests": {v: k for k, v in at.items()}, "start": {g: {back[i] for i in s} for g, s in start.items()}}, 4)); (out / "marks.pickle").write_bytes(pickle.dumps(marks, 4))
    return f"{len(index)} functions ran, {len(at)} tests, {place} pairs"


class Reach:
    def __init__(self, work): self.work = work; self.__dict__.update(pickle.loads(Path(work, "cover/index.pickle").read_bytes())); self.file = open(Path(work, "cover/users.bin"), "rb")
    def users(self, function):
        if function not in self.index: return array.array("I")
        at, n = self.index[function]; self.file.seek(4 * at); u = array.array("I"); u.fromfile(self.file, n); return u

    def of(self, changed_objects):
        """(calls by group, those behind which everything else in their process counts too, tests, functions that differ, methods that came or went, reasons to ask everything)"""
        marks = pickle.loads(Path(self.work, "cover/marks.pickle").read_bytes()); changed, methods, wide = set(), set(), set()
        for p in changed_objects:
            old, now, base = marks.get(p), objects.functions(p) if os.path.exists(p) else ({}, {}, {}, set()), os.path.basename(p)
            if not old or isinstance(old[1], str):
                methods |= now[3]; wide |= {"a new file with C functions: " + base} if any(n[0] == "_" for n in now[0]) and not now[3] else set(); continue
            (a, da, ua, ma), (b, db, ub, mb) = old[1], now; moved = {n for n in set(da) | set(db) if da.get(n) != db.get(n)}
            changed |= {f"{base}\t{n}" for n in a if a[n] != b.get(n) or ua[n] & moved}; methods |= ma ^ mb
            plain = {n for n in moved if not re.match(r"GCC_except_table|_?_?l?_?_?OBJC_|l_|L_|___block_descriptor|___block_literal|_OBJC_|__OBJC|___unnamed|_.*\.\d+$|_\w+\._?\w+$", n)}
            wide |= {f"data {n} in {base}" for n in plain if n in da and n in db and not any(n in u for u in ua.values()) and not n.startswith(("___", "_OBJC_IVAR"))}
            for c in {m[1] for n in moved if n in da and n in db and (m := re.match(r"_OBJC_IVAR_\$_(\w+)\.", n))}: changed |= {f"{base}\t{n}" for n in a if n[1:].startswith((f"[{c} ", f"[{c}("))}
        starts = set().union(*self.start.values()) if self.start else set(); wide |= {"runs at every start: " + n.split("\t")[1] for n in changed & starts}
        selectors = {m.split(" ", 1)[1][:-1] for m in methods}; same = {n for n in self.index if (m := re.search(r"\t[-+]\[\S+ (\S+)\]$", n)) and m[1] in selectors} if selectors else set()
        calls, after, tests = {g: set() for g in AT}, {g: set() for g in AT}, set()
        for n in changed | same:
            for u in self.users(n):
                if u >= TESTS: tests.add(self.tests[u]); continue
                g = "appkit" if u >= AT["appkit"] else "foundation"; calls[g].add(u - AT[g])
                if ONCE.search(n): after[g].add(u - AT[g])
        return calls, after, tests, changed, methods, wide, selectors
