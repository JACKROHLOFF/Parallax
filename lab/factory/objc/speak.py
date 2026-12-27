"""speak.py: the richer rules (synth.py) as Objective-C: arithmetic, the numbers of a structure, dictionaries put together from several things, a choice by the object's own state. A part of write.py's Writer."""
import re

from explain import Arg, Const, Either, Field, Raise, number
from interface import generics, getter
from synth import CUTS, Asks, Boxed, Composed, Inner, Num, Pairs, Parts, When, flat, needed

OBJECT = ("@", "@?")
WHOLE, SIGNLESS = "cCsSiIqQB", "CSIQ"


class Speaker:
    def no_rule(self, why): raise self.No(why)

    # ---- what an atom speaks of

    def type_there(self, name):
        """The type of one of the object's own properties, wherever it is declared"""
        f = self.fields.get(name) or self.others.get(name)
        if f: return f["t"]
        for c in self.i.above(self.me if self.me in self.i.classes else self.cls):
            for m in self.i.classes[c]["has"] if c in self.i.classes else ():
                if m["k"] == "p" and "class" not in m["is"] and getter(m) == name or m["k"] == "-" and not m["args"] and m["n"] == name: return m["t"]
        self.no_rule(f"nothing declares {name}")

    def ask_of(self, e, t, name):
        """(the expression for a property of what an expression gives, its type)"""
        cls, _ = generics(self.i.real(t))
        has = self.types_in(cls) if cls in self.i.classes else {}
        if name in has: return f"[{e} {name}]", has[name]
        for c in self.i.above(cls) if cls in self.i.classes else ():
            for m in self.i.classes[c]["has"] if c in self.i.classes else ():
                if m["k"] == "p" and "class" not in m["is"] and getter(m) == name or m["k"] == "-" and not m["args"] and m["n"] == name: return f"[{e} {name}]", m["t"]
        self.no_rule(f"no header says that {cls} has {name}")

    def numbers_in(self, t):
        """How many numbers a type holds"""
        s = self.structure(t)
        return sum(self.numbers_in(x[0]) for x in s) if s is not None else 1

    def structure(self, t):
        r = re.sub(r"^(?:const )?(?:struct )?", "", self.i.real(t))
        s = self.i.structs.get(r)
        return s["has"] if s and s["k"] == "struct" and self.i.code(t)[:1] == "{" else None

    def member(self, t, at):
        """(how to come to the number at this place of a structure, its type): (".origin.x", "CGFloat")"""
        s = self.structure(t)
        if s is None: return ("", t) if at == 0 else self.no_rule("a structure that no header shows")
        for kind, name, *_ in s:
            n = self.numbers_in(kind)
            if at < n:
                more, last = self.member(kind, at)
                return f".{name}{more}", last
            at -= n
        self.no_rule("a structure with fewer numbers")

    def reach(self, a, args, types):
        """(the expression for an atom, its type)"""
        if a.k is None: e, t = self.read(a.name), self.type_there(a.name)
        else:
            e, t = args[a.k], types[a.k]
            if a.name: e, t = self.ask_of(e, t, a.name)
        if a.then: e, t = self.ask_of(e, t, a.then)
        if a.at is None: return e, t
        if a.at == "#":
            if self.i.code(t) != "@": self.no_rule("how many there are in something that is no object")
            return f"[{e} {'length' if 'String' in generics(self.i.real(t))[0] or 'Data' in generics(self.i.real(t))[0] else 'count'}]", "NSUInteger"
        if self.i.code(t) == "@": self.no_rule("a number out of an object")
        more, t = self.member(t, a.at)
        return e + more, t

    def figure(self, a, args, types):
        """(the expression for an atom as a number, the code of its type)"""
        e, t = self.reach(a, args, types)
        c = self.i.code(t)
        if c == "@":
            if generics(self.i.real(t))[0] != "NSNumber": self.no_rule("a number out of an object")
            return f"[{e} doubleValue]", "d"
        if len(c) != 1 or c not in WHOLE + "df": self.no_rule("a number of another kind")
        return e, c

    # ---- rules

    def gives(self, r, types):
        """The code of what a rule gives, where that is a number or yes and no"""
        if isinstance(r, Const): return "B" if isinstance(r.x, bool) else "q" if isinstance(r.x, int) else "d"
        if isinstance(r, Asks): return "B"
        if isinstance(r, Field): return self.i.code(self.type_there(r.name))
        if isinstance(r, Arg): return self.i.code(types[r.k])
        if isinstance(r, When): return self.gives(r.no if isinstance(r.yes, Raise) else r.yes, types)
        return "d"

    def composed(self, r, t, args, types, owned=False):
        """A rule of synth.py as an expression of type t; owned: an object with one more reference"""
        c = self.i.code(t)
        keep = (lambda e, how="retain": e if not owned or e == "nil" else f"[{e} {how}]")
        if isinstance(r, Num):
            if c == "@" or len(c) != 1: self.no_rule("a number where something else is wanted")
            return self.arithmetic(r, c, t, args, types)
        if isinstance(r, Inner):
            e, there = self.reach(r.atom, args, types)
            if (self.i.code(there) in OBJECT) != (c in OBJECT): self.no_rule("another type")
            return keep(e, "copy" if self.i.real(t) == "NSString *" else "retain") if c in OBJECT else e
        if isinstance(r, Boxed):
            if c != "@": self.no_rule("a number as an object where none is wanted")
            kind = self.gives(r.rule, types)
            if kind == "@": self.no_rule("a number out of an object")
            how, inner = ("Double", "double") if r.double else ("Bool", "BOOL") if kind == "B" else ("Integer", "NSInteger")
            return keep(f"[NSNumber numberWith{how}: {self.value(r.rule, inner, args, types)}]")
        if isinstance(r, Parts):
            if c[:1] != "{" or self.numbers_in(t) != len(r.rules): self.no_rule("a structure where something else is wanted")
            left = iter(enumerate(r.rules))
            def fill(x):
                if isinstance(x, list): return "{" + ", ".join(map(fill, x)) + "}"
                n, one = next(left)
                return self.value(one, self.member(t, n)[1], args, types)
            return f"({self.words(t)}){fill(r.like)}"
        if isinstance(r, Pairs):
            if c != "@": self.no_rule("a dictionary where something else is wanted")
            rows = [(self.literal(k, "id", 1), self.value(x, "id", args, types), maybe) for k, x, maybe in r.rows]
            if any(maybe for *_, maybe in rows): return keep(f"dictionaryOf({len(rows)}, " + ", ".join(f"{k}, {x}" for k, x, _ in rows) + ")")
            return keep("[NSDictionary dictionaryWithObjectsAndKeys: " + ", ".join(f"{x}, {k}" for k, x, _ in rows) + ", nil]")
        if isinstance(r, Asks):
            if c != "B": self.no_rule("yes or no where something else is wanted")
            said = self.question(r.ask, args, types)
            return self.unless(said) if r.no else said
        if isinstance(r, When):
            if isinstance(r.yes, Raise): return self.value(r.no, t, args, types, owned)  # said before
            if isinstance(r.no, Raise): return self.value(r.yes, t, args, types, owned)
            return f"({self.question(r.ask, args, types)} ? {self.value(r.yes, t, args, types, owned)} : {self.value(r.no, t, args, types, owned)})"
        self.no_rule(repr(r))

    def arithmetic(self, r, c, t, args, types):
        some = [self.figure(a, args, types) for _, a in r.terms]
        whole = all(k in WHOLE for _, k in some)
        def figure(x): return str(int(x)) if x == int(x) and (whole or c in WHOLE and abs(x) < 1e15) else repr(float(x))
        signed = lambda e, k: f"(NSInteger){e}" if k in SIGNLESS and (r.b or 0) < 0 or k in SIGNLESS and any(m < 0 for m, _ in r.terms) else e  # less than nothing is no large number
        cast = lambda e: f"({self.words(t)})({e})" if c in WHOLE and not (whole and r.how in ("+", "max", "min")) else e
        if r.how == "+":
            out = ""
            for (m, _), (e, k) in zip(r.terms, some):
                e = signed(e, k)
                one = e if abs(m) == 1 else f"{figure(abs(m))} * {e}"
                out += (("-" if m < 0 else "") if not out else " - " if m < 0 else " + ") + one
            if r.b: out += f" {'-' if r.b < 0 else '+'} {figure(abs(r.b))}"
            whole = whole and all(m == int(m) for m, _ in r.terms) and (r.b or 0) == int(r.b or 0)
            return cast(out) if not whole and c in WHOLE else out
        (a, _), (b, _) = (some + some)[:2]
        if r.how == "*": return cast(f"{a} * {b}" + (f" * {figure(r.b)}" if r.b != 1 else ""))
        if r.how == "/": return cast(f"{b} != 0 ? (double){a} / {b}" + (f" * {figure(r.b)}" if r.b != 1 else "") + " : 0")
        if r.how in ("max", "min"):
            of = [f"({self.words(t)}){e}" if k != c else e for e, k in some] + ([f"({self.words(t)}){figure(r.b)}"] if r.b is not None else [])
            return f"{r.how.upper()}({', '.join(of)})"
        m = r.terms[0][0]
        e = ("-" if m < 0 else "") + ("" if abs(m) == 1 else f"{figure(abs(m))} * ") + a
        if r.how in CUTS: return f"({r.how}){e if re.fullmatch(r'[a-z]+|\[.*\]|_[a-zA-Z]+', e) else f'({e})'}"
        if r.how == "abs": return f"ABS({e})"
        if whole: return e
        return cast(f"{r.how}({e})")

    @staticmethod
    def unless(said):
        """The opposite of a question"""
        if m := re.fullmatch(r"([^&|?]+) (==|!=|>|<=) ([^&|?]+)", said): return f"{m[1]} { {'==': '!=', '!=': '==', '>': '<=', '<=': '>'}[m[2]]} {m[3]}"
        return f"!{said}" if re.fullmatch(r"\w+|\[[^&|?=<>]*\]|\(.*\)", said) else said[1:] if re.fullmatch(r"!(\w+|\[[^&|?=<>]*\])", said) else f"!({said})"

    def question(self, q, args, types):
        """A question about an atom as a condition"""
        e, t = self.reach(q.atom, args, types)
        c = self.i.code(t)
        thing = c in OBJECT or c == "#" or c[:1] == "^"
        if q.how == "nil":
            if not thing: self.no_rule("is something nil that is no object")
            return f"{e} == {'nil' if c in OBJECT else 'Nil' if c == '#' else 'NULL'}"
        if q.how == "empty":
            if c != "@": self.no_rule("is something empty that is no object")
            return f"[{e} {'length' if 'String' in generics(self.i.real(t))[0] or 'Data' in generics(self.i.real(t))[0] else 'count'}] == 0"
        if hasattr(q.x, "then"):  # another atom
            f, u = self.reach(q.x, args, types)
            if q.how == "same" and c in OBJECT and self.i.code(u) in OBJECT: return f"({e} == {f} || [{e} isEqual: {f}])"
            if len(c) != 1 or len(self.i.code(u)) != 1 or c in OBJECT or self.i.code(u) in OBJECT: self.no_rule("two things of other kinds")
            return f"{e} {'==' if q.how == 'same' else '>'} {f}"
        if isinstance(q.x, bool):
            if c != "B": self.no_rule("yes or no of another kind")
            return e if q.x else self.unless(e)
        if number(q.x):
            if c == "@": e, t = self.figure(q.atom, args, types)[0], "double"
            return f"{e} {'==' if q.how == 'is' else '>'} {self.literal(q.x, t)}"
        if q.how == "is" and c == "@": return f"[{e} isEqual: {self.literal(q.x, 'id', 1)}]"
        self.no_rule("a question of another kind")

    def in_order(self, changes):
        """[(property, rule)] so that no rule reads a property that was changed before it"""
        left, out = list(changes), []
        while left:
            ready = next((x for x in left if not any(x[0] in self.reads_of(r) for g, r in left if g != x[0])), None)
            if ready is None: self.no_rule("two properties that change by each other")
            left.remove(ready); out.append(ready)
        return out

    @staticmethod
    def reads_of(r):
        """The object's own properties that a rule reads"""
        if isinstance(r, Either): return Speaker.reads_of(r.yes) | Speaker.reads_of(r.no)
        return needed(r) if isinstance(r, (Composed, Field)) else {r.name} if type(r).__name__ == "More" else set()
