#!/usr/bin/env python3
"""spvcheck.py FILE.spv...: rules of SPIR-V that a wrong lowering breaks first, read from the module alone. For places without spirv-val; it knows far fewer rules, and what it reports is an error by the specification.
Checked: ids (defined once, defined before use along every path), types of loads, stores, access chains, calls, returns, arithmetic, comparisons, conversions, selects, phis and composites; pointers passed to functions (whole variables or parameters
only, outside physical addresses); blocks (one terminator, merge instructions, branches to blocks of the same function); layouts behind physical addresses (every member has an offset, none overlap, every array a stride); entry point interfaces.
judge.py uses check(bytes) for CHECK=1."""
import array, sys

FLOAT2 = {129, 131, 133, 136, 140, 141}; INT2 = {128, 130, 132, 134, 135, 137, 138, 139, 197, 198, 199}; SHIFT = {194, 195, 196}
FCMP = set(range(180, 192)); ICMP = set(range(170, 180)); LOGIC2 = {164, 165, 166, 167}; CONVERT = {109: ("f", "i"), 110: ("f", "i"), 111: ("i", "f"), 112: ("i", "f"), 113: ("i", "i"), 114: ("i", "i"), 115: ("f", "f")}
TERMINATORS = {249, 250, 251, 252, 253, 254, 255, 4416}
NO_RESULT = {0, 2, 3, 4, 5, 6, 7, 8, 10, 14, 15, 16, 17, 39, 56, 62, 63, 64, 71, 72, 74, 75, 99, 218, 219, 220, 221, 224, 225, 228, 246, 247, 249, 250, 251, 252, 253, 254, 255, 317, 319, 329, 330, 331, 332, 4416, 5380, 5632, 5633, 5364, 5365}
ONLY_RESULT = {7, 11, 73, 248} | set(range(19, 39))  # a result and no type
PHYSICAL, FUNCTION, PRIVATE, WORKGROUP, INPUT, OUTPUT, CONSTANT = 5349, 7, 6, 4, 1, 3, 0


class Bad(Exception): pass


class Module:
    def __init__(self, data):
        w = array.array("I"); w.frombytes(data[:len(data) // 4 * 4]); self.w = w
        if len(w) < 5 or w[0] != 0x07230203: raise Bad("not SPIR-V")
        self.bound, self.types, self.typeof, self.define, self.values, self.decor, self.members, self.functions, self.entries, self.globals = w[3], {}, {}, {}, {}, {}, {}, {}, [], {}
        self.errors = []; i = 5; now = block = None
        while i < len(w):
            n, op = w[i] >> 16, w[i] & 0xFFFF
            if not n or i + n > len(w): raise Bad("cut short")
            a = w[i + 1:i + n]; i += n; result = kind = None
            if op in ONLY_RESULT: result = a[0]
            elif op not in NO_RESULT: kind, result = a[0], a[1]
            if result is not None:
                if result in self.define: self.say(f"%{result} is defined twice")
                if result >= self.bound: self.say(f"%{result} is past the bound")
                self.define[result] = (op, a, now and now["id"])
                if kind is not None:
                    self.typeof[result] = kind
                    if kind not in self.types: self.say(f"the type %{kind} of %{result} is no type")
            if 19 <= op <= 33: self.types[a[0]] = (op, a)
            elif op == 71: self.decor.setdefault(a[0], {})[a[1]] = a[2:]
            elif op == 72: self.members.setdefault(a[0], {}).setdefault(a[1], {})[a[2]] = a[3:]
            elif op == 15: self.entries.append(a)
            elif op in (43, 50): self.values[a[1]] = a[2]
            elif op == 59 and now is None: self.globals[a[1]] = a[2]
            if op == 54: now = {"id": a[1], "type": a[3], "returns": a[0], "parameters": [], "blocks": {}, "order": []}; self.functions[a[1]] = now; block = None
            elif op == 55: now["parameters"].append((a[1], a[0]))
            elif op == 56: now = None
            elif op == 248: block = []; now["blocks"][a[0]] = block; now["order"].append(a[0])
            elif now is not None and op not in (8, 317):
                if block is None: self.say("an instruction outside a block")
                else:
                    if block and block[-1][0] in TERMINATORS: self.say("an instruction after the end of a block")
                    block.append((op, a))

    def say(self, text):
        if len(self.errors) < 20: self.errors.append(text)

    # type reading
    def pointer(self, t): k = self.types.get(t); return (k[1][1], k[1][2]) if k and k[0] == 32 else None
    def lanes(self, t):
        """(kind letter, width, count) of a scalar or a vector"""
        k = self.types.get(t); n = 1
        if k and k[0] == 23: n = k[1][2]; k = self.types.get(k[1][1])
        if not k: return None
        return ("b", 1, n) if k[0] == 20 else ("i", k[1][1], n) if k[0] == 21 else ("f", k[1][1], n) if k[0] == 22 else None

    def step(self, t, index, what):
        op, a = self.types.get(t, (0, ()))
        if op == 30:
            if index is None: self.say(f"{what}: a member is picked by something that is no constant"); return None
            if index + 1 >= len(a): self.say(f"{what}: member {index} of a struct of {len(a) - 1}"); return None
            return a[1 + index]
        if op in (23, 24, 28, 29): return a[1]
        self.say(f"{what}: an index into a type without parts"); return None

    def check(self):
        for f in self.functions.values(): self.function(f)
        self.layouts(); self.interfaces(); return self.errors

    def function(self, f):
        ft = self.types.get(f["type"])
        if not ft or ft[0] != 33: return self.say("a function without a function type")
        if list(ft[1][2:]) != [t for _, t in f["parameters"]] or ft[1][1] != f["returns"]: self.say("a function's parameters are not those of its type")
        blocks, order = f["blocks"], f["order"]
        if not order: return
        after = {}
        for name in order:
            body = blocks[name]
            if not body or body[-1][0] not in TERMINATORS: self.say("a block does not end"); after[name] = []; continue
            op, a = body[-1]
            to = [a[0]] if op == 249 else [a[1], a[2]] if op == 250 else [a[1]] + (list(a[4::3]) if (self.lanes(self.typeof.get(a[0])) or (0, 0))[1] == 64 else list(a[3::2])) if op == 251 else []
            for t in to:
                if t not in blocks: self.say("a branch leaves its function")
            after[name] = [t for t in to if t in blocks]
            if op == 250 and self.lanes(self.typeof.get(a[0])) != ("b", 1, 1): self.say("a branch on something that is no bool")
            for op, a in body[:-1]:
                if op in (246, 247) and a[0] not in blocks: self.say("a merge block outside the function")
            if any(op in (246, 247) for op, _ in body[:-2]): self.say("a merge instruction that is not second to last")
        dom = self.dominators(order, after); place = {}
        for name in order:
            for n, (op, a) in enumerate(blocks[name]):
                if op not in NO_RESULT: place[a[1]] = (name, n)
        for name in order:
            if name not in dom: continue  # never reached
            for n, (op, a) in enumerate(blocks[name]):
                if op == 59 and name != order[0]: self.say("a variable outside the first block")
                self.uses(f, name, n, op, a, dom, place, after); self.instruction(f, op, a)

    @staticmethod
    def dominators(order, after):
        before = {b: [] for b in order}
        for b in order:
            for t in after[b]: before[t].append(b)
        seen, post, stack = {order[0]}, [], [(order[0], iter(after[order[0]]))]
        while stack:
            b, rest = stack[-1]; t = next(rest, None)
            if t is None: post.append(b); stack.pop()
            elif t not in seen: seen.add(t); stack.append((t, iter(after[t])))
        rpo = post[::-1]; number = {b: i for i, b in enumerate(rpo)}; up = {order[0]: order[0]}; changed = True
        while changed:
            changed = False
            for b in rpo[1:]:
                new = None
                for p in before[b]:
                    if p not in up: continue
                    if new is None: new = p; continue
                    x, y = p, new
                    while x != y:
                        while number[x] > number[y]: x = up[x]
                        while number[y] > number[x]: y = up[y]
                    new = x
                if up.get(b) != new: up[b] = new; changed = True
        return up

    def uses(self, f, name, n, op, a, dom, place, after):
        def under(d, b):
            while True:
                if d == b: return True
                if dom.get(b) in (None, b): return False
                b = dom[b]
        def used(i, at=name, index=n):
            if i not in self.define: self.say(f"%{i} is used and never defined (op {op})"); return
            home = self.define[i][2]
            if i in place:
                d, m = place[i]
                if at in dom and not (d == at and m < index or d != at and under(d, at)): self.say(f"%{i} is used where it is not yet defined (op {op})")
            elif home is not None and home != f["id"] and self.define[i][0] not in (54,): self.say(f"%{i} belongs to another function (op {op})")
        if op == 245:
            pairs = list(zip(a[2::2], a[3::2])); parents = {b for b in after if name in after[b] and b in dom}
            if {p for _, p in pairs if p in dom} != parents: self.say("a phi does not name the blocks before it")
            for v, p in pairs:
                used(v, p, 1 << 30)
                if self.typeof.get(v) != a[0]: self.say("a phi of another type")
            return
        if op in (59, 247, 246, 249): return
        if op in (81,): ids = a[2:3]
        elif op in (79,): ids = a[2:4]
        elif op in (82,): ids = a[2:4]
        elif op in (61,): ids = a[2:3]
        elif op in (62,): ids = a[:2]
        elif op == 12: ids = a[4:]
        elif op == 251: ids = a[:1]
        elif op == 250: ids = a[:1]
        elif op in range(87, 99): ids = a[2:4]  # what follows is a mask among ids
        elif op == 99: ids = a[:3]
        elif op in range(333, 367): ids = a[2:3]
        elif op in (1, 252, 253, 255, 4416, 5380): ids = ()
        elif op in NO_RESULT: ids = a if op in (254, 228) else ()
        else: ids = a[2:]
        for i in ids: used(i)

    def instruction(self, f, op, a):
        t, say = self.typeof.get, self.say
        if op == 61:
            p = self.pointer(t(a[2]))
            if not p: say("a load from something that is no pointer")
            elif p[1] != a[0]: say("a load of another type than its pointer's")
        elif op == 62:
            p = self.pointer(t(a[0]))
            if not p: say("a store into something that is no pointer")
            elif p[1] != t(a[1]): say("a store of another type than its pointer's")
            elif p[0] in (INPUT, CONSTANT): say("a store into memory that is only read")
        elif op in (65, 66, 67, 70):
            p, to = self.pointer(t(a[2])), self.pointer(a[0])
            if not p or not to: return say("an access chain that starts or ends at something that is no pointer")
            at = p[1]
            for i in a[4:] if op in (67, 70) else a[3:]:
                at = self.step(at, self.values.get(i), "an access chain")
                if at is None: return
            if at != to[1] or p[0] != to[0]: say("an access chain gives another type than what it reaches")
        elif op == 57:
            g = self.functions.get(a[2])
            if not g: return say("a call of something that is no function")
            if a[0] != g["returns"]: say("a call of another type than its function's")
            if [t(i) for i in a[3:]] != [k for _, k in g["parameters"]]: say("a call with arguments of other types than the parameters")
            for i in a[3:]:
                p = self.pointer(t(i))
                if p and p[0] not in (PHYSICAL, CONSTANT) and self.define[i][0] not in (59, 55): say("a pointer to part of a variable is passed to a function")
        elif op == 254:
            if t(a[0]) != f["returns"]: say("a return of another type than its function's")
        elif op == 253:
            if self.types.get(f["returns"], (19,))[0] != 19: say("a function returns nothing where a value is due")
        elif op in FLOAT2 or op in INT2:
            k = self.lanes(a[0]); x, y = self.lanes(t(a[2])), self.lanes(t(a[3]))
            if not k or k != x or k != y or k[0] != ("f" if op in FLOAT2 else "i"): say(f"arithmetic on unlike types (op {op})")
        elif op in SHIFT:
            k, x, y = self.lanes(a[0]), self.lanes(t(a[2])), self.lanes(t(a[3]))
            if not k or k != x or not y or y[0] != "i" or y[2] != k[2]: say("a shift of unlike types")
        elif op in FCMP or op in ICMP or op in LOGIC2:
            k, x, y = self.lanes(a[0]), self.lanes(t(a[2])), self.lanes(t(a[3]))
            if not k or k[0] != "b" or x != y or not x or x[2] != k[2] or x[0] != ("f" if op in FCMP else "i" if op in ICMP else "b"): say(f"a comparison of unlike types (op {op})")
        elif op in CONVERT:
            k, x = self.lanes(a[0]), self.lanes(t(a[2])); want = CONVERT[op]
            if not k or not x or (x[0], k[0]) != want or k[2] != x[2] or (op >= 113 and k[1] == x[1]): say(f"a conversion between types it is not for (op {op})")
        elif op == 124:
            size = lambda q: (lambda l: l and l[0] != "b" and l[1] * l[2])(self.lanes(q)) or (64 if self.pointer(q) else None)
            if size(a[0]) is None or size(a[0]) != size(t(a[2])): say("a bitcast between types of unlike sizes")
        elif op == 169:
            c, k = self.lanes(t(a[2])), self.lanes(a[0])
            if t(a[3]) != a[0] or t(a[4]) != a[0] or not c or c[0] != "b" or (c[2] != 1 and (not k or c[2] != k[2])): say("a select of unlike types")
        elif op in (126, 127, 200, 168):
            k = self.lanes(a[0])
            if t(a[2]) != a[0] and (op in (127, 168) or not k or k != self.lanes(t(a[2]))): say("a negation of another type")
        elif op in (154, 155):
            k = self.lanes(t(a[2]))
            if not k or k[0] != "b" or k[2] < 2: say("any or all of something that is no vector of bool")
        elif op == 81:
            at = t(a[2])
            for i in a[3:]:
                at = self.step(at, i, "an extract")
                if at is None: return
                k = self.types.get(at)
            if at != a[0]: say("an extract gives another type than the part's")
        elif op == 82:
            at = t(a[3])
            for i in a[4:]:
                at = self.step(at, i, "an insert")
                if at is None: return
            if t(a[2]) != at or t(a[3]) != a[0]: say("an insert of another type than the part's")
        elif op == 80:
            kop, ka = self.types.get(a[0], (0, ())); given = [t(i) for i in a[2:]]
            if kop == 23:
                got = [self.lanes(g) for g in given]; k = self.lanes(a[0])
                if None in got or any(g[:2] != k[:2] for g in got) or sum(g[2] for g in got) != k[2] or len(got) < 2: say("a vector is made of the wrong parts")
            elif kop == 24 and given != [ka[1]] * ka[2] or kop == 30 and given != list(ka[1:]) or kop == 28 and (given != [ka[1]] * len(given) or self.values.get(ka[2], len(given)) != len(given)): say("a value is made of the wrong parts")
        elif op == 79:
            x, y, k = self.lanes(t(a[2])), self.lanes(t(a[3])), self.lanes(a[0])
            if not x or not y or not k or x[:2] != k[:2] or y[:2] != k[:2] or len(a) - 4 != k[2] or any(i != 0xFFFFFFFF and i >= x[2] + y[2] for i in a[4:]): say("a shuffle of the wrong parts")
        elif op in range(229, 243):
            p = self.pointer(t(a[2]))
            if not p or p[1] != a[0] or not self.lanes(a[0]) or self.lanes(a[0])[2] != 1: say("an atomic on another type than its pointer's")
        elif op == 228:
            p = self.pointer(t(a[0]))
            if not p or p[1] != t(a[3]): say("an atomic store of another type than its pointer's")

    def size(self, t, member=None):
        """bytes a type takes behind a physical address, or None where that is not fixed"""
        op, a = self.types.get(t, (0, ()))
        if op in (21, 22): return a[1] // 8
        if op == 32: return 8
        if op == 23: s = self.size(a[1]); return s and s * a[2]
        if op == 24:
            stride = (member or {}).get(7); return stride[0] * a[2] if stride else None
        if op == 28:
            stride, n = self.decor.get(a[0], {}).get(6), self.values.get(a[2]); return stride[0] * n if stride and n is not None else None
        if op == 30:
            end = 0
            for i, m in enumerate(a[1:]):
                d = self.members.get(t, {}).get(i, {}); s = self.size(m, d)
                if s is None or 35 not in d: return None
                end = max(end, d[35][0] + s)
            return end
        return None

    def layouts(self):
        seen = set()
        def visit(t, member=None):
            op, a = self.types.get(t, (0, ()))
            if op == 24 and not (member and 7 in member): self.say("a matrix behind an address has no stride")
            if t in seen: return
            seen.add(t)
            if op in (28, 29):
                stride = self.decor.get(t, {}).get(6); s = self.size(a[1])
                if not stride: self.say("an array behind an address has no stride")
                elif s and stride[0] < s: self.say("the elements of an array overlap")
                visit(a[1], member)
            elif op == 30:
                end = 0
                for i, m in enumerate(a[1:]):
                    d = self.members.get(t, {}).get(i, {})
                    if 35 not in d: self.say("a member behind an address has no offset"); continue
                    if d[35][0] < end: self.say("two members of a struct overlap")
                    end = d[35][0] + (self.size(m, d) or 0); visit(m, d)
            elif op == 20: self.say("a bool behind an address")
        for t, (op, a) in list(self.types.items()):
            if op == 32 and a[1] == PHYSICAL and self.types.get(a[2], (0,))[0] == 30: visit(a[2])  # a pointer into a struct takes its layout from there

    def interfaces(self):
        version = self.w[1]; reached = {}
        def used(f):
            if f in reached: return reached[f]
            reached[f] = set(); got = set()
            for body in self.functions[f]["blocks"].values():
                for op, a in body:
                    if op == 57 and a[2] in self.functions: got |= used(a[2])
                    got |= {i for i in a if i in self.globals and op not in (81, 82, 79)}
            reached[f] = got; return got
        for a in self.entries:
            if a[1] not in self.functions: self.say("an entry point without a function"); continue
            n = 2
            while n < len(a) and all((a[n] >> s) & 255 for s in (0, 8, 16, 24)): n += 1
            named = list(a[n + 1:])
            if len(set(named)) != len(named): self.say("an entry point names a variable twice")
            for i in used(a[1]) - set(named):
                if version >= 0x10400 or self.globals[i] in (INPUT, OUTPUT): self.say("an entry point does not name a variable it uses")


def check(data):
    try: return Module(data).check()
    except Bad as e: return [str(e)]


if __name__ == "__main__":
    bad = 0
    for name in sys.argv[1:]:
        for e in check(open(name, "rb").read()): print(f"{name}: {e}"); bad = 1
    sys.exit(bad)
