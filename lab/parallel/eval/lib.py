"""lib.py: what macOS was recorded to answer, cut into a part to work on and parts to prove on, and the comparison of answers. Used by gate.py, ask.py and the audits; README.md says why the cut is made this way.

A "unit" is one recorded answer: ("foundation"|"appkit", number of the call) from compat/calls, or ("AppKit"|"PDFKit"|..., session, step) from factory/objc/learned.
Parts: work (free to look at), near (other arguments of methods whose rest is in work), far (whole causes that nobody was shown), sealed (whole causes, counted only by a full run before a merge)."""
import collections, functools, hashlib, json, lzma, os, re, sys
from pathlib import Path

EVAL = Path(__file__).resolve().parent; BARE = EVAL.parent / "bare"; LAB = EVAL.parents[1]; CALLS = LAB / "compat/calls"; OBJC = LAB / "factory/objc"
SALT = "darling-eval-1"          # another word makes another cut
FAR, SEALED, NEAR = 0.22, 0.10, 0.25
PARTS = ("work", "near", "far", "sealed")


def draw(*words): return int.from_bytes(hashlib.sha256("\0".join((SALT, *map(str, words))).encode()).digest()[:8], "big") / 2 ** 64


def stem(selector):
    """What a method is about: title, setTitle:, isTitle... are one; so is an initializer with whatever follows its first word."""
    s = selector.lstrip("+-").split(":")[0]
    if m := re.match(r"(?:set|is|has|get)([A-Z]\w*)", s): s = m[1][0].lower() + m[1][1:] if not m[1][:2].isupper() else m[1]
    return s


# ---- compat/calls: one call each

# One slip in the recording, proven without Darling (audits/slips.py): of 33,218 recorded answers exactly 14 can't come from the method they stand at, all between these two calls of NSWindow, and one line earlier every one of them fits.
# The Mac that was asked had one method less at the first place and another one behind the last, so what it said of call n + 1 stands at n. The answer of the first is not recorded; what stands behind the last belongs to no call of ours.
SLIP = {"appkit": (16908, 16998)}


def put_right(group, mac):
    if group in SLIP and mac.get("16989", "").startswith("<NSScreen>"):
        a, b = SLIP[group]; moved = {str(n + 1): mac[str(n)] for n in range(a, b + 1) if str(n) in mac}
        mac = {n: v for n, v in mac.items() if not a <= int(n) <= b + 1} | moved
    return mac


@functools.cache
def against(group):
    """The names of compat/calls/against.py (clean, odd, said, fine), so that this counts exactly as the lab does."""
    code = (CALLS / "against.py").read_text().split("count, differs, asked, agree")[0]; old = sys.argv, sys.path[:]
    folder = os.environ.get("CASES") or f"{os.environ['WORK']}/calls"
    sys.argv = ["against.py", group, "/dev/null", f"{folder}/{group}.cases"]; sys.path.insert(0, str(CALLS)); a = {"__file__": str(CALLS / "against.py"), "__name__": "against"}
    before = os.environ.pop("MACOS", None)
    try: exec(compile(code, "against", "exec"), a)
    finally: sys.argv, sys.path[:] = old; before is None or os.environ.__setitem__("MACOS", before)
    a["mac"] = {n: a["clean"](v) for n, v in put_right(group, a["mac"]).items()} if not os.environ.get("AS_RECORDED") else {n: a["clean"](v) for n, v in a["mac"].items()}
    return a


class Call:
    __slots__ = "group number cls sign selector receiver arguments mac odd fine".split()
    def __init__(self, group, number, row, a):
        import fnmatch
        self.group, self.number = group, int(number); self.cls, self.sign, self.selector, self.receiver, *rest = row
        self.arguments = [a["said"](x) for x in rest]; self.mac = a["mac"].get(number); self.odd = any(a["odd"](t) for t in self.arguments); self.fine = any(fnmatch.fnmatch(f"{self.cls} {self.sign}{self.selector}", f) for f in a["fine"])
    @property
    def method(self): return self.cls, self.sign + self.selector
    @property
    def unit(self): return self.group, self.number


@functools.cache
def calls(group): a = against(group); return {int(n): Call(group, n, row, a) for n, row in a["cases"].items()}


def right(call, ours):
    """Is this Darling's right answer? None: macOS gave none, so nobody can say."""
    if call.mac is None: return None
    return call.fine or against(call.group)["clean"](ours) == call.mac


# ---- the cut

@functools.cache
def causes():
    """stem -> the name of its cause: stems that macOS's answers tie together (a setter that says which other values it changed) are one."""
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for group in ("foundation", "appkit"):
        for c in calls(group).values():
            s = find(stem(c.selector))
            if (c.mac or "").startswith("void "):
                for other in re.findall(r"(?:^void |; )(\w+)=", c.mac):
                    a, b = find(stem(c.selector)), find(stem(other))
                    if a != b: parent[max(a, b)] = min(a, b)   # the first in the alphabet gives its name
    return {s: find(s) for s in parent}


@functools.cache
def big():
    """Causes with more than 2 % of all calls would decide a part alone: they are for work."""
    count = collections.Counter(causes()[stem(c.selector)] for g in ("foundation", "appkit") for c in calls(g).values()); all_ = sum(count.values())
    return frozenset(k for k, n in count.items() if n > 0.02 * all_)


@functools.cache
def of_cause(name):
    if name in big(): return "work"
    d = draw("cause", name); return "far" if d < FAR else "sealed" if d < FAR + SEALED else "work"


@functools.cache
def methods(group):
    count = collections.defaultdict(list)
    for c in calls(group).values():
        if not c.odd and c.mac is not None: count[c.method].append(c)
    return count


def part(call):
    p = of_cause(causes()[stem(call.selector)])
    if p != "work" or len(methods(call.group).get(call.method, ())) < 4: return p
    return "near" if draw("near", call.group, call.cls, call.sign + call.selector, call.receiver, *call.arguments) < NEAR else "work"


@functools.cache
def shown(group):
    """method -> macOS's answers that the work part shows; a right answer in near that is not among them can't come from repeating one."""
    out = collections.defaultdict(set)
    for c in calls(group).values():
        if part(c) == "work" and c.mac is not None: out[c.method].add(c.mac)
    return out


# ---- factory/objc/learned: sessions of several steps

@functools.cache
def asker():
    old = os.environ.pop("RECORDING", None); sys.path.insert(0, str(OBJC)); import ask; sys.path.remove(str(OBJC)); old is None or os.environ.__setitem__("RECORDING", old); return ask


@functools.cache
def sessions(framework, recording="learned"):
    ask = asker(); keep, ask.LEARNED = ask.LEARNED, OBJC / recording
    try: return ask.learned(framework)
    finally: ask.LEARNED = keep


def session_cause(s):
    m = s["m"]
    if not m or m.isdigit() or stem(m).startswith("init") or s["q"] in ("has", "class", "equal", "equal with", "copy", "code", "const", "look", "fresh"): return "class " + s["c"]
    return causes().get(stem(m), stem(m))


@functools.cache
def many(framework, recording): return collections.Counter((s["c"], s["m"]) for s in sessions(framework, recording)[1])


def session_part(framework, s, recording="learned"):
    p = of_cause(session_cause(s))
    if p != "work" or many(framework, recording)[s["c"], s["m"]] < 4: return p
    return "near" if draw("near", framework, s["c"], s["m"], json.dumps(s["steps"], sort_keys=True)) < NEAR else "work"


# ---- counting

class Deps:
    """Which objects a source or header goes into: 1,500 headers times 1,800 objects, kept as numbers"""
    def __init__(self, found): self.objects = sorted({o for x in found.values() for o in x}); at = {o: i for i, o in enumerate(self.objects)}; self.of = {f: __import__("array").array("H", sorted(at[o] for o in x)) for f, x in found.items()}
    def __contains__(self, f): return f in self.of
    def get(self, f, other=()): return {self.objects[i] for i in self.of[f]} if f in self.of else other


def tally(): return {p: collections.Counter() for p in PARTS}


if __name__ == "__main__" and sys.argv[1:2] == ["--recording"]:   # lib.py --recording appkit OUT.tsv: the recording with the slip put right, for MACOS=OUT.tsv calls.sh
    raw = dict(l.split("\t", 1) for l in lzma.open(CALLS / f"macos/{sys.argv[2]}.tsv.xz", "rt", encoding="utf-8", errors="replace").read().split("\n") if "\t" in l)
    Path(sys.argv[3]).write_text("".join(f"{n}\t{v}\n" for n, v in sorted(put_right(sys.argv[2], raw).items(), key=lambda x: int(x[0]))), encoding="utf-8")
elif __name__ == "__main__":   # what the cut comes to
    for g in ("foundation", "appkit"):
        n = collections.Counter(); new = collections.Counter(); m = collections.defaultdict(set)
        for c in calls(g).values():
            if c.odd or c.mac is None: continue
            p = part(c); n[p] += 1; m[p].add(c.method)
            if p == "near": new["near"] += c.mac not in shown(g)[c.method]
        print(g, {p: (n[p], len(m[p])) for p in PARTS}, "calls and methods; near with an answer that work doesn't show:", new["near"])
    print(len(set(causes().values())), "causes,", len(big()), "too big to be drawn:", ", ".join(sorted(big())))
    for f in sys.argv[1:]:
        n = collections.Counter()
        for s in sessions(f)[1]: n[session_part(f, s)] += len(s["said"])
        print(f, dict(n))
