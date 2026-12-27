"""synth.py: rules that explain.py can't say: arithmetic with numbers and with the parts of a rectangle, structures and dictionaries put together from several things, and a choice by the object's own state.

explain.py tries a few fixed shapes, because three or four answers bear no more: a richer rule would fit them by chance. With hundreds of steps of random histories (learn.py) it wouldn't. So this comes in where the fixed shapes
fail, and asks for proof: a rule has to explain clearly more different cases than it has parts that were chosen to fit.

An atom is something that a case shows: argument 0, argument 0's width, its lineWidth, its frame's height, a property of an argument. A rule here is made of atoms:
  Num     m1 * atom + m2 * atom + b, a product or a quotient of two, the larger or the smaller of two, a rounded one          Parts   a structure, number by number
  Boxed   a number as an object            Pairs   a dictionary with fixed keys, each with a rule; an entry is left out where its rule gives nil
  Asks    the answer to a question about an atom, as yes or no                 When    one rule or another, by a question about an atom"""
import contextlib, itertools, json, math

import explain
from explain import Arg, Const, Field, Raise, Rule, alike, key, number

BLANK = object()


def flat(x):
    """The numbers of a structure one after the other; None if it is something else"""
    if number(x): return [x]
    if isinstance(x, dict) and set(x) == {"f"}: return [{"inf": math.inf, "-inf": -math.inf, "nan": math.nan, "max": 1.7976931348623157e308}.get(x["f"], 0.0)]
    if not isinstance(x, list) or not x: return None
    out = []
    for y in x:
        if (z := flat(y)) is None: return None
        out += z
    return out


def shaped(x, numbers):
    """The same structure as x with these numbers in it"""
    left = iter(numbers)
    fill = lambda y: [fill(z) for z in y] if isinstance(y, list) else next(left)
    return fill(x)


def close(a, b):
    if a == b: return True
    if a != a or b != b: return a != a and b != b
    if math.isinf(a) or math.isinf(b): return False
    return abs(a - b) <= 2e-6 * max(1, abs(a), abs(b))


class Atom:
    """Something that a case shows. k: the number of an argument, or None for the object itself; name: a property (of the object or of the argument), or None for the argument; then: a property of what that one is;
    at: which number of a structure, or "#": how many there are in it"""
    sort = None  # what the headers say it is: ("enum", its name) or ("flags", its name); None for everything else. A style is neither more nor less than a width, and nobody adds one to it
    def __init__(self, k, name=None, at=None, looks=None, then=None): self.k, self.name, self.at, self.looks, self.then = k, name, at, looks, then
    def __repr__(self):
        s = f"its {self.name}" if self.k is None else f"argument {self.k}" + (f"'s {self.name}" if self.name else "")
        return ("the number of " if self.at == "#" else "") + s + (f"'s {self.then}" if self.then else "") + (f"[{self.at}]" if self.at not in (None, "#") else "")
    def inner(self, x, name, label=None):
        """What an object that is told like this says of itself"""
        if x is None or x is BLANK: return x
        if not isinstance(x, dict): return BLANK
        if isinstance(x.get("has"), dict): return x["has"].get(name, BLANK)
        spec = x.get("was", x)
        seen = self.looks(spec) if isinstance(spec, dict) and self.looks else None
        if not seen or name not in seen: return BLANK
        return explain.relabel(seen[name], label) if label else explain.normal(seen[name], -1, [spec])
    def whole(self, case):
        if self.k is None: x = case["before"].get(self.name, BLANK)
        else:
            spec, label = case["args"][self.k]
            x = spec if self.name is None else self.inner(spec, self.name, label)
        return self.inner(x, self.then) if self.then else x
    def of(self, case):
        x = self.whole(case)
        if self.at is None or x is BLANK: return x
        if self.at == "#": return 0 if x is None else len(x) if isinstance(x, (str, list)) else len(next(iter(x.values()))) if isinstance(x, dict) and next(iter(x), "") in ("set", "ordered", "dict") else BLANK
        f = flat(x)
        return f[self.at] if f and self.at < len(f) else BLANK
    def number(self, case):
        x = self.of(case)
        if number(x): return x
        if isinstance(x, bool): return None
        if x is None: return 0 if self.then or self.k is not None and self.name else None  # what nil says
        f = flat(x) if isinstance(x, dict) else None
        return f[0] if f and len(f) == 1 else x["n"] if isinstance(x, dict) and "n" in x and number(x["n"]) else None


class Composed(Rule):
    """What the rules here have in common: say(case) is what macOS would tell; BLANK if the rule doesn't know"""
    def holds(self, told, case):
        x = self.say(told, case)
        return x is not BLANK and (alike(x, case["value"]) or near(x, case["value"]))
    parts = ()
    def echoes(self, cases): return False


def near(a, b):
    """The same but for the last digits of numbers, and for what is told of an object inside another one: only its class"""
    if number(a) and number(b): return close(a, b)
    if isinstance(a, list) and isinstance(b, list): return len(a) == len(b) and all(map(near, a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        if set(b) == {"c"} or set(a) == {"c"}: return a.get("c") == b.get("c")
        if set(a) == set(b) == {"dict"}:  # in whatever order
            x, y = ({key(k): v for k, v in d["dict"]} for d in (a, b))
            return set(x) == set(y) and all(near(x[k], y[k]) for k in x)
        return set(a) == set(b) and all(near(a[k], b[k]) for k in a)
    return alike(a, b)


CUTS = {f"{u}int{b}_t": (b, not u) for b in (8, 16, 32) for u in ("u", "")}


def cut(x, name):
    """What is left of a number in a C type of this size"""
    bits, signed = CUTS[name]; x = math.trunc(x) & ((1 << bits) - 1)
    return x - (1 << bits) if signed and x >> (bits - 1) else x


class Num(Composed):
    """how: + (sum of m * atom, and b), * and / (of two atoms, times b), max, min (of atoms, and of b if there is one), round, floor, ceil, trunc, abs (of one), or a C type that keeps only so many bits (uint8_t...)"""
    def __init__(self, how, terms, b=0): self.how, self.terms, self.b, self.parts = how, terms, b, 1 + (b not in (0, None)) + sum(m not in (1, -1) for m, _ in terms) + (len(terms) > 1)
    def calc(self, xs):
        if any(x is None for x in xs): return None
        h, b = self.how, self.b
        try:
            if h == "+": return sum(m * x for (m, _), x in zip(self.terms, xs)) + b
            if h == "*": return xs[0] * xs[1] * b
            if h == "/": return xs[0] / xs[1] * b if xs[1] else None
            if h in ("max", "min"): return (max if h == "max" else min)([m * x for (m, _), x in zip(self.terms, xs)] + ([b] if b is not None else []))
            x = self.terms[0][0] * xs[0]
            if h in CUTS: return cut(x, h)
            return {"round": lambda: math.floor(x + .5) if x >= 0 else -math.floor(-x + .5), "floor": lambda: math.floor(x), "ceil": lambda: math.ceil(x), "trunc": lambda: math.trunc(x), "abs": lambda: abs(x)}[h]()
        except (OverflowError, ValueError): return None
    def say(self, told, case):
        x = self.calc([a.number(case) for _, a in self.terms])
        return BLANK if x is None else x
    def __repr__(self):
        t = [f"{'' if m == 1 else '-' if m == -1 else f'{m:g} * '}{a}" for m, a in self.terms]
        if self.how == "+": return " + ".join(t) + (f" + {self.b:g}" if self.b else "")
        if self.how in "*/": return f" {self.how} ".join(t) + (f" * {self.b:g}" if self.b != 1 else "")
        return f"{self.how}({', '.join(t)}{f', {self.b:g}' if self.b is not None and self.how in ('max', 'min') else ''})"


class Boxed(Composed):
    def __init__(self, rule, double): self.rule, self.double, self.parts = rule, double, cost(rule)
    def say(self, told, case):
        x = said(self.rule, told, case)
        return BLANK if x is BLANK or not (number(x) or isinstance(x, bool)) else {"n": x, "t": "d"} if self.double else {"n": x}
    def echoes(self, cases): return explain.echo(self.rule, cases)
    def __repr__(self): return f"@({self.rule})"


class Parts(Composed):
    def __init__(self, rules, like): self.rules, self.like, self.parts = rules, like, sum(r.parts for r in rules) if all(isinstance(r, Composed) for r in rules) else 4
    def say(self, told, case):
        xs = [said(r, told, case) for r in self.rules]
        return BLANK if any(not number(x) for x in xs) else shaped(self.like, xs)
    def __repr__(self): return "{" + ", ".join(map(repr, self.rules)) + "}"


class Pairs(Composed):
    def __init__(self, rows): self.rows, self.parts = rows, sum(cost(r) for _, r, _ in rows)  # [(key, rule, may it be left out: where the rule gives nil)]
    def say(self, told, case):
        out = []
        for k, r, maybe in self.rows:
            x = said(r, told, case)
            if x is BLANK: return BLANK
            if x is None:
                if not maybe: return BLANK
                continue
            out.append([k, x])
        return {"dict": out}
    def echoes(self, cases): return any(explain.echo(r, cases) for _, r, _ in self.rows)
    def __repr__(self): return "{" + ", ".join(f"{k}: {r}" for k, r, _ in self.rows) + "}"


class Ask:
    """A question about an atom: is it nil, is it this (x), is it more than this; or about two: are they the same, is one more than the other"""
    def __init__(self, how, atom, x=None): self.how, self.atom, self.x = how, atom, x
    def true(self, case):
        v = self.atom.of(case)
        if v is BLANK: return None
        h = self.how
        if h == "nil": return v is None
        if h == "empty": return v in ("", None) or v == [] or v == {"dict": []}
        if h == "is": return alike(v, self.x) or number(v) and number(self.x) and close(v, self.x)
        if h == "has": return bool(int(v) & self.x) if number(v) else None
        if isinstance(self.x, Atom):
            w = self.x.of(case)
            if w is BLANK: return None
            if h == "same": return alike(v, w)
            if number(v) and number(w): return v > w
            return None
        n = self.atom.number(case)
        return None if n is None else n > self.x
    def __repr__(self): return f"{self.atom} & {self.x}" if self.how == "has" else f"{self.atom} is nil" if self.how == "nil" else f"{self.atom} is empty" if self.how == "empty" else f"{self.atom} {'is' if self.how in ('is', 'same') else '>'} {self.x if isinstance(self.x, Atom) else json.dumps(self.x)[:60]}"


class Asks(Composed):
    parts = 1
    def __init__(self, ask, no=False): self.ask, self.no = ask, no
    def say(self, told, case):
        x = self.ask.true(case)
        return BLANK if x is None else x != self.no
    def __repr__(self): return f"{'not ' if self.no else ''}({self.ask})"


class When(Composed):
    def __init__(self, ask, yes, no): self.ask, self.yes, self.no, self.parts = ask, yes, no, 1 + cost(yes) + cost(no)
    def side(self, case): return {True: self.yes, False: self.no}.get(self.ask.true(case))
    def say(self, told, case):
        r = self.side(case)
        return BLANK if r is None else said(r, told, case)
    def holds(self, told, case):
        r = self.side(case)
        return r is not None and fits(r, told, case)
    def echoes(self, cases): return explain.echo(self.yes, [c for c in cases if self.ask.true(c)]) or explain.echo(self.no, [c for c in cases if not self.ask.true(c)])
    def __repr__(self): return f"({self.yes!r} if {self.ask} else {self.no!r})"


fits = lambda r, told, case: r.holds(told, case)  # unseen.py's, for the rules that are made of others (set by the explainer)


def cost(r): return r.parts if isinstance(r, Composed) else 1 if isinstance(r, (Const, Arg, Field, Raise)) else 2


def said(r, told, case):
    """What a rule gives for a case, as macOS would tell it; BLANK if that can't be known without asking"""
    if isinstance(r, Composed): return r.say(told, case)
    if isinstance(r, Const): return r.x
    if isinstance(r, Field): return case["before"].get(r.name, BLANK)
    if isinstance(r, Arg):
        spec, label = case["args"][r.k]
        return spec if spec is None or isinstance(spec, (bool, int, float)) else {"is": label} if r.how == explain.SAME else explain.form(spec)
    return BLANK


def bits(some):
    """Which of them are true, as the bits of one number"""
    out = 0
    for n, x in enumerate(some):
        if x: out |= 1 << n
    return out


def blank(x): return x in (None, 0, False, "", []) or x == {"dict": []}


class Board:
    """What a number of cases show, laid out once for everything that is asked about them. Each candidate for an explanation is the set of cases that it explains, each question about an object the set of cases where the
    answer is yes, both as the bits of one number: whether two halves explain everything is one step for the machine, however many cases there are."""
    TESTS, PAIRS = 400, 26

    def __init__(self, synth, cases):
        self.s, self.cases, self.n, self.all = synth, cases, len(cases), (1 << len(cases)) - 1
        self.atoms = synth.atoms(cases)
        for a in self.atoms: a.sort = synth.sorts(a)
        self.cells = [[a.of(c) for c in cases] for a in self.atoms]
        names = {}
        name = lambda x: -1 if x is BLANK else names.setdefault(key(x), len(names))
        self.names, self.name = names, name
        self.keys = [[name(x) for x in row] for row in self.cells]
        self.varies = [len(set(k)) > 1 for k in self.keys]
        self.numbers = [[a.number(c) for c in cases] if any(number(x) or isinstance(x, dict) and ("f" in x or "n" in x) for x in row) else None for a, row in zip(self.atoms, self.cells)]
        self.asked = None
        self.memo = {}

    def far(self, k):
        """How far-fetched it is to speak of this atom: what was given is near, a property of an object that the object keeps is far"""
        a = self.atoms[k]
        return (a.k is None) + (a.name is not None and a.k is not None) + 2 * (a.then is not None) + (a.at is not None)

    # ---- questions

    def tests(self):
        """[(cost, set of cases, question, the number of the atom)], each set once, the simplest question for it"""
        if self.asked is None:
            seen, out = {}, []
            def put(cost, k, q, yes):
                b = bits(yes)
                if b in (0, self.all) or seen.get(b, 99) <= cost: return
                if b in seen: out[:] = [x for x in out if x[1] != b]
                seen[b] = cost; out.append((cost, b, q, k))
            numeric = []
            for k, a in enumerate(self.atoms):
                if not self.varies[k] or -1 in self.keys[k]: continue
                row, d = self.cells[k], self.far(k)
                kinds = {}
                for x, n in zip(row, self.keys[k]): kinds.setdefault(n, x)
                values = list(kinds.values())
                if any(x is None for x in values): put(2 + d, k, Ask("nil", a), [x is None for x in row])
                if any(blank(x) and not number(x) and not isinstance(x, bool) and x is not None for x in values): put(2 + d, k, Ask("empty", a), [x is None or x in ("", []) or x == {"dict": []} for x in row])
                if all(isinstance(x, bool) for x in values): put(2 + d, k, Ask("is", a, True), row)
                elif a.sort and all(number(x) for x in values):
                    if a.sort[0] == "flags":
                        for bit in range(32):
                            put(2 + d, k, Ask("has", a, 1 << bit), [int(x) >> bit & 1 for x in row])
                    for x in sorted(values)[:40]: put(2 + d, k, Ask("is", a, x), [y == x for y in row])
                elif all(number(x) for x in values):
                    numeric.append(k)
                    put(2 + d, k, Ask("is", a, 0), [x == 0 for x in row]); put(2 + d, k, Ask("more", a, 0), [x > 0 for x in row])
                    for x in sorted(values)[:16]:
                        if len(values) <= 16: put(3 + d + (x != 1), k, Ask("is", a, x), [y == x for y in row])
                        put(5 + d, k, Ask("more", a, x), [y > x for y in row])
                elif len(values) <= 16:
                    for n, x in kinds.items():
                        if isinstance(x, str) or isinstance(x, dict) and ("const" in x or "class" in x): put(3 + d, k, Ask("is", a, x), [y == n for y in self.keys[k]])
            for i, j in itertools.permutations(sorted(numeric, key=self.far)[:14], 2): put(3 + max(self.far(i), self.far(j)), i, Ask("more", self.atoms[i], self.atoms[j]), [x > y for x, y in zip(self.cells[i], self.cells[j])])
            whole = [k for k in range(len(self.atoms)) if self.varies[k] and -1 not in self.keys[k] and self.atoms[k].at is None][:24]
            for i, j in itertools.combinations(whole, 2):
                if self.atoms[i].sort != self.atoms[j].sort: continue
                put(3 + max(self.far(i), self.far(j)), i, Ask("same", self.atoms[i], self.atoms[j]), [x == y for x, y in zip(self.keys[i], self.keys[j])])
            out.sort(key=lambda t: t[0]); self.asked = out[:self.TESTS]
        return self.asked

    # ---- candidates

    def terms(self, want, F, leave):
        """[(cost, set of cases that it explains, rule)] for what macOS said (want; only the cases in F count)"""
        rows = [n for n in range(self.n) if F >> n & 1]
        out, first = [], want[rows[0]]
        names = [self.name(want[n]) if F >> n & 1 else -2 for n in range(self.n)]
        for x in dict.fromkeys(names[n] for n in rows):
            v = next(want[n] for n in rows if names[n] == x); b = bits(y == x for y in names)
            if isinstance(v, dict) and "is" in v: continue
            if not blank(v) and explain.echo(Const(v), [self.cases[n] for n in rows if b >> n & 1]): continue
            out.append((1 if blank(v) else 3, b, Raise(v) if isinstance(v, dict) and "x" in v else Const(v)))
        for k in range(len(self.cases[0]["args"])):
            for how in (explain.SAME, explain.COPY):
                b = bits(F >> n & 1 and self.s.told.handed(want[n], *self.cases[n]["args"][k]) in ((explain.SAME, explain.COPY) if how == explain.COPY else (explain.SAME,)) for n in range(self.n))
                if b and (how == explain.SAME or b != out[-1][1] or not isinstance(out[-1][2], Arg)): out.append((1, b, Arg(k, how)))
        numeric = all(number(want[n]) for n in rows)
        for k, a in enumerate(self.atoms):
            if a.k is None and a.name in leave: continue
            b = bits(x == y for x, y in zip(self.keys[k], names))
            if not numeric and a.at is None and a.name is not None and b != F:  # the same object, told in more or less depth
                b |= bits(F >> n & 1 and x is not BLANK and isinstance(x, dict) and isinstance(want[n], dict) and near(x, want[n]) for n, x in enumerate(self.cells[k]))
            if not b: continue
            rule = Num("+", [(1, a)]) if a.at is not None or a.then else Field(a.name) if a.k is None else self.s.x.part(a.k, a.name) if a.name else None
            if rule is None: continue
            if a.then and a.at is None and not numeric: rule = Inner(a)
            out.append((1 + self.far(k), b, rule))
        if numeric: out += self.numeric(want, rows, F, leave)
        elif all(isinstance(want[n], bool) for n in rows):
            for cost, b, q, k in self.tests():
                if self.atoms[k].k is None and self.atoms[k].name in leave or isinstance(q.x, Atom) and q.x.k is None and q.x.name in leave: continue
                yes = bits(F >> n & 1 and want[n] for n in range(self.n))
                right = ~(b ^ yes) & F
                out.append((cost, right, Asks(q))); out.append((cost, F & ~right, Asks(q, True)))
        return out

    def numeric(self, want, rows, F, leave):
        out, y = [], want
        xs = [(self.far(k), k, self.numbers[k]) for k, a in enumerate(self.atoms) if self.numbers[k] is not None and self.varies[k] and not a.sort and not (a.k is None and a.name in leave)]
        xs = [(d, k, x) for d, k, x in sorted(xs, key=lambda t: t[0]) if all(x[n] is not None and x[n] == x[n] and not math.isinf(x[n]) for n in rows)]
        if any(y[n] != y[n] for n in rows): return out
        good = lambda f: bits(F >> n & 1 and close(f(n), y[n]) for n in range(self.n))
        for d, k, x in xs:
            a = self.atoms[k]
            b = good(lambda n: x[n])
            if b and isinstance(self.cells[k][rows[0]], dict): out.append((2 + d, b, Num("+", [(1, a)])))
            for how in ("trunc", "floor", "ceil", "round", "abs"):
                r = Num(how, [(1, a)]); g = good(lambda n: r.calc([x[n]]))
                if g & ~b: out.append((3 + d, g, r))
            if all(isinstance(want[n], int) for n in rows):
                for how in CUTS:
                    if (g := good(lambda n: cut(x[n], how))) & ~b: out.append((3 + d, g, Num(how, [(1, a)])))
            votes, order = {}, sorted(rows, key=lambda n: x[n])
            for step in (1, 2, 5):
                for i, j in list(zip(order, order[step:]))[:40]:
                    if x[i] == x[j]: continue
                    m = round((y[j] - y[i]) / (x[j] - x[i]), 7)
                    if not m or math.isinf(m) or m != m: continue
                    c = round(y[i] - m * x[i], 6); votes[m, c] = votes.get((m, c), 0) + 1
            for (m, c), v in sorted(votes.items(), key=lambda t: -t[1])[:4]:
                if m == 1 and not c: continue
                g = good(lambda n: m * x[n] + c)
                if len({x[n] for n in rows if g >> n & 1}) >= (2 if m == -1 and not c else 3): out.append((2 + d + (m != -1) * 2 + bool(c) * 2, g, Num("+", [(int(m) if m == int(m) else m, a)], int(c) if c == int(c) else c)))
        if any(b == F for _, b, _ in out) or len(rows) < 4: return out
        for (d, i, u), (e, j, v) in itertools.combinations(xs[:self.PAIRS], 2):
            a, b_ = self.atoms[i], self.atoms[j]
            for p, q in ((1, 1), (1, -1), (-1, 1), (-1, -1), (.5, .5), (1, .5), (.5, 1), (.5, -.5), (-.5, .5), (1, -.5), (-.5, 1), (1, 2), (2, 1), (1, -2), (-2, 1)):
                c = y[rows[0]] - p * u[rows[0]] - q * v[rows[0]]
                if close(p * u[rows[1]] + q * v[rows[1]] + c, y[rows[1]]) and (g := good(lambda n: p * u[n] + q * v[n] + c)) == F: out.append((5 + d + e + bool(abs(c) > 1e-7) * 2, g, Num("+", [(p, a), (q, b_)], 0 if abs(c) < 1e-7 else round(c, 7))))
            for how, f in (("max", max), ("min", min)):
                if (g := good(lambda n: f(u[n], v[n]))) == F: out.append((4 + d + e, g, Num(how, [(1, a), (1, b_)], None)))
            at = next((n for n in rows if u[n] * v[n]), None)
            if at is None or not y[at]: continue
            m = y[at] / (u[at] * v[at])
            if (g := good(lambda n: u[n] * v[n] * m)) == F: out.append((4 + d + e + (abs(m - 1) > 1e-7) * 2, g, Num("*", [(1, a), (1, b_)], round(m, 9))))
            for (s, x, h), (t, z, w) in (((i, u, a), (j, v, b_)), ((j, v, b_), (i, u, a))):
                if not all(z[n] for n in rows): continue
                m = y[at] * z[at] / x[at]
                if (g := good(lambda n: x[n] / z[n] * m)) == F: out.append((4 + d + e + (abs(m - 1) > 1e-7) * 2, g, Num("/", [(1, h), (1, w)], round(m, 9))))
        return out

    # ---- a rule for all cases in F

    def solve(self, want, F=None, leave=frozenset(), deep=3):
        """(cost, rule) for these answers, or None. want: BLANK where nobody knows"""
        F = (self.all if F is None else F) & bits(x is not BLANK for x in want)
        if not F: return None
        some = self.terms(want, F, leave)
        some += self.taken_apart(want, F, leave, deep)
        some.sort(key=lambda t: t[0])
        kept, seen = [], set()
        for c, b, r in some:
            b &= F
            if b and b not in seen: seen.add(b); kept.append((c, b, r))
        tests = [t for t in self.tests() if not (self.atoms[t[3]].k is None and self.atoms[t[3]].name in leave or isinstance(t[2].x, Atom) and t[2].x.k is None and t[2].x.name in leave)]
        every = 0
        for _, b, _ in kept: every |= b
        if F & ~every: return None  # a case that nothing explains: no question helps
        known = {}
        def leaf(G):
            if G not in known: known[G] = next(((c, r) for c, b, r in kept if b & G == G), None)
            return known[G]
        def tree(G, deep, most):
            """The explanation that covers most of G, a question that keeps what it doesn't explain on the other side, and a rule for that side"""
            if (best := leaf(G)) or not deep or G.bit_count() < 3: return best
            wide = sorted((((b & G).bit_count(), -c, k) for k, (c, b, _) in enumerate(kept) if (b & G).bit_count() > 1), reverse=True)[:14]
            ways, seen = [], set()
            for _, _, k in wide:
                c, b, r = kept[k]; left = G & ~b
                for cost, t, q, _ in tests:
                    yes = G & t; no = G ^ yes
                    if not yes or not no: continue
                    if not left & yes: side, rest, turned = yes, no, False
                    elif not left & no: side, rest, turned = no, yes, True
                    else: continue
                    if (side, k) in seen or cost + c + 1 >= most: continue
                    seen.add((side, k)); ways.append((cost + c + 3 * ((rest & ~left).bit_count() > 0) * (not leaf(rest)), rest.bit_count(), len(ways), side, rest, turned, c, r, cost, q))
            ways.sort(key=lambda w: w[:3])
            for _, _, _, side, rest, turned, c, r, cost, q in ways[:{3: 30, 2: 12, 1: 60}.get(deep, 30)]:
                if best and cost + c + 1 >= best[0] or not self.proven(side, r, q): continue
                x = tree(rest, deep - 1, (best[0] if best else most) - cost - c)
                if x is None or not self.proven(rest, x[1], q): continue
                if (total := cost + c + x[0]) < (best[0] if best else most): best = total, When(q, x[1], r) if turned else When(q, r, x[1])
            return best
        return tree(F, deep, 40)

    def proven(self, G, r, q):
        """Does this side of a question have enough behind it? One case is enough where nothing was given and nothing comes of it"""
        n = G.bit_count()
        return n >= 2 or isinstance(r, Const) and blank(r.x) and q.how in ("nil", "empty") or isinstance(r, When)

    def taken_apart(self, want, F, leave, deep):
        """Answers that have parts: a rule for each part, over the cases where there are any"""
        rows = [n for n in range(self.n) if F >> n & 1]
        some = [n for n in rows if want[n] is not None]
        if len(some) < 2: return []
        first, G = want[some[0]], bits(F >> n & 1 and want[n] is not None for n in range(self.n))
        part = lambda f: [f(want[n]) if G >> n & 1 else BLANK for n in range(self.n)]
        if isinstance(first, dict) and "n" in first and all(isinstance(want[n], dict) and "n" in want[n] for n in some) and len({want[n].get("t") for n in some}) == 1:
            r = self.solve(part(lambda v: v["n"]), G, leave, 1)
            return [(r[0] + 1, G, Boxed(r[1], first.get("t") == "d"))] if r and not isinstance(r[1], Const) else []
        if isinstance(first, list) and (f := flat(first)) and all(isinstance(want[n], list) and len(flat(want[n]) or ()) == len(f) for n in some):
            if len({self.name(want[n]) for n in some}) < 2: return []
            rules = []
            for k in range(len(f)):
                r = self.solve(part(lambda v: flat(v)[k]), G, leave, min(deep, 1))
                if r is None: return []
                rules.append(r)
            return [(1 + sum(r[0] for r in rules), G, Parts([r[1] for r in rules], first))] if not all(isinstance(r[1], Const) for r in rules) else []
        if isinstance(first, dict) and "dict" in first and all(isinstance(want[n], dict) and "dict" in want[n] for n in some):
            dicts, rows_, total = {n: {key(k): (k, v) for k, v in want[n]["dict"]} for n in some}, [], 1
            for k in dict.fromkeys(x for d in dicts.values() for x in d):
                name = next(d[k][0] for d in dicts.values() if k in d)
                if not isinstance(name, str): return []
                r = self.solve([(dicts[n][k][1] if k in dicts[n] else None) if n in dicts else BLANK for n in range(self.n)], G, leave, min(deep, 2))
                if r is None: return []
                rows_.append((name, r[1], any(k not in d for d in dicts.values()))); total += r[0]
            return [(total, G, Pairs(rows_))] if rows_ and any(not isinstance(r, Const) for _, r, _ in rows_) else []
        if G != F or isinstance(first, (dict, list)):  # objects: the fixed shapes know how they are made
            r = self.s.x.simple([{**self.cases[n], "value": want[n]} for n in some])
            if r is not None and not isinstance(r, (Const, Arg, Field)) and not explain.echo(r, [{**self.cases[n], "value": want[n]} for n in some]): return [(4, G, r)]
        return []


class Follows:
    """What of an object follows from the rest of it: {property that nobody can set: rule over the other ones}, each worked out when somebody asks for it. All share one board: a few states in which each value of each property
    is there twice; every other state tries to refute the rule, and one that does joins the board. A property that follows from one that follows from it isn't taken."""
    MOST, VALUES, ALL = 160, 8, 1200

    def __init__(self, synth, states, names, moves, about=contextlib.nullcontext):
        self.s, self.names, self.moves, self.rules, self.about = synth, names, moves, {}, about
        self.cases = [{"args": [], "before": now} for now in (states if len(states) <= self.ALL else states[::len(states) // self.ALL + 1])]
        self.values, self.some, count, kinds = {g: set() for g in names}, [], {}, {}
        for c in self.cases:
            new = False
            for g, v in c["before"].items():
                k = g, key(v)
                if k not in count:
                    if len(kinds.setdefault(g, [])) >= self.VALUES: continue
                    kinds[g].append(k); count[k] = 0
                    if g in self.values: self.values[g].add(k[1])
                if count[k] < 2: new = True
                count[k] += 1
            if new and len(self.some) < self.MOST: self.some.append(c)
        self.board = None

    def get(self, g, default=None):
        if g not in self.rules:
            self.rules[g] = None
            if g in self.values and len(self.values[g]) > 1:
                with self.about(): self.rules[g] = self.find(g)
        return self.rules[g] if self.rules[g] is not None else default

    def items(self): return [(g, r) for g in self.names if (r := self.get(g)) is not None]

    def reaches(self, g, seen=None):
        """All properties that a property follows from, over others that follow too"""
        seen = set() if seen is None else seen
        for h in needed(self.rules.get(g)):
            if h not in seen: seen.add(h); self.reaches(h, seen)
        return seen

    def find(self, g):
        have = [c for c in self.cases if g in c["before"]]
        if len(have) < 4: return None
        leave = frozenset({g} | {h for h, r in self.rules.items() if r is not None and g in self.reaches(h)})
        for _ in range(8):
            if self.board is None: self.board = Board(self.s, self.some)
            got = self.board.solve([c["before"].get(g, BLANK) for c in self.some], None, leave, 2)
            if got is None: return None
            r = got[1]
            bad = [c for c in have if not self.s.fits(r, {**c, "value": c["before"][g]})]
            if not bad: break
            self.some, self.board = self.some + bad[::max(1, len(bad) // 6)][:6], None
        else: return None
        return r if self.proven(g, r, got[0], have) else None

    def proven(self, g, r, price, have):
        """A rule has to explain more than it cost: how many different things did it read, and how often did the property change, each time as the rule says? States that differ in something else prove nothing"""
        read = sorted(needed(r))
        inputs = len({key([c["before"].get(h) for h in read]) for c in have})
        return not isinstance(r, Const) and (inputs >= price + 2 or self.moves.get(g, 0) >= max(3, price - 1))


def needed(rule):
    """The object's own properties that a rule reads"""
    if isinstance(rule, Field): return {rule.name}
    if isinstance(rule, Atom): return {rule.name} if rule.k is None else set()
    out = set()
    for v in vars(rule).values() if isinstance(rule, (Composed, Ask)) else ():
        for x in v if isinstance(v, (list, tuple)) else [v]:
            for y in x if isinstance(x, (list, tuple)) else [x]: out |= needed(y)
    return out


class Inner(Composed):
    """A property of an object that the object keeps, as it is"""
    parts = 1
    def __init__(self, atom): self.atom = atom
    def say(self, told, case): return self.atom.of(case)
    def __repr__(self): return repr(self.atom)


class Synth:
    """The richer rules. A few cases find a rule, all the others try to refute it, and what does is taken in"""
    MOST = 48

    def __init__(self, explainer): self.x, self.told, self.looks, self.boards = explainer, explainer.told, explainer.looks, []
    sorts = staticmethod(lambda atom: None)  # what the headers say of an atom, for the class that is looked at (write.py's Known sets it)

    def atoms(self, cases):
        """All atoms that the cases have"""
        out, some = [], cases[:40]
        def add(k, name, values, deep):
            """One thing and what it is made of"""
            then = (lambda at=None, then=None: Atom(k, name, at, self.looks, then))
            out.append(then())
            size = {len(f) for v in values if isinstance(v, list) and (f := flat(v))}
            if len(size) == 1: out.extend(then(n) for n in range(size.pop()))
            elif any(isinstance(v, (str, list)) or isinstance(v, dict) and next(iter(v), "") in ("set", "ordered", "dict") for v in values): out.append(then("#"))
            if not deep: return
            inside = {}
            for v in values:
                if not isinstance(v, dict): continue
                has = v["has"] if isinstance(v.get("has"), dict) else self.looks(v.get("was", v)) if isinstance(v.get("was", v), dict) and "on" in v.get("was", v) else None
                for g, x in (has or {}).items(): inside.setdefault(g, []).append(x)
            for g, xs in list(inside.items())[:24]:
                out.append(then(None, g))
                size = {len(f) for x in xs if isinstance(x, list) and (f := flat(x))}
                if len(size) == 1: out.extend(then(n, g) for n in range(size.pop()))
        for k in range(len(cases[0]["args"])):
            specs = [c["args"][k][0] for c in some]
            add(k, None, specs, False)
            for g in dict.fromkeys(g for s in specs if isinstance(s, dict) and "on" in s for g in self.looks(s) or {}):
                add(k, g, [x for s in specs if isinstance(s, dict) and "on" in s for x in [(self.looks(s) or {}).get(g)] if x is not None], False)
        names = dict.fromkeys(g for c in some for g in c["before"])
        for g in names: add(None, g, [c["before"][g] for c in some if g in c["before"]], len(names) < 70)
        return out

    def different(self, cases):
        """How many cases are really different ones"""
        return len({key([[a for a, _ in c["args"]], c["before"], c["value"]]) if len(c["before"]) < 60 else key([[a for a, _ in c["args"]], c["value"]]) for c in cases})

    def board(self, cases):
        """The same cases are asked about many properties: what they show is laid out once"""
        ids = tuple((id(c["args"]), id(c["before"]) if c["before"] else 0) for c in cases)
        for k, b in self.boards:
            if k == ids: return b
        b = Board(self, cases)
        self.boards = [(ids, b), *self.boards[:7]]
        return b

    def find(self, cases, self_too=False, leave=frozenset(), deep=3):
        """The rule, if there is one with enough different cases behind it for what it costs"""
        cases = [c for c in cases if not (isinstance(c["value"], dict) and ("varies" in c["value"] or "none" in c["value"]))]
        if len(cases) < 3 or self.x.nested: return None
        have = self.different(cases)
        if have < 3: return None
        some = cases if len(cases) <= self.MOST else cases[::len(cases) // 32][:32]
        ids = set(map(id, some))
        for _ in range(10):
            got = self.board(some).solve([c["value"] for c in some], None, leave, deep)
            if got is None: return None
            cost_, r = got
            bad = [c for c in cases if id(c) not in ids and not self.fits(r, c)]
            if not bad: break
            bad = bad[::max(1, len(bad) // 8)][:8]
            some = some + bad; ids |= set(map(id, bad))
        else: return None
        if have < 1.2 * cost_ or explain.echo(r, cases): return None
        return r

    def fits(self, r, case):
        try: return bool(fits(r, self.told, case))
        except (KeyError, IndexError): return False
