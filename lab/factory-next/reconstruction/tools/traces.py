"""traces.py: the open border recordings of real apps on macOS as call trees. The lists that farm/reference/BLIND names are never opened: files() is the only way in here, and it refuses them.

An event: k "m" (the app asks the system) or "c" (the system calls the app), cls (the class as the recorder wrote it), who (the object's number, "" if none), sel, args [value], back (value or None), kids, up (the event around it), n (its place in time).
A value: ("obj", class, number) | ("nil",) | ("void",) | ("num", x) | ("str", text, number) | ("sel", name) | ("other", text)."""
import hashlib, lzma, re, sys
from pathlib import Path

DEV = Path(__file__).resolve().parents[3]
CLOSED = set(re.sub("#.*", "", (DEV / "farm/reference/BLIND").read_text()).split())


def part(app):
    """The same cut as player/play.py: 60 % work, 25 % far, 15 % sealed, by the app's name"""
    n = int(hashlib.md5(("player " + app).encode()).hexdigest()[:8], 16) % 100
    return "work" if n < 60 else "far" if n < 85 else "sealed"


def files(which="work"):
    out = {}
    for d in sorted((DEV / "farm/reference").glob("seam-*")):
        if d.name.split("-")[-1] in CLOSED: continue
        for f in sorted(d.glob("*.txt.xz")):
            app = f.name.split(".")[0]
            if which == "all" or part(app) == which: out[app] = f
    return out


OBJ = re.compile("^<([^\2]*)\2([0-9a-f]+)>$", re.S)
TEXT = re.compile("^(.*)\2([0-9a-f]+)$", re.S)
NUM = re.compile(r"^-?(?:\d+\.?\d*(?:e[-+]?\d+)?|inf|nan)$")


def _value(s):
    if s == "nil": return ("nil",)
    if s == "void": return ("void",)
    if NUM.match(s): return ("num", float(s))
    if s[:1] == "@" and s[1:2].isalpha() or s[:1] == "@" and s[1:2] == "_": return ("sel", s[1:])
    if m := OBJ.match(s): return ("obj", m[1], m[2])
    if m := TEXT.match(s): return ("str", m[1], m[2])
    if s[:1] == "<" and s[-1:] == ">": return ("obj", s[1:-1], "")
    return ("other", s)


_memo = {}


def value(s):
    v = _memo.get(s)
    if v is None: v = _memo[s] = _value(s)
    return v


class E:
    __slots__ = "k cls who sel args back kids up n sup end".split()
    def __init__(self, k, cls, who, sel, args, up, n, sup): self.k, self.cls, self.who, self.sel, self.args, self.up, self.n, self.sup, self.back, self.kids, self.end = k, cls, who, sel, args, up, n, sup, None, [], n
    def __repr__(self): return f"{self.k} {self.cls}#{self.who} {self.sel} {self.args} = {self.back}"


class Trace:
    def __init__(self, path):
        assert path.parent.name.split("-")[-1] not in CLOSED
        self.kinds, self.top, self.all, self.numbered = {}, [], [], False
        stack, open_, runs, n = [], {}, 0, 0
        for line in lzma.open(path).read().decode("utf-8", "replace").split("\n"):
            p = line.split("\t"); k = p[0]
            if k == "R":
                runs += 1
                if runs > 1: break
            elif k == "K": self.kinds[p[1]] = p[1:]
            elif k in ("m", "c") and len(p) > 5 and p[2] == "M":
                who, _, num = p[4].partition("\2"); args = p[6:]; sup = who.startswith("super ")
                if k == "c": who, num = p[4], p[3].partition("\2")[2]  # the recorder writes the number of a called object beside the place
                if num: self.numbered = True
                if args and args[0].startswith("self "): me = value(args[0][5:]); args = args[1:]; num = num or (me[2] if me[0] == "obj" else "")
                n += 1; e = E(k, who[6:] if sup else who, num, p[5], [value(a) for a in args], stack[-1] if stack else None, n, sup)
                (stack[-1].kids if stack else self.top).append(e); self.all.append(e); stack.append(e); open_[p[1]] = e
            elif k == "=" and p[1] in open_:
                e = open_.pop(p[1]); n += 1; e.end = n
                e.back = value(p[2]) if len(p) > 2 else ("void",)
                while stack and stack.pop() is not e: pass
    def chain(self, cls): return self.kinds.get(cls.lstrip("+-"), [cls.lstrip("+-")])


if __name__ == "__main__":
    fs = files("all"); from collections import Counter
    print(len(fs), "open recordings", Counter(part(a) for a in fs))
    t = Trace(fs[sys.argv[1]]) if len(sys.argv) > 1 else None
    if t:
        def show(e, d=0):
            print("  " * d + repr(e)[:260]); [show(x, d + 1) for x in e.kids]
        for e in t.top[int(sys.argv[2]):int(sys.argv[3])]: show(e)
