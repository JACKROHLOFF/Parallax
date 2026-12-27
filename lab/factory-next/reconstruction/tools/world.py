"""world.py: what a recording lets one know about who is tied to whom, at every moment of a real app's run, without knowing any class.

Every message is a tuple: receiver, arguments, answer. From the tuples come facts "x --slot--> y" by the conventions of the language alone (setX: writes slot x, x reads it, initWithA:b: writes a and b, addX: puts into x+, removeX: takes out);
everything else is kept as the message's own relation (selector, column to column). Nothing here names a class of macOS's.

  World(trace).run(visit)   goes through the run in its order; visit(world, message) is called for every message to the system when it begins and may ask world.hops(node), world.old(node)
A node: an object's number "3e", ("sel", name), ("text", content), ("cls", name)."""
import re
from collections import defaultdict

INIT = re.compile(r"^init(?:With|For|By|From)?")
low = lambda s: s[:1].lower() + s[1:] if len(s) < 2 or not s[1].isupper() else s
TIED = re.compile(r"(?:With|For|At|In|To|By|From|On|Of|Into|Before|After)[A-Z]")


def node(v):
    k = v[0]
    if k == "obj": return v[2] or None
    if k == "sel": return ("sel", v[1])
    if k == "str": return v[2]
    if k == "other" and v[1].startswith("class "): return ("cls", v[1][6:])
    return None


def text(v):
    """The content of a string or of the name of a notification"""
    if v[0] in ("str", "other") and v[1][:1] == '"': return ("text", v[1].strip('"'))
    if v[0] == "str" and v[1].startswith('notification "'): return ("text", v[1][14:].strip('"'))
    return None


def writes(sel, nargs):
    """[(slot, column, how)]: which slots of the receiver a message writes. how: "=" sets, "+" adds, "-" takes out"""
    if nargs == 1 and sel.startswith("set") and sel[3:4].isupper(): return [(low(sel[3:-1]), 1, "=")]
    if sel.startswith("init") and nargs:
        ks = sel.split(":")[:-1]; first = INIT.sub("", ks[0]); return [(low(k), i + 1, "=") for i, k in enumerate([first, *ks[1:]]) if k]
    m = re.match(r"^(add|insert|remove)([A-Z]\w*?)(?:Object)?:", sel)
    if m and nargs:
        what = TIED.split(m[2])[0]
        return [(low(what) + "+", 1, "-" if m[1] == "remove" else "+")]
    return []


class World:
    def __init__(self, trace):
        self.t = trace; self.now = {}; self.many = defaultdict(dict); self.back = defaultdict(dict); self.cls = {}; self.rel = defaultdict(list)
        self.impl = defaultdict(set)  # app class -> selectors that the system was seen to call on it, anywhere in the run
        for e in trace.all:
            if e.k == "c": self.impl[e.cls].add(e.sel)

    def put(self, x, slot, y, how):
        if x is None: return
        if how == "=":
            was = self.now.get((x, slot))
            if was is not None: self.back[was].pop((x, slot), None)
            if y is None: self.now.pop((x, slot), None)
            else: self.now[x, slot] = y; self.back[y][x, slot] = 1
        elif y is not None:
            if how == "+": self.many[x, slot][y] = 1; self.back[y][x, slot] = 1
            else: self.many[x, slot].pop(y, None); self.back[y].pop((x, slot), None)

    def begin(self, e):
        x = e.who or (("cls", e.cls[1:]) if e.cls[:1] == "+" else None); ws = writes(e.sel, len(e.args)); done = {c for _, c, _ in ws}
        e_old = {}
        for slot, col, how in ws:
            if how == "=": e_old[slot] = self.now.get((x, slot))
            self.put(x, slot, node(e.args[col - 1]) or text(e.args[col - 1]), how)
        if (len(e.args) > 1 or not ws) and not e.sel.startswith(("isKindOf", "isMemberOf", "conformsTo", "respondsTo", "isEqual", "performSelector", "cancelPrevious")):  # the message as a relation of its own: from each of its objects to each other
            ns = [(0, x)] + [(i + 1, n) for i, a in enumerate(e.args) for n in {node(a), text(a)} - {None}]
            ns = [(i, n) for i, n in ns if n is not None]
            if len(ns) > 1:
                for i, a in ns:
                    r = self.rel[a]; r.append((e.sel, i, ns))
                    if len(r) > 60: del r[:20]
        return e_old

    def finish(self, e):
        if e.k != "m" or e.back is None: return
        x = e.who or (("cls", e.cls[1:]) if e.cls[:1] == "+" else None); b = node(e.back)
        if b is None:
            if e.back[0] == "nil" and not e.args: self.put(x, e.sel, None, "=")
            return
        if e.sel in ("class", "superclass", "description", "debugDescription", "hash"): return
        if not e.args and not e.sel.startswith(("init", "alloc", "copy", "mutableCopy", "retain", "autorelease", "new")): self.put(x, e.sel, b, "=")
        elif e.args and not e.sel.startswith("init"):
            ns = [(0, x), ("r", b)] + [(i + 1, n) for i, a in enumerate(e.args) for n in {node(a), text(a)} - {None}]; ns = [(i, n) for i, n in ns if n is not None]
            for i, a in ns[1:] if x is None else ns:
                r = self.rel[a]; r.append((e.sel, i, ns))
                if len(r) > 60: del r[:20]

    def hops(self, x):
        """[(name of the step, node)] from here"""
        out = []
        for (o, slot), y in ((k, v) for k, v in self._slots(x)): out.append(("." + slot, y))
        for (o, slot) in list(self.back.get(x, ()))[:40]: out.append(("^" + slot, o))
        for sel, i, ns in self.rel.get(x, ())[-40:]:
            for j, n in ns:
                if j != i and n != x: out.append((f"~{sel}{i}>{j}", n))
        return out

    def _slots(self, x):
        for k in self.names.get(x, ()):  # one value
            if (x, k) in self.now: yield (x, k), self.now[x, k]
        for k in self.names.get(x, ()):
            for y in list(self.many.get((x, k), ()))[:60]: yield (x, k), y

    def run(self, visit):
        self.names = names = defaultdict(dict); put = self.put
        def noted(x, slot, y, how):
            if x is not None: names[x][slot] = 1
            put(x, slot, y, how)
        self.put = noted
        stack = []
        for e in self.t.all:
            while stack and stack[-1].end < e.n: self.finish(stack.pop())
            if e.k == "m" and e.cls != "nil":
                old = self.begin(e); visit(self, e, old)
            stack.append(e)
        while stack: self.finish(stack.pop())
