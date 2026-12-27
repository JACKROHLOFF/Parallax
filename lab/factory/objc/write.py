"""write.py FRAMEWORK [FOLDER]: writes the classes of a framework from what macOS answered (learned/FRAMEWORK.jsonl.xz) and from the names and types of its public interface: headers, implementations and
constants as Darling's sources have them (manual retain and release, instance variables in the @interface, accessors written out or synthesized by name).

Every method is one of these, and the report says which:
  real     a rule gives every answer macOS gave (explain.py)              declared  a plain property that macOS could not be asked about: as its declaration says
  constant macOS gave the same every time it was asked, and so does this: it may give something else where nobody asked
  silent   macOS shows no result and no change; so does this              hand      written by hand: edges/FRAMEWORK/CLASS.m, one method after another
  open     macOS answered, but no simple rule gives the answers           unseen    macOS could not be asked (no object, or an argument nobody knows how to make)
Left out: idle, lacking, absent (each with its reason), and what makes one of Darling's own tests fail (out: out.tsv, found by blame.py).
The last two do nothing, say so when they are called, and give an error where there is a place for one: they never claim to have done something."""
import collections, contextlib, json, os, re, sys, textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE)]
import synth
import speak
from synth import Composed, When
from ask import LEARNED, NO_CALL, Asker, learned, read
from explain import COPY, SAME, Altered, Arg, Const, Count, Each, Either, Explainer, Field, Format, Item, ListOf, More, New, Part, Raise, Self, Table, Told, Way, alike, echo, evaluate, key, normal, steps_of
from interface import Interface, generics, getter, parts, plain, setter

LICENSE = """/*
 This file is part of Darling.

 Copyright (C) 2026 Darling Developers

 Darling is free software: you can redistribute it and/or modify
 it under the terms of the GNU General Public License as published by
 the Free Software Foundation, either version 3 of the License, or
 (at your option) any later version.

 Darling is distributed in the hope that it will be useful,
 but WITHOUT ANY WARRANTY; without even the implied warranty of
 MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 GNU General Public License for more details.

 You should have received a copy of the GNU General Public License
 along with Darling.  If not, see <http://www.gnu.org/licenses/>.
*/
"""
OUT = {tuple(l.split("\t")[1:3]): l.split("\t")[3] for l in (HERE / "out.tsv").read_text().splitlines() if l and l[0] != "#"} if (HERE / "out.tsv").exists() else {}  # (class, ±selector): the test that fails with it (blame.py)
KEYWORDS = set("auto break case char const continue default do double else enum extern float for goto if inline int long register return short signed sizeof static struct switch typedef union unsigned void volatile while id self super in out inout bycopy byref oneway class protocol interface end implementation YES NO nil NULL".split())
OBJECT = ("@", "@?")


NO_WRITE = re.compile(r"(retain|release|autorelease|retainCount|dealloc|finalize|zone|alloc|allocWithZone:|new|copy|mutableCopy|copyWithZone:|mutableCopyWithZone:|class|superclass|self|load|initialize|hash|isEqual:|isProxy|description|debugDescription|encodeWithCoder:|initWithCoder:|isKindOfClass:|isMemberOfClass:|conformsToProtocol:|respondsToSelector:|performSelector.*)$")  # NSObject's, and what other parts of this file write


PROTOCOLS = set()  # names of protocols that aren't names of classes too (Known fills it)


class No(Exception):
    """A rule that can't be written down"""


def words(t):
    """A type as an implementation writes it: without nullability and without a class's parameters (protocols that it is said to take up stay)"""
    t = plain(t)
    if "(^" in t or "(*" in t: return t
    if "<" in t:
        a = t.index("<"); deep, b = 0, a
        while b < len(t):
            deep += (t[b] == "<") - (t[b] == ">"); b += 1
            if not deep: break
        head, inner = t[:a].split(), t[a + 1:b - 1]
        if head[-1:] not in (["id"], ["Class"]) and not all(x.strip() in PROTOCOLS for x in inner.split(",")): t = t[:a].rstrip() + (" " if t[b:].lstrip().startswith("*") else "") + t[b:].lstrip()
    return re.sub(r"\s*\bconst$", "", t)


def declare(t, name):
    """type and name of a variable, also for blocks, functions and arrays"""
    if m := re.match(r"(.*?\((?:\^|\*))\s*(\)\s*\(.*\))$", t): return f"{m[1]}{name}{m[2]}"
    if m := re.match(r"(.*?)\s*(\b_Nullable)?\s*((?:\[\d*\])+)$", t): return f"{m[1]} {name}{m[3].replace('[', '[_Nullable ', 1).replace(' ]', ']') if m[2] else m[3]}"
    return (t + ("" if t.endswith("*") else " ") + name).rstrip()


def text(s): return '"' + "".join({'"': '\\"', "\\": "\\\\", "\n": "\\n", "\t": "\\t", "\r": "\\r"}.get(c, c if 32 <= ord(c) < 127 else "".join(f"\\{b:03o}" for b in c.encode("utf-8", "surrogatepass"))) for c in s) + '"'


def dark(x): return isinstance(x, dict) and ("varies" in x or "none" in x or "deep" in x)  # macOS doesn't say what it is


def given(x, steps):
    """What a property said, in the words in which an argument is given; {"unknown": 1} for an object that nobody can make from what it said"""
    if isinstance(x, list): return [given(v, steps) for v in x]
    if not isinstance(x, dict): return x
    if "is" in x:
        s = normal(x, -1, steps)
        return s["was"] if "was" in s else {"unknown": 1}
    if "data" in x:
        try: return {"data": bytes.fromhex(x["hex"]).decode()} if len(x["hex"]) == 2 * x["data"] else {"unknown": 1}
        except UnicodeDecodeError: return {"unknown": 1}
    if x.get("c") == "NSAttributedString" and "text" in x: return {"text": x["text"]}
    if "error" in x and "code" in x: return {"error": [x["error"], x["code"]]}
    if "set" in x or "ordered" in x: return {k: [given(v, steps) for v in some] for k, some in x.items() if k in ("set", "ordered")}
    if "dict" in x: return {"dict": [[given(a, steps), given(b, steps)] for a, b in x["dict"]]}
    return x if set(x) & {"n", "date", "url", "uuid", "null", "class", "sel"} else {"unknown": 1}


def as_given(x, args):
    """Words of one step for what it was given (@.k), said so that every step can read them: by how that was made"""
    if isinstance(x, list): return [as_given(v, args) for v in x]
    if not isinstance(x, dict): return x
    if "is" not in x: return {k: as_given(v, args) for k, v in x.items()} if "was" not in x else x
    at = x["is"].split(".")
    if at[0] != "@" or not all(a.isdigit() for a in at[1:]) or len(at) < 2: return x
    s = [a for a, _ in args]
    for a in at[1:]:
        if isinstance(s, dict): s = s.get("set") or s.get("ordered") or s.get("args") or []
        if not isinstance(s, list) or int(a) >= len(s): return x
        s = s[int(a)]
    return {"was": s}


def told(rule): return key(rule.x) if isinstance(rule, Const) else repr(rule)


def same_as(idle, lines):
    """Does a method that always gives the same say what Darling's own idle one says already?"""
    said = lines[-2].strip().removeprefix("return ").rstrip(";") if len(lines) > 2 else ""
    return said in ("YES", "1") if idle == "constant 1" else said == idle.split(" ")[1] if idle.startswith("constant ") else said in ("NO", "nil", "Nil", "NULL", "0", "0.0")


class Known:
    """What macOS said of all frameworks that were asked: constants, what an object looks like that was made in a certain way, and the rules by which it was made"""
    def __init__(self, interface):
        self.i, self.constants, self.made, self.like, self.sessions, self.rules = interface, {}, {}, collections.defaultdict(list), {}, {}
        self.by = collections.defaultdict(lambda: collections.defaultdict(list))
        self.askers, self.looked = {}, {}
        self.follow, self.now, self.moves, self.typed = {}, {}, {}, {}
        self.rows = collections.defaultdict(list)  # {(class, selector): [a step of a random history: what was given, the state before, what came of it]} (learn.py)
        PROTOCOLS.update(set(interface.protocols) - set(interface.typedefs) - set(interface.classes))
        for f in sorted(LEARNED.glob("*.jsonl.xz")):
            w = f.name.split(".")[0]
            _, sessions = learned(w)
            self.sessions[w] = sessions
            for s in sessions:
                if s["c"]: self.by[s["c"]][s["q"]].append(s)
                if s["q"] == "const":
                    for x in s["said"]: self.constants.update({k: v for k, v in x.items() if not (isinstance(v, dict) and "none" in v)})
                if s["q"].startswith("make") and s["q"] != "make again" and not s.get("end") and s["said"] and isinstance(s["said"][-1], dict):
                    step = s["steps"][0]
                    how = {"on": step["on"], **({"make": 1} if step["do"] == "new" else {}), "sel": step["sel"], "args": step.get("args", [])}
                    if isinstance(s["said"][0], dict) and "has" in s["said"][0]:
                        self.made[key(how)] = s["said"][-1]
                        self.like[s["c"]].append((how, s["said"][0]["has"]))
        if os.environ.get("FOUND") != "0":
            for f in sorted((LEARNED / "found").glob("*.jsonl.xz")): self.learn(read(f)[1])
        self.told = Told(self.constants, self.looks)
        self.explainer = Explainer(self.told, self.looks, self.makers, lambda t: None if self.i.code(t) in OBJECT or self.i.code(t)[0] in "^*#:" else False if self.i.code(t) == "B" else 0)

    def learn(self, sessions):
        """Takes random histories in: each step is one more example for the rule of what was called. Gives the classes that have new ones"""
        new = set()
        for s in sessions:
            for kind, cls, sel, args, before, said, after in steps_of(s):
                self.rows[cls, ("make " if kind == "make" else "") + sel].append({"args": args, "said": said, "before": before, "after": after}); new.add(cls)
        for c in new: self.rules.pop(c, None); self.follow.clear(); self.now.clear()
        return new

    def states(self, cls):
        """What objects of this class (and of those below it) said of themselves, in every session and history: [{property: value}], no two alike; what an object was given is told by how it was made"""
        if cls not in self.now:
            out, seen, moves = [], set(), collections.Counter()
            def put(now):
                now = {g: v for g, v in now.items() if not dark(v)}
                if (k := key(now)) not in seen: seen.add(k); out.append(now)
            for c in [cls, *self.below(cls)]:
                for q in ("look", "make", "make nil", "make case", "set", "method", "method nil") if c in self.by else ():
                    for s in self.by[c][q]:
                        now = None
                        for x in s["said"]:
                            if not isinstance(x, dict): continue
                            if isinstance(x.get("has"), dict): now = dict(x["has"])
                            elif isinstance(x.get("now"), dict) and now is not None: moves.update(x["now"].keys()); now = {**now, **x["now"]}
                            else: continue
                            put(normal(now, -1, s["steps"]))
            for (c, sel), rows in self.rows.items():
                if c == cls or cls in self.i.above(c)[1:]:
                    for r in rows:
                        if not r["after"]: continue
                        if r["before"]: moves.update(g for g, v in r["after"].items() if g in r["before"] and r["before"][g] != v)
                        put(as_given(r["after"], r["args"]))
            self.now[cls], self.moves[cls] = out, moves
        return self.now[cls]

    def settable(self, cls):
        """The properties that somebody can give another value"""
        out = set()
        for c in self.i.above(cls):
            for m in self.i.classes[c]["has"] if c in self.i.classes else ():
                if m["k"] == "p" and "class" not in m["is"] and setter(m): out.add(getter(m))
                elif m["k"] == "-" and (g := re.match(r"set([A-Z]\w*):$", m["n"])): out.add(g[1][:1].lower() + g[1][1:])
        return out

    def sort(self, t):
        """What sort of number a type is: a case of an enumeration, a set of flags, or None: an ordinary one, or none"""
        m = re.match(r"enum (\w+)$", self.i.real(t)) if t else None
        rows = self.i.enums.get(m[1]) if m else None
        return None if not rows else ("flags" if "flag_enum" in " ".join(rows.get("at", [])) or "OPTIONS" in " ".join(rows.get("at", [])) else "enum", m[1])

    def types(self, cls):
        """{property or method without arguments: its type}, of a class and those above it"""
        if cls not in self.typed:
            out = self.typed[cls] = {}
            for c in self.i.above(self.i.classes[cls].get("adds", cls)) + ([cls] if "adds" in self.i.classes[cls] else []) if cls in self.i.classes else ():
                for m in self.i.classes[c]["has"] if c in self.i.classes else ():
                    if m["k"] == "p" and "class" not in m["is"]: out.setdefault(getter(m), m["t"])
                    elif m["k"] == "-" and not m["args"]: out.setdefault(m["n"], m["t"])
        return self.typed[cls]

    @contextlib.contextmanager
    def about(self, cls, types=()):
        """What is looked at in here: a class, and the types of the arguments"""
        inside = lambda t: self.types(generics(self.i.real(t))[0]) if t else {}
        def sorts(a):
            if a.at is not None: return None
            t = types[a.k] if a.k is not None and a.k < len(types) else self.types(cls).get(a.name) if a.k is None else None
            if a.k is not None and a.name: t = inside(t).get(a.name)
            return self.sort(inside(t).get(a.then) if a.then else t)
        s = self.explainer.synth
        before = s.sorts, s.boards
        s.sorts, s.boards = sorts, []
        try: yield
        finally: s.sorts, s.boards = before

    def derived(self, cls):
        """{property that nobody can set: the rule by which it follows from the other ones}: what macOS never told otherwise, whatever was done to the object"""
        if cls not in self.follow:
            states, given = self.states(cls), self.settable(cls)
            self.follow[cls] = synth.Follows(self.explainer.synth, states, [g for g in dict.fromkeys(g for now in states for g in now) if g not in given], self.moves[cls], lambda: self.about(cls))
        return self.follow[cls]

    def follows(self, cls, g):
        """The rule by which a property follows from the others, from the class that declares it or from this very one"""
        by = self.i.classes.get(cls, {}).get("by")
        for c in self.i.above(self.i.classes[cls].get("adds", cls)) if by else ():
            if c in self.i.classes and self.i.classes[c]["by"] == by and (r := self.derived(c).get(g)) is not None: return r
        return None

    def histories(self, cls, sel):
        """The steps of random histories in which an object of this class was sent this; of a class that nobody could be asked about, those of the classes below it"""
        got = self.rows.get((cls, sel))
        if got is None and self.rows and not self.by[cls]["make"]:
            got = [r for c in self.below(cls) for r in self.rows.get((c, sel), ())]
        return got or []

    def below(self, cls):
        if not hasattr(self, "under"):
            self.under = collections.defaultdict(list)
            for c in self.i.classes:
                for up in self.i.above(c)[1:]: self.under[up].append(c)
        return self.under[cls]

    def looks(self, spec):
        """What an argument that was made in this way says: as macOS said it, or by the rules of its class"""
        if not isinstance(spec, dict): return None
        if (old := self.looked.get(id(spec))) and old[0] is spec: return old[1]
        said = self.look(spec)
        self.looked[id(spec)] = spec, said
        return said

    def look(self, spec):
        if not isinstance(spec.get("on"), str) or spec.get("then"): return None
        k = key({k: spec[k] for k in ("on", "make", "sel", "args") if k in spec})
        if k not in self.made:
            mk = self.makers(spec["on"]).get(("-" if spec.get("make") else "+") + spec["sel"])
            self.made[k] = {f: evaluate(r, spec["args"]) for f, r in mk["fields"].items()} if mk else None
        return self.made[k]

    def asker(self, framework):
        if framework not in self.askers: self.askers[framework] = Asker(self.i, framework)
        return self.askers[framework]

    def names(self, cls): return self.asker(self.i.classes[cls]["by"]).names(cls)

    def cases_of(self, t):
        m = re.match(r"enum (\w+)$", self.i.real(t))
        rows = (self.i.enums.get(m[1]) or {"has": [], "at": []}) if m else None
        return [int(x[1]) for x in rows["has"]] if rows and rows["has"] and "flag_enum" not in " ".join(rows.get("at", [])) else None

    def makers(self, cls):
        """{"-selector": {"m": method, "out": rule for the result, "fields": {property: rule}, "lost": what went without a rule}}"""
        if cls in self.rules: return self.rules[cls]
        if self.i.classes.get(cls, {}).get("own"): return self.makers(self.i.classes[cls]["adds"])
        self.rules[cls] = {}  # one that is made of itself
        if cls not in self.i.classes: return {}
        found = collections.OrderedDict()
        for q in ("make", "make nil", "make case"):
            for s in self.by[cls][q]:
                if s.get("end") and len(s["said"]) == 0: continue
                step = s["steps"][0]
                at = next(k for k, x in enumerate(s["steps"]) if x["do"] == "look")
                value = s["said"][0]
                if isinstance(value, dict) and ("varies" in value or "none" in value): continue
                args = [(a, f"@.{k}") for k, a in enumerate(step.get("args", []))]
                made = isinstance(value, dict) and "x" not in value or isinstance(value, dict) and "is" in value
                look = s["said"][at] if made and at < len(s["said"]) and isinstance(s["said"][at], dict) and "none" not in s["said"][at] else None
                found.setdefault(s["m"], []).append({"args": args, "value": "one" if made else value, "before": {}, "look": normal(look, 0)})
        out = collections.OrderedDict()
        methods = {sign + m["n"]: m for sign, m in self.asker(self.i.classes[cls]["by"]).v.makers(cls)}
        for sel in methods:
            for r in self.rows.get((cls, "make " + sel[1:]), ()): found.setdefault(sel, []).append({"args": r["args"], "value": r["said"], "before": {}, "look": r["after"]})
        for sel, cases in found.items():
            m = methods.get(sel, {"n": sel[1:], "args": [], "t": "instancetype"})
            known = lambda k, m=m: self.cases_of(m["args"][k][0]) if k < len(m["args"]) else None
            looked = [c for c in cases if c["look"] is not None]
            fields, lost = {}, {}
            names = [f for f in self.names(cls) if self.follows(cls, f) is None]
            with self.about(cls, [t for t, *_ in m["args"]]):
                for f in names:
                    some = [{"args": c["args"], "value": c["look"][f], "before": {}} for c in looked if f in c["look"] and not (isinstance(c["look"][f], dict) and "varies" in c["look"][f])]
                    if not some: continue
                    r = self.explainer.rule(some, known)
                    if r is None or echo(r, some): lost[f] = some
                    else: fields[f] = r
                out[sel] = {"m": m, "out": self.explainer.rule(cases, known), "fields": fields, "lost": lost, "cases": cases}
        self.rules[cls] = out
        return out


class Writer(speak.Speaker):
    No, words = No, staticmethod(words)

    def __init__(self, interface, known, framework):
        self.i, self.known, self.framework = interface, known, framework
        self.asker, self.by = known.asker(framework), known.by
        self.report, self.names_of, self.needs, self.helpers, self.private = {}, {}, set(), set(), set()
        self.makes, self.writing, self.declared_privately, self.memo = {}, set(), {}, {}
        edges = HERE / "edges" / framework
        self.hand = {f.stem: self.methods_in(f.read_text()) for f in edges.glob("*.m")} if edges.is_dir() else {}
        self.there, self.ivars, self.others, self.me = None, {}, {}, ""  # what Darling's libraries answer (have.All); {class: {instance variable: type}} of Darling's own library of this framework
        self.string_names = collections.defaultdict(list)
        for n, v in known.constants.items():
            if isinstance(v, str) and v: self.string_names[v].append(n)

    @staticmethod
    def methods_in(source):
        """{"-selector": text} of a file of hand-written methods; what comes before the first is kept under "" """
        out, at = {}, None
        for line in source.split("\n"):
            if m := re.match(r"([-+]) ?\([^:{]*\)\s*(.*)", line):
                head = m[2].split("{")[0]
                at = m[1] + ("".join(re.findall(r"(\w+:)\s*\(", line)) or re.match(r"\w+", head)[0])
                out[at] = ""
            out[at or ""] = out.get(at or "", "") + line + "\n"
        return {k: v.rstrip() + "\n" for k, v in out.items() if v.strip()}

    def fresh(self, cls, call="init"):
        """[[CLASS alloc] init...]. A header can keep a way of making to its own framework (NS_UNAVAILABLE); a source that needs it reads the headers without that (source.py: private)"""
        self.kept_back(self.me if cls == "self" else cls, "".join(re.findall(r"(\w+:)(?= )", call)) or call)
        return f"[[{cls} alloc] {call}]"

    def kept_back(self, cls, sel):
        for c in self.i.above(cls):
            if m := next((m for m in self.i.classes[c]["has"] if m["k"] == "-" and m["n"] == sel), None):
                if m.get("bad"): self.private.add(self.cls)
                return

    # ---- values as Objective-C

    def literal(self, x, t, deep=0, args=()):
        """What macOS told, as an expression of type t (an object: autoreleased); args: the names of the arguments that it may speak of"""
        c = self.i.code(t)
        if isinstance(x, dict) and "is" in x:
            at = x["is"].split(".")
            if at[0] == "@" and at[1].isdigit() and int(at[1]) < len(args) and all(a.isdigit() for a in at[2:]) and len(at) < 4: return args[int(at[1])] if len(at) == 2 else f"[{args[int(at[1])]} objectAtIndex: {at[2]}]"
        if isinstance(x, dict) and ("x" in x or "none" in x or "varies" in x or "deep" in x or "unknown" in x or "broken" in x): raise No(f"macOS says {key(x)[:80]}")
        if x is None: return "nil" if c in OBJECT else "Nil" if c == "#" else "NULL" if c[0] in "^*:" else "0"
        if c == "B" or isinstance(x, bool) and c == "c": return "YES" if x else "NO"
        if len(c) == 1 and c in "cCsSiIqQ":
            if m := re.match(r"enum (\w+)$", self.i.real(t)):
                rows = (self.i.enums.get(m[1]) or {"has": []})["has"]
                if name := next((r[0] for r in rows if int(r[1]) == x and r[2] != ""), None): return name
                return f"({words(t)}){x}"
            return {9223372036854775807: "NSIntegerMax", 18446744073709551615: "NSUIntegerMax", -9223372036854775808: "NSIntegerMin"}.get(x, str(x))
        if c in ("d", "f"):
            if isinstance(x, dict) and "f" in x: return {"inf": "INFINITY", "-inf": "-INFINITY", "nan": "NAN", "max": "DBL_MAX"}[x["f"]]
            if not isinstance(x, (int, float)): raise No(f"{key(x)[:60]} as a number")
            return repr(float(x)).replace("e+", "e") if c == "d" else repr(float(x)) + "f"
        if c.startswith("{"):
            if not isinstance(x, list): raise No("a structure macOS doesn't tell")
            return f"({words(t)}){self.braces(x)}"
        if c == ":": return f"@selector({x['sel']})"
        if c == "#": return f"[{x['class']} class]"
        if c == "*": return text(x["chars"])
        if c.startswith("^") and not isinstance(x, (str, list)) and not (isinstance(x, dict) and set(x) & {"n", "dict", "data", "url", "date", "set"}): raise No("a pointer")
        cast = f"({words(t)})" if c.startswith("^") else ""
        if isinstance(x, str):
            if x == "*uuid*": return cast + "[[NSUUID UUID] UUIDString]"
            for n in self.string_names.get(x, []):
                if n in self.i.vars and (deep or plain(self.i.vars[n]["t"]).replace("const", "").strip() == words(t)) and self.i.vars[n]["by"] in (self.framework, "Foundation"): return cast + n
            return cast + "@" + text(x)
        if isinstance(x, list): return cast + ("[NSArray array]" if not x else f"[NSArray arrayWithObjects: {', '.join(self.literal(v, 'id', deep + 1, args) for v in x)}, nil]")
        if not isinstance(x, dict): raise No(f"{x} as an object")
        if "n" in x:
            v = x["n"]
            return cast + (f"[NSNumber numberWithBool: {'YES' if v else 'NO'}]" if isinstance(v, bool) else f"[NSNumber numberWithDouble: {self.literal(v, 'double')}]" if "t" in x else f"[NSNumber numberWithInteger: {v}]")
        if "null" in x: return "[NSNull null]"
        if "decimal" in x: return f"[NSDecimalNumber decimalNumberWithString: @{text(x['decimal'])}]"
        if "date" in x: return cast + ("[NSDate date]" if x["date"] == "now" else "[NSDate distantPast]" if x["date"] == -63114076800 else "[NSDate distantFuture]" if x["date"] == 63113904000 else f"[NSDate dateWithTimeIntervalSinceReferenceDate: {x['date']}]")
        if "data" in x:
            if not x["data"]: return cast + "[NSData data]"
            if x["data"] > 64: raise No("more bytes than macOS was asked for")
            return cast + f"[NSData dataWithBytes: \"{''.join(chr(92) + 'x' + x['hex'][k:k + 2] for k in range(0, len(x['hex']), 2))}\" length: {x['data']}]"
        if "url" in x: return cast + (f"[NSURL fileURLWithPath: @{text(x['url'][7:])}]" if x["url"].startswith("file://") else f"[NSURL URLWithString: @{text(x['url'])}]")
        if "uuid" in x: return "[NSUUID UUID]" if x["uuid"] == "*" else f"[[[NSUUID alloc] initWithUUIDString: @{text(x['uuid'])}] autorelease]"
        if "error" in x:
            info = (x.get("info") or {}).get("dict") or []
            domain = next((n for n in self.string_names.get(x["error"], []) if n in self.i.vars and self.i.vars[n]["by"] in (self.framework, "Foundation")), None) or "@" + text(x["error"])
            code = next((r[0] for e in self.i.enums.values() for r in e["has"] if int(r[1]) == x["code"] and r[2] != "" and e["by"] in (self.framework, "Foundation") and (e["by"] == self.framework or x["error"] == "NSCocoaErrorDomain" and r[0].startswith("NS") and "Error" in r[0])), str(x["code"]))
            return f"[NSError errorWithDomain: {domain} code: {code} userInfo: {self.literal({'dict': info}, 'id', deep + 1, args) if info else 'nil'}]"
        if "set" in x: return cast + ("[NSSet set]" if not x["set"] else f"[NSSet setWithObjects: {', '.join(self.literal(v, 'id', deep + 1, args) for v in x['set'])}, nil]")
        if "ordered" in x: return "[NSOrderedSet orderedSet]" if not x["ordered"] else f"[NSOrderedSet orderedSetWithObjects: {', '.join(self.literal(v, 'id', deep + 1, args) for v in x['ordered'])}, nil]"
        if "dict" in x: return cast + ("[NSDictionary dictionary]" if not x["dict"] else f"[NSDictionary dictionaryWithObjectsAndKeys: {', '.join(self.literal(v, 'id', deep + 1, args) + ', ' + self.literal(k, 'id', deep + 1, args) for k, v in x['dict'])}, nil]")
        if "class" in x: return f"[{x['class']} class]"
        if "c" in x: return self.one(x, deep)
        raise No(f"macOS says {key(x)[:80]}")

    adds = False
    refused = {}  # {(class, "-method"): [what the compiler said]}

    def one(self, x, deep):
        """An object that looks like this: made in a way that gave one that looks the same"""
        if deep > 4: raise No("objects in objects")
        if "text" in x:
            t = "@" + text(x["text"])
            simple = {"NSLocale": f"[NSLocale localeWithLocaleIdentifier: {t}]", "NSTimeZone": f"[NSTimeZone timeZoneWithName: {t}]", "NSCalendar": f"[NSCalendar calendarWithIdentifier: {t}]", "NSAttributedString": f"[[[NSAttributedString alloc] initWithString: {t}] autorelease]", "NSMutableAttributedString": f"[[[NSMutableAttributedString alloc] initWithString: {t}] autorelease]"}
            if x["c"] in simple: return simple[x["c"]]
            if x["c"] == "NSIndexSet" and "no indexes" in x["text"]: return "[NSIndexSet indexSet]"
            raise No(f"one of {x['c']}: {x['text'][:60]}")
        if "has" in x and (r := self.known.explainer.made([{"args": [], "value": x, "before": {}}])): return self.value(r, "id", (), ())
        for how, has in sorted(self.known.like.get(x["c"], []), key=lambda h: len(h[0]["args"])):
            if "has" in x and all(k in has and alike(has[k], v) for k, v in x["has"].items()) and "make" in how and how["sel"] == "init": return f"[{self.fresh(x['c'])} autorelease]"
        raise No(f"one of {x['c'] or 'a private class'} that isn't what init gives")

    def braces(self, x): return "{" + ", ".join(self.braces(v) if isinstance(v, list) else self.literal(v, "double") if isinstance(v, (float, dict)) else ("YES" if v else "NO") if isinstance(v, bool) else str(v) for v in x) + "}"

    # ---- rules as Objective-C

    def value(self, rule, t, args, types, owned=False):
        """The rule as an expression of type t; owned: an object with one more reference, for an instance variable"""
        c = self.i.code(t)
        keep = lambda e, how="retain": e if not owned or c not in OBJECT or e == "nil" or re.match(r'@"', e) or re.fullmatch(r"[A-Z]\w+", e) else f"[{e} {how}]"
        if isinstance(rule, Const): return keep(self.literal(rule.x, t, 0, args))
        if isinstance(rule, Composed): return self.composed(rule, t, args, types, owned)
        if isinstance(rule, Altered):
            more = self.beyond(rule)
            sel, has = self.private_maker(rule.cls, {"n": "init", "args": [], "other": 1}, tuple(more)), self.types_in(rule.cls)
            given = [args[rule.k]] + [self.value(r, has[f], args, types) for f, r in more.items()]
            self.private.add(self.cls)
            made = f"[[{rule.cls} alloc] {' '.join(f'{p}: {g}' for p, g in zip(sel.split(':'), given))}]"
            return made if owned else f"[{made} autorelease]"
        if isinstance(rule, New) and (more := self.beyond(rule)):
            sel, has = self.private_maker(rule.cls, rule.m, tuple(more)), self.types_in(rule.cls)
            given = [self.value(r, a[0], args, types) for r, a in zip(rule.rules, rule.m["args"])] + [self.value(r, has[f], args, types) for f, r in more.items()]
            self.private.add(self.cls)
            made = f"[[{rule.cls} alloc] {' '.join(f'{p}: {g}' for p, g in zip(sel.split(':'), given))}]"
            return made if owned else f"[{made} autorelease]"
        if isinstance(rule, New):
            call = rule.m["n"] if not rule.rules else " ".join(f"{p}: {self.value(r, a[0], args, types)}" for p, r, a in zip(rule.m["n"].split(":"), rule.rules, rule.m["args"]))
            made = self.fresh(rule.cls, call) if rule.sign == "-" else f"[{rule.cls} {call}]"
            return made if owned and rule.sign == "-" else f"[{made} autorelease]" if rule.sign == "-" else keep(made)
        if isinstance(rule, Item): return keep(f"[{args[rule.k]} {'firstObject' if rule.at == 0 else 'lastObject'}]")
        if isinstance(rule, ListOf): return keep(f"[NSArray arrayWithObjects: {', '.join(self.value(r, 'id', args, types) for r in rule.rules)}, nil]" if len(rule.rules) > 1 else f"[NSArray arrayWithObject: {self.value(rule.rules[0], 'id', args, types)}]")
        if isinstance(rule, Each):
            inner = (generics(self.i.real(types[rule.k]))[1] or ["id"])[0]
            self.helpers.add("each")
            return keep(f"madeOfEach({args[rule.k]}, ^id({declare(words(inner), 'object')}) {{ return {self.value(rule.rule, 'id', ['object'], [inner])}; }})")
        if isinstance(rule, Way):
            if rule.way[3] == "@" and c not in OBJECT or rule.way[3] not in "@=" and c in OBJECT: raise No("another type")
            return keep(rule.way[2].format(args[rule.k]), "copy" if self.i.real(t) == "NSString *" else "retain")
        if isinstance(rule, Format):
            given = [b for b in rule.bits if not isinstance(b, str)]
            return keep(f"[NSString stringWithFormat: @{text(''.join(b.replace('%', '%%') if isinstance(b, str) else '%@' if self.i.code(types[b]) in OBJECT else '%ld' for b in rule.bits))}, {', '.join(args[b] if self.i.code(types[b]) in OBJECT else f'(long){args[b]}' for b in given)}]")
        if isinstance(rule, Self): return keep("self")
        if isinstance(rule, Arg):
            a, from_ = args[rule.k], self.i.code(types[rule.k])
            if from_ in OBJECT and c in OBJECT and rule.how == COPY and not self.can_copy(types[rule.k]): return keep(a)
            if from_ in OBJECT and c in OBJECT: return f"[{a} copy]" if rule.how == COPY and owned else f"[[{a} copy] autorelease]" if rule.how == COPY else keep(a)
            if from_ == c or len(from_) == len(c) == 1 and c in "cCsSiIqQBfd" and from_ in "cCsSiIqQBfd": return a
            raise No("an argument of another type")
        if isinstance(rule, Field): return keep(self.read(rule.name))
        if isinstance(rule, Part): return keep(f"[{args[rule.k]} {rule.name}]", "copy" if self.i.real(t) == "NSString *" else "retain")
        if isinstance(rule, More):
            if rule.less: raise No("one less")
            return keep(f"([{self.read(rule.name)} arrayByAddingObject: {args[rule.k]}] ?: [NSArray arrayWithObject: {args[rule.k]}])")
        if isinstance(rule, Count): return f"[{args[rule.k]} {'length' if 'String' in types[rule.k] else 'count'}]"
        if isinstance(rule, Either):
            if isinstance(rule.yes, Raise): return self.value(rule.no, t, args, types, owned)  # said before
            if isinstance(rule.no, Raise): return self.value(rule.yes, t, args, types, owned)
            return f"({self.test(rule, args, types)}) ? {self.value(rule.yes, t, args, types, owned)} : {self.value(rule.no, t, args, types, owned)}"
        if isinstance(rule, Table):
            rows = collections.Counter(key(v) for _, v in rule.rows)
            usual = json.loads(rows.most_common(1)[0][0])
            odd = [(a, v) for a, v in rule.rows if not alike(v, usual)]
            if len(odd) > 8: raise No("a table")
            out = self.value(Const(usual), t, args, types, owned)
            for a, v in reversed(odd): out = f"{args[rule.k]} == {self.literal(self.known.constants.get(a['const']) if isinstance(a, dict) else a, types[rule.k])} ? {self.value(Const(v), t, args, types, owned)} : {out}"
            return f"({out})"
        raise No(repr(rule))

    def beyond(self, rule):
        """What an object has beside what the public way of making it gives, without what follows from the rest by itself"""
        return {f: r for f, r in (rule.more or {}).items() if self.known.follows(rule.cls, f) is None}

    def condition(self, rule, args, types): return self.test(rule, args, types) if isinstance(rule, Either) else self.question(rule.ask, args, types)

    def types_in(self, cls):
        """{property or getter: its type} of a class, with those that it has from above in the same framework"""
        me = self.i.classes[cls].get("adds", cls)
        return {(getter(m) if m["k"] == "p" else m["n"]): f"{me} *" if plain(m["t"]) == "instancetype" else m["t"] for m in reversed(self.known.asker(self.i.classes[cls]["by"]).members(cls)) if m["k"] == "p" and "class" not in m["is"] or m["k"] == "-" and not m["args"]}

    def ours(self, cls):
        """The same if this class is written here, so that it can be made in a way that no header shows; else None"""
        if cls not in self.writing or "adds" in self.i.classes[cls]: return None
        has = self.types_in(cls)
        return {g: has[g] for g in self.asker.names(cls) if g in has}

    def private_maker(self, cls, m, more):
        """The selector of an initializer that takes what no public one does; write_class writes it"""
        up = lambda f: f[:1].upper() + f[1:]
        sel = "".join(f"{f}:" for f in more)
        if m.get("other"): sel = re.sub(r"^_*[A-Z]+(?=[A-Z][a-z])", "", cls) + ":" + sel
        if m.get("k") == "+": sel = ("init" + up(m["n"]) if m["n"].startswith("with") else "initWith" + up(m["n"])) + sel if m["args"] else "initWith" + up(sel)
        else: sel = "initWith" + up(sel) if m["n"] == "init" else m["n"] + sel
        if any(x["n"] == sel for c in self.i.above(cls) for x in self.i.classes[c]["has"]): sel = "_" + sel
        self.makes.setdefault(cls, {})[sel] = (m, more)
        for f in more:
            for c in self.i.above(cls):
                if any((getter(x) if x["k"] == "p" else x["n"]) == f for x in self.own(c)): self.needs.add((c, f)); break
        return sel

    def write_private(self, cls, add):
        has = self.types_in(cls)
        for sel, (m, more) in list(self.makes.get(cls, {}).items()):  # writing one can ask for another
            names = self.arg_names(m) if m["args"] else []
            names += [f + "Value" if f in KEYWORDS or f in names else f for f in more]
            types = [a[0] for a in m["args"]] + [has[f] for f in more]
            lines, given = [], names[len(m["args"]):]
            mine = self.fields
            if m.get("other"):
                names, types = ["other", *names], [cls + " *", *types]
                for f, place in {**{g: x[0] for g, x in self.above_init.get(self.i.classes[cls]["up"], {}).items()}, **mine}.items():
                    if f in more or not place["kept"]: continue
                    self.fields = {f: place}
                    v = self.ivar(f)
                    lines += [f"objc_storeWeak(&{v}, [other {f}]);"] if place["weak"] else [*([f"[{v} release];"] if self.starts_with_something(cls, f) else []), f"{v} = [other->{v} retain];"] if self.i.code(place["t"]) in OBJECT and not place["loose"] else [f"{v} = other->{v};"]
            if m.get("k") == "+" and m["args"]:  # what the public way does with its own arguments
                for g, r in self.makers(cls).get("+" + m["n"], {"fields": {}})["fields"].items():
                    place = mine.get(g) or (self.above_init.get(self.i.classes[cls]["up"], {}).get(g) or [None])[0]
                    if g in more or not place or not place["kept"] or isinstance(r, Const) and r.x in (None, 0, False): continue
                    self.fields = {g: place}
                    try: lines += self.store(g, r, names, types)
                    except No: pass
            for f, n in zip(more, given):
                place = mine.get(f) or (self.above_init.get(self.i.classes[cls]["up"], {}).get(f) or [None])[0]
                if not place or not place["kept"]: continue  # the class above gets a place for it in the next round
                self.fields = {f: place}
                lines += self.store(f, Arg(0, COPY if place["p"] and "copy" in place["p"]["is"] else SAME), [n], [has[f]])
            self.fields = mine
            good = self.made_here.get(cls, {}).get("-init")
            first = "[self init]" if m.get("k") == "+" else "[super init]" if m.get("bare") or m.get("other") and not (good and not good["lost"] and isinstance(good["out"], Const) and good["out"].x == "one") else "[self init]" if m["n"] == "init" else "[self " + " ".join(f"{p}: {a}" for p, a in zip(m["n"].split(":"), names[:len(m["args"])])) + "]"
            head = "- (instancetype)" + " ".join(f"{p}:({words(t)}){n}" for p, t, n in zip(sel.split(":"), types, names))
            self.declared_privately.setdefault(cls, []).append(head + ";")
            self.private.add(cls)
            add("-" + sel, ["/* Not public: for objects that only this framework itself hands out */", head, "{", f"    self = {first};", "    if (self != nil) {", *("        " + l for l in lines), "    }", "    return self;", "}"], "private")

    def can_copy(self, t):
        """Do the headers say that objects of this type can be copied? (id, protocols and blocks: yes, a property says so)"""
        name, _ = generics(self.i.real(t))
        return name not in self.i.classes or any("NSCopying" in self.i.adopted(p) for c in self.i.above(name) for p in self.i.classes[c]["of"])

    def test(self, rule, args, types):
        a = args[rule.k]
        if rule.test == "has":
            name, _ = generics(self.i.real(types[rule.k]))
            return f"[{a} {rule.limit.name}] == {self.literal(rule.limit.x, self.types_in(name)[rule.limit.name])}" if name in self.i.classes and rule.limit.name in self.types_in(name) else self.no("a test of a property")
        if rule.test == "is nil": return f"{a} == nil"
        if rule.test == "is YES": return a
        if rule.test == "is 0": return f"{a} == 0"
        if rule.test in ("< 0", "<= 0"): return f"{a} {rule.test}"
        if rule.test == ">": return f"{a} > {self.literal(rule.limit, types[rule.k])}"
        if rule.test == "is no known case":
            low, high = min(rule.limit), max(rule.limit)
            if len(rule.limit) == high - low + 1: return f"{a} > {self.literal(high, types[rule.k])}" if low == 0 and self.i.code(types[rule.k]) in "QI" else f"{a} < {self.literal(low, types[rule.k])} || {a} > {self.literal(high, types[rule.k])}"
        raise No("a test")

    def no(self, why): raise No(why)

    def read(self, name):
        f = self.fields.get(name)
        return self.ivar(name) if f and f["kept"] and not f["weak"] and not self.adds else f"[self {name}]"

    def ivar(self, name):
        f = self.fields.get(name) or self.others[name]
        if f.get("in"): self.used.setdefault(self.cls, {})[f["in"]] = words(f["t"]); return f["in"]
        n = "_" + (f.get("called") or (f["p"]["n"] if f.get("p") else name))
        return f"_own{n[1:2].upper()}{n[2:]}" if (f.get("home", self.cls), n) in self.clash else n

    def raises(self, rule, args, types, sel):
        """The lines that raise what macOS raised"""
        out = []
        while isinstance(rule, (Either, When)):
            for side, turned in ((rule.yes, False), (rule.no, True)):
                if not isinstance(side, Raise): continue
                said = self.condition(rule, args, types)
                why = f"]: {args[rule.k]} {self.wrong(rule)}" if isinstance(rule, Either) else "] can't be called like this"
                out += [f"if ({self.unless(said) if turned else said}) {{", f"    [NSException raise: {self.exception(side.name)} format: @\"-[%@ {sel}{why}\", [self class]];", "}"]
            rule = rule.no if isinstance(rule.yes, Raise) else rule.yes if isinstance(rule.no, Raise) else None
        if isinstance(rule, Raise): out.append(f"[NSException raise: {self.exception(rule.name)} format: @\"-[%@ {sel}] can't be called\", [self class]];")
        return out

    def exception(self, name): return name if name in self.i.vars and self.i.vars[name]["by"] == "Foundation" else "@" + text(name)
    def wrong(self, rule): return {"is nil": "must not be nil", "is 0": "must not be 0", "< 0": "must not be negative", "<= 0": "must be more than 0", "is no known case": "is not a known value", ">": "is too large", "is YES": "must not be YES"}.get(rule.test, "is not suitable")

    # ---- what macOS showed of a class

    def makers(self, cls): return self.known.makers(cls)
    def cases_of(self, t): return self.known.cases_of(t)

    def setters(self, cls):
        """{property: {"rule", "out", "also": {other property: rule}, "lost"}}"""
        if cls not in self.memo: self.memo[cls] = self.explain_setters(cls)
        return self.memo[cls]

    def calls(self, cls, m, class_level=False):
        """What a method gave: {"out", "error", "now": {property: rule}, "events", "lost": why}, or None if it was never asked"""
        k = cls, m["n"], class_level
        if k not in self.memo: self.memo[k] = self.explain_calls(cls, m, class_level)
        return self.memo[k]

    def explain_setters(self, cls):
        out = {}
        asked = {s["m"]: s for s in self.by[cls]["set"] if s["said"] and isinstance(s["said"][0], dict) and "has" in s["said"][0]}
        for p in [m for m in self.asker.members(cls) if m["k"] == "p" and setter(m)]:
            rows, s = [], asked.get(p["n"])
            if s:
                state = normal(s["said"][0]["has"], "@", s["steps"])
                for j, step in enumerate(s["steps"][1:], 1):
                    if j >= len(s["said"]) or not isinstance(s["said"][j], dict) or "now" not in s["said"][j]: break
                    said, before = s["said"][j]["said"], dict(state)
                    state.update(normal(s["said"][j]["now"], j, s["steps"]))
                    rows.append({"args": [(step["args"][0], "@.0")], "said": said, "before": before, "after": dict(state), "now": set(s["said"][j]["now"])})
            rows += self.known.histories(cls, setter(p))
            if not rows: continue
            cases, outs, touched, g = collections.defaultdict(list), [], set(), getter(p)
            for r in rows:
                bad = isinstance(r["said"], dict) and "x" in r["said"]
                outs.append({"args": r["args"], "value": r["said"] if bad else "done", "before": r["before"]})
                touched |= r["now"] if "now" in r else {f for f, v in r["after"].items() if f not in r["before"] or not alike(v, r["before"][f])}
                if not bad:
                    for f, v in r["after"].items():
                        if not dark(v): cases[f].append({"args": r["args"], "value": v, "before": r["before"]})
            known = lambda k, p=p: self.cases_of(p["t"])
            touched = {f for f in touched if self.known.follows(cls, f) is None}
            with self.known.about(cls, [p["t"]]):
                rule = self.known.explainer.rule(cases[g], known) if cases.get(g) else None
                if rule is not None and echo(rule, cases[g]): rule = None
                also = {f: self.known.explainer.rule(cases[f], known) for f in sorted(touched) if f != g and f in cases}
                out[p["n"]] = {"rule": rule, "out": self.known.explainer.rule(outs, known) if outs else None, "also": {f: r for f, r in also.items() if r is not None}, "lost": [f for f, r in also.items() if r is None] + ([g] if rule is None else []), "cases": cases[g], "news": {f: cases[f] for f in also}, "outs": outs}
        return out

    def explain_calls(self, cls, m, class_level):
        cases, news, errors, events, lost = [], collections.defaultdict(list), [], [], None
        ways = [(s, True) for s in self.by[cls]["class" if class_level else "method"] if s["m"] == ("+" if class_level else "-") + m["n"]] + [(s, False) for s in ([] if class_level else self.by[cls]["method nil"]) if s["m"] == "-" + m["n"]]
        for s, full in ways:
            at = 0 if class_level else next((k for k, x in enumerate(s["steps"]) if "look" in x), None)
            if at is None or at >= len(s["said"]) or at >= len(s["steps"]): continue
            said = s["said"][at]
            now = {}
            if not class_level:
                if not isinstance(said, dict) or "now" not in said: continue
                said, now = said["said"], said["now"]
            if isinstance(said, dict) and ("varies" in said or "none" in said): lost = f"macOS says {key(said)[:80]}"; continue
            args = [(a, f"@.{k}") for k, a in enumerate(s["steps"][at].get("args", []))]
            said, now = normal(said, at, s["steps"]), normal(now, at, s["steps"])
            before = normal(s["said"][0]["has"], "@", s["steps"]) if not class_level and isinstance(s["said"][0], dict) and "has" in s["said"][0] else {}
            if isinstance(said, dict) and "errors" in said:
                errors.append({"args": args, "value": said["errors"][0], "before": before}); said = said["result"]
            cases.append({"args": args, "value": said, "before": before})
            if not (isinstance(said, dict) and "x" in said):
                for f in before: news[f].append({"args": args, "value": now.get(f, before[f]), "before": before})
                changed = {f for f in now}
                for f in changed:
                    if news.get(f): news[f][-1]["changed"] = True
            if full:
                w = next((k for k, x in enumerate(s["steps"]) if x["do"] == "wait" and k > at), None)
                if w is not None and w < len(s["said"]) and isinstance(s["said"][w], list): events.append((args, before, [[normal(x, at, s["steps"]) if n == 2 else x for n, x in enumerate(e)] for e in s["said"][w]], at))
                elif w is not None and w < len(s["said"]): lost = "what macOS told a block or delegate was not the same twice"
        for r in () if class_level else self.known.histories(cls, m["n"]):
            said = r["said"]
            if isinstance(said, dict) and "errors" in said:
                errors.append({"args": r["args"], "value": said["errors"][0] if said["errors"] else None, "before": r["before"]}); said = said["result"]
            cases.append({"args": r["args"], "value": said, "before": r["before"]})
            if isinstance(said, dict) and "x" in said: continue
            for f, v in r["after"].items():
                if dark(v) or f not in r["before"]: continue
                news[f].append({"args": r["args"], "value": v, "before": r["before"]})
                if not alike(v, r["before"][f]): news[f][-1]["changed"] = True
        if not cases: return {"lost": lost} if lost else None
        known = lambda k: self.cases_of(m["args"][k][0]) if k < len(m["args"]) else None
        x = self.known.explainer
        news = {f: some for f, some in news.items() if any([c.pop("changed", False) for c in some]) and self.known.follows(cls, f) is None}
        with self.known.about(cls, [t for t, *_ in m["args"]]):
            out = {"out": x.rule(cases, known, self_too=True), "error": x.rule(errors, known) if errors else None, "now": {}, "events": [], "lost": lost, "cases": cases}
            if out["out"] is None or echo(out["out"], cases): out["lost"] = "no simple rule for what it gives"
            out["news"] = {}
            for f, some in news.items():
                out["news"][f] = some
                out["now"][f] = x.rule(some, known, self_too=True)
                if out["now"][f] is None: out["lost"] = f"no simple rule for {f} afterwards"
            if events:
                shape = {key([[e[0].split(".")[-1] if e[0].startswith(f"{at}.") else "delegate", e[1], e[3], len(e[2])] for e in some]) for _, _, some, at in events}
                if len(shape) > 1: out["lost"] = "macOS tells different things each time"
                else:
                    for n, e in enumerate(events[0][2]):
                        given = [x.rule([{"args": args, "value": some[n][2][k], "before": before} for args, before, some, _ in events], known, self_too=True) for k in range(len(e[2]))]
                        at = events[0][3]
                        out["events"].append({"who": int(e[0].split(".")[1]) if e[0].startswith(f"{at}.") else "delegate", "sel": e[1], "when": e[3], "args": given})
                        if any(g is None for g in given): out["lost"] = f"no simple rule for what {e[1] or 'the block'} is told"
        return out

    # ---- a class

    bare = set()  # properties whose methods are written out, for the compiler doesn't make them: {(class, name)}
    gone, clash = set(), set()  # members that the headers had to do without: {(class, kind, name)}; instance variables whose names a class above has already: {(class, _name)} (source.py)

    def own(self, cls):
        """What this class itself has to have: what it declares, and what its protocols ask for that no class above it has"""
        c = self.i.classes[cls]
        on = c.get("adds", cls)
        return [m for m in self.has_to(c) if not m.get("bad") and (on, m["k"], m["n"]) not in self.gone] if self.gone else [m for m in self.has_to(c) if not m.get("bad")]

    def has_to(self, c):
        if "adds" in c: return c["has"]
        out = {(m["k"], m["n"]): m for m in c["has"] if m["by"] == self.framework or c["by"] == m["by"]}
        above = {(m["k"], m["n"]) for m in self.asker.members(c["up"])} if c["up"] in self.i.classes else set()
        for p in c["of"]:
            for q in self.i.adopted(p):
                if self.i.protocols[q]["by"] in ("Foundation", "AppKit", "System"): continue
                for m in self.i.protocols[q]["has"]:
                    if not m.get("opt") and (m["k"], m["n"]) not in above: out.setdefault((m["k"], m["n"]), {**m, "protocol": q})
        return list(out.values())

    def optional(self, cls):
        """The methods that the protocols of a class (and of those above it) leave to it: whoever sends one asks first whether it is there"""
        k = ("optional", cls)
        if k not in self.memo:
            c = self.i.classes[cls].get("adds", cls)
            some = [m for a in self.i.above(c) if a in self.i.classes for p in self.i.classes[a]["of"] for q in self.i.adopted(p) for m in self.i.protocols[q]["has"] if m.get("opt") and m["k"] != "+"]
            self.memo[k] = {x for m in some for x in ((getter(m), setter(m)) if m["k"] == "p" else (m["n"],)) if x}
        return self.memo[k]

    HELPERS = {"dictionary": """/* The keys and objects in pairs; a pair without an object is left out */
static NSDictionary *dictionaryOf(NSUInteger count, ...)
{
    NSMutableDictionary *result = [NSMutableDictionary dictionaryWithCapacity: count];
    va_list pairs;

    va_start(pairs, count);
    for (NSUInteger i = 0; i < count; i++) {
        id key = va_arg(pairs, id);
        id object = va_arg(pairs, id);

        if (object != nil) {
            [result setObject: object forKey: key];
        }
    }
    va_end(pairs);
    return result;
}""", "each": """static NSArray *madeOfEach(NSArray *objects, id (^make)(id object))
{
    NSMutableArray *result = [NSMutableArray arrayWithCapacity: [objects count]];

    for (id object in objects) {
        [result addObject: make(object)];
    }
    return result;
}"""}

    def write_class(self, cls):
        c, i = self.i.classes[cls], self.i
        own = self.own(cls)
        self.fields, self.cls, self.adds, self.me, filled = {}, cls, "adds" in c, c.get("adds", cls), c.get("own")
        self.others = self.kept_there(cls, own) if filled else {}
        above = self.above_init.get(c["up"], {})
        self.base = self.leads_to(cls)
        makers, sets = self.makers(cls), self.setters(cls)
        report = self.report[cls] = {}
        # which properties and getters there are, and which need a place of their own
        for m in own:
            if m["k"] == "p" and "class" not in m["is"]: self.fields[getter(m)] = {"t": m["t"], "p": m, "set": setter(m)}
            elif m["k"] == "-" and not m["args"] and i.code(m["t"]) != "v" and not NO_CALL.match(m["n"]): self.fields[m["n"]] = {"t": m["t"], "p": None, "set": ""}
        for g in self.fields: self.others.pop(g, None)
        methods = [m for m in own if m["k"] in "+-" and not (m["k"] == "-" and m["n"] in self.fields)]
        setters_of = {f["set"]: g for g, f in self.fields.items() if f["set"]} | {m["n"]: getter(m["sets"]) for m in methods if "sets" in m}
        # setX: declared as a method beside a getter x
        for m in list(methods):
            if m["k"] == "-" and (g := re.match(r"set([A-Z]\w*):$", m["n"])) and (n := g[1][:1].lower() + g[1][1:]) in self.fields and not self.fields[n]["set"]: self.fields[n]["set"] = m["n"]
        called = {}
        for m in methods:
            if m["k"] == "-" and not re.match(r"init([A-Z]|$)", m["n"]) and not NO_CALL.match(m["n"]) and m["n"] not in setters_of: called[m["k"] + m["n"]] = self.calls(cls, m)
            elif m["k"] == "+" and "+" + m["n"] not in makers: called["+" + m["n"]] = self.calls(cls, m, True)
        for m in own:
            if m["k"] == "p" and "class" in m["is"]: called["+" + getter(m)] = self.calls(cls, {**m, "n": getter(m), "args": []}, True)
        for g, f in self.fields.items():
            rules = [mk["fields"][g] for mk in makers.values() if g in mk["fields"]]
            lost = any(g in mk["lost"] for mk in makers.values())
            changed = any(r and g in r.get("now", {}) for r in called.values()) or any(g in s["also"] for s in sets.values())
            same = rules and all(isinstance(r, Const) and alike(r.x, rules[0].x) for r in rules) and '"is": "' not in key(rules[0].x)
            f["seen"] = bool(rules)
            f["of"] = cls
            f["always"] = rules[0] if same and not lost and not changed and not f["set"] and (cls, g) not in self.needs else None
            f["kept"] = f["always"] is None
            is_ = f["p"]["is"] if f["p"] else []
            f["weak"] = i.code(f["t"]) in OBJECT and "weak" in is_
            f["loose"] = i.code(f["t"]) in OBJECT and not f["weak"] and ("assign" in is_ or "unsafe_unretained" in is_) and "readonly" not in is_
            f["above"] = g in above and above[g][0]["kept"]  # its instance variable is there already
            f["home"] = above[g][0].get("home", cls) if f["above"] else cls
            if f["above"]: f["called"] = above[g][0].get("called") or (above[g][0]["p"]["n"] if above[g][0].get("p") else g)  # what the class that keeps it calls it
            f["lost"] = lost
            if f["above"]: f["always"], f["kept"], f["weak"], f["loose"] = None, True, above[g][0]["weak"], above[g][0]["loose"]
        if self.adds: self.places(cls)
        else:
            for g, f in self.fields.items():
                if f["set"] or f["always"] is not None or f["above"] or (cls, g) in self.needs or (r := self.known.follows(cls, g)) is None: continue
                try: self.value(r, f["t"], (), ()); f["rule"], f["kept"] = r, False
                except No: pass
        for g, f in self.fields.items():
            if f["always"] is not None:
                try: self.literal(f["always"].x, f["t"])
                except No: f["always"], f["kept"] = None, True
        body = []
        hand = self.hand.get(cls, {})
        if "" in hand: body.append(hand[""].rstrip())
        used = set()
        lacks = {w for s in self.by[cls]["has"] for x in s["said"][:1] if isinstance(x, dict) for w in x.get("without", [])}  # declared, and macOS itself doesn't have it
        by_name = {}
        for m in own:
            if m["k"] != "p": by_name[m["k"] + m["n"]] = m; continue
            sign = "+" if "class" in m["is"] else "-"
            by_name[sign + getter(m)] = {"k": sign, "n": getter(m), "t": m["t"], "args": []}
            if setter(m): by_name[sign + setter(m)] = {"k": sign, "n": setter(m), "t": "void", "args": [[m["t"], "value"]]}
        idle = c.get("idle", {})
        def add(k, lines, how, why=""):
            if k in used: return
            used.add(k)
            if (self.me, k) in OUT and k not in hand: report[k] = ["out", f"makes {OUT[self.me, k]} fail"]; return  # self.me: the class itself, where cls is what we add to it (NSEvent+AppKit)
            if k in idle and k not in hand and (how not in ("real", "constant", "partly") or how == "constant" and same_as(idle[k], lines)):  # Darling has it, and it does nothing; nothing better is known
                report[k] = ["idle", f"Darling's own does nothing ({idle[k]})" + (f"; {why}" if why else "")]; return
            if k in lacks and k not in hand: report[k] = ["lacking", "macOS doesn't have it either"]; return
            if k == "-init" and k not in hand and how in ("open", "unseen") and any("Stub called" in l for l in lines or []):  # what it inherits does more than an empty one of its own
                report[k] = ["absent", f"inherited; {why}"]; return
            if self.adds and k not in hand and len(lines) > 2 and lines[2].startswith("    [NSException raise"):  # a private class of Darling's, below this one, may well call it: not knowing it raises too
                report[k] = ["absent", "macOS only raises"]; return
            if how in ("open", "unseen", "silent") and k[0] == "-" and k[1:] in self.optional(cls) and k not in hand:  # whoever sends it asks first whether it is there: no answer is better than a wrong one
                report[k] = ["absent", f"others ask whether it is there; {why or 'macOS gave no sign of what it does'}"]; return
            if (cls, k) in self.refused and k not in hand:  # the compiler or the linker doesn't take what was written (assemble.py)
                how, why = "open", self.refused[cls, k][0]
                lines = self.unfinished(by_name[k], "self" if re.match(r"-init([A-Z]|$)", k) else "") if k in by_name and len(self.refused[cls, k]) < 2 else None
            if k in hand: body.append(hand[k].rstrip()); report[k] = ["hand", ""]
            else:
                if lines: body.append("\n".join(lines))
                report[k] = [how, why]
        # accessors
        synth = []
        for g, f in self.fields.items():
            t = words(f["t"])
            p = f["p"]
            if f["always"] is not None:
                add("-" + g, [f"- ({t}){g}", "{", f"    return {self.literal(f['always'].x, f['t'])};", "}"], "constant")
                continue
            if f.get("rule"):
                add("-" + g, [f"- ({t}){g}", "{", f"    return {self.value(f['rule'], f['t'], (), ())};", "}"], "real")
                continue
            s = sets.get(p["n"]) if p else None
            weak, how = f["weak"], None
            sure = "real" if f["seen"] else "declared"
            plain_set = not f["set"] or not s or isinstance(s["rule"], Arg) and not s["also"] and not isinstance(s["out"], (Raise, Either))
            wants_copy = p and "copy" in p["is"]
            says_copy = s and isinstance(s["rule"], Arg) and s["rule"].how == COPY
            tells_same = s and isinstance(s["rule"], Arg) and any(isinstance(x["args"][0][0], (str, list)) or isinstance(x["args"][0][0], dict) and set(x["args"][0][0]) & {"set", "dict", "data", "ordered", "text"} for x in s["cases"])  # only what can change shows whether it was copied
            matches = not (tells_same and i.code(f["t"]) == "@" and bool(says_copy) != bool(wants_copy))
            if f["above"] and p and not self.adds and not ("-" + g in hand and (not f["set"] or "-" + f["set"] in hand)): synth.append(f"@dynamic {p['n']};")  # declared once more: the class above has the instance variable and the getter
            if f["above"] and not f["set"]: report["-" + g] = [sure, ""]; used.add("-" + g); continue
            if p and not weak and plain_set and matches and not p.get("cat") and not self.adds and not f["above"] and not (p["n"] in KEYWORDS) and (cls, p["n"]) not in self.bare and "-" + g not in hand and "-" + (f["set"] or "-") not in hand:
                synth.append(f"@synthesize {p['n']} = {self.ivar(g)};")
                report["-" + g] = [sure, ""]; used.add("-" + g)
                if f["set"]: report["-" + f["set"]] = ["real" if s else "declared", ""]; used.add("-" + f["set"])
                continue
            if f["above"]: report["-" + g] = [sure, ""]; used.add("-" + g)
            elif f.get("from"):
                h = f["from"][0]
                add("-" + g, [f"- ({t}){g}", "{", f"    return {self.value(f['from'][1], f['t'], [f'[self {h}]'], [(self.fields.get(h) or self.others[h])['t']])};", "}"], "real")
            elif self.adds and not f.get("in"): add("-" + g, [f"- ({t}){g}", "{", *("    " + l for l in self.kept_beside(g)), "}"], "open" if f.get("why") else "partly" if f.get("also") else sure, f.get("why") or f.get("also") or "")
            else: add("-" + g, [f"- ({t}){g}", "{", f"    return {'objc_loadWeak(&' + self.ivar(g) + ')' if weak else self.ivar(g)};", "}"], sure)
            if f["set"]:
                arg = "value" if (p["n"] if p else g) in KEYWORDS else (p["n"] if p else g)
                try:
                    lines, why = self.set_lines(g, f, s, arg), ""
                    kind = "real" if s and not s["lost"] else "open" if s else "declared"
                    why = f"no simple rule for {', '.join(s['lost'])}" if s and s["lost"] else ""
                except No as e:
                    kind, why = "open", str(e)
                    try: lines = self.set_lines(g, f, None, arg)
                    except No: lines = [l.removeprefix("    ") for l in self.unfinished({"k": "-", "n": f["set"], "t": "void", "args": [[t, arg]]})[2:-1]]
                add("-" + f["set"], [f"- (void){f['set'][:-1]}:({t}){arg}", "{", *("    " + l for l in lines), "}"], kind, why)
        # making one
        if self.base and not self.adds and "-init" in makers and not any(m["n"] in ("init", self.base["n"]) for m in methods) and self.plainly(makers["-init"]):
            sel = "-" + self.base["n"]
            init, mk = makers["-init"], makers.get(sel) or {"fields": {}, "lost": {}, "out": makers["-init"]["out"]}
            fields = {**{g: r for g, r in init["fields"].items() if isinstance(r, Const)}, **mk["fields"]}
            mk = {**mk, "m": self.base, "fields": fields, "lost": {g: x for g, x in {**init["lost"], **mk["lost"]}.items() if g not in fields}}
            if self.defaults(mk) or mk["lost"]: self.made_here[cls] = {**self.made_here[cls], sel: mk}; self.write_maker(sel, mk, {}, add)
            makers = {k: x for k, x in makers.items() if k not in ("-init", sel)}
        for sel, mk in makers.items():
            if sel[1:] == "init" and not any(m["n"] == "init" for m in methods) and (self.adds or not self.defaults(mk)) or sel[1:] not in [m["n"] for m in methods] + ["init"]: continue  # a category's init would call itself
            self.write_maker(sel, mk, makers, add)
        for sel, mk in makers.items():  # one that a class above declares, and that gives something else here
            up = self.made_here.get(c["up"], {}).get(sel)
            if self.adds or sel in used or sel == "-init" or not up or sel[1:] in [m["n"] for m in methods] or mk["lost"] or mk["out"] is None: continue
            if any(g in mk["fields"] and told(mk["fields"][g]) != told(r) for g, r in up["fields"].items()) and any(told(r) != told(Const(None)) for r in mk["fields"].values()): self.write_maker(sel, mk, makers, add)
        for m in methods:
            if "sets" not in m or m["k"] == "+" or "-" + m["n"] in used: continue
            g = getter(m["sets"])  # Darling has the getter: the setter changes what that one gives
            f, s, arg = self.others.get(g), sets.get(m["sets"]["n"]), self.arg_names(m)[0]
            if not f: continue
            way, f["set"] = f["set"], ""
            try: add("-" + m["n"], [self.head(m, [arg]), "{", *("    " + l for l in self.set_lines(g, f, s, arg)), "}"], "open" if s and s["lost"] else "real" if s else "declared", f"no simple rule for {', '.join(s['lost'])}" if s and s["lost"] else "")
            except No as e: add("-" + m["n"], self.unfinished(m), "open", str(e))
            f["set"] = way
        for m in methods:
            k = m["k"] + m["n"]
            if k in used: continue
            if re.match(r"init([A-Z]|$)", m["n"]) and m["k"] == "-":
                if m["n"] == "initWithCoder:": continue
                add(k, self.unfinished(m, "self"), "unseen", "macOS could not be asked")
            elif k in called or m["k"] == "+": self.write_method(m, called.get(k), add)
            elif not NO_WRITE.match(m["n"]): add(k, self.unfinished(m), "unseen", "a method that isn't asked")
        for m in own:
            if m["k"] == "p" and "class" in m["is"]:
                self.write_method({"k": "+", "n": getter(m), "t": m["t"], "args": []}, called.get("+" + getter(m)), add)
                if setter(m): add("+" + setter(m), self.unfinished({"k": "+", "n": setter(m), "t": "void", "args": [[m["t"], "value"]]}), "unseen", "a property of the class")
        if not self.adds:
            self.write_private(cls, add)
            self.write_copy(cls, add)
            self.write_code(cls, add)
            self.write_equal(cls, makers, sets, add)
        for k in hand:
            if k and k not in used: add(k, None, "hand")
        gone = []
        for g, f in self.fields.items():
            if f["kept"] and not f["above"] and not self.adds and self.ivar(g) in "\n".join([*body, *synth]):
                if f["weak"]: gone.append(f"objc_destroyWeak(&{self.ivar(g)});")
                elif i.code(f["t"]) in OBJECT and not f["loose"]: gone.append(f"[{self.ivar(g)} release];")
        if gone and "-dealloc" not in hand: body.append("\n".join(["- (void)dealloc", "{", *("    " + g for g in gone), "    [super dealloc];", "}"]))
        if c["up"] and any("[super init]" in b for b in body): self.kept_back(c["up"], "init")
        kept = [(words(f["t"]), self.ivar(g), f) for g, f in self.fields.items() if f["kept"] and not f["above"] and not self.adds]
        kept = [(i.real(t) if i.frozen(t) else t, v, f) for t, v, f in kept]
        return ("\n".join(synth) + "\n\n" if synth else "") + "\n\n".join(body), kept

    KINDS = {"B": "boolValue", "q": "longLongValue", "Q": "unsignedLongLongValue", "i": "intValue", "I": "unsignedIntValue", "d": "doubleValue", "f": "floatValue", "s": "shortValue", "S": "unsignedShortValue", "c": "charValue", "C": "unsignedCharValue"}

    def kept_beside(self, g):
        """How a category reads what it keeps with an object of a class that is written elsewhere"""
        f = self.fields[g]
        c, t = self.i.code(f["t"]), words(f["t"])
        there = f"objc_getAssociatedObject(self, @selector({g}))"
        if f.get("first"):  # what it is until something else is said
            usual = self.literal(f["first"].x, f["t"])
            if c in OBJECT:
                keep = [] if re.match(r'@"', usual) or re.fullmatch(r"[A-Z]\w+", usual) else [f"    objc_setAssociatedObject(self, @selector({g}), value, OBJC_ASSOCIATION_RETAIN_NONATOMIC);"]
                return [f"id value = {there};", "", "if (value == nil) {", f"    value = {usual};", *keep, "}", "return value == [NSNull null] ? nil : value;"]
            if c in self.KINDS: return [f"NSNumber *value = {there};", "", f"return value != nil ? [value {self.KINDS[c]}] : {usual};"]
            return [f"NSValue *kept = {there};", f"{declare(t, 'value')} = {usual};", "", "[kept getValue: &value];", "return value;"]
        if c in OBJECT or c == "#": return [f"return {there};"]
        if c in self.KINDS: return [f"return [{there} {self.KINDS[c]}];"]
        if c.startswith("^{") and "__CF" in c or "Ref" in plain(f["t"]): return [f"return ({t}){there};"]
        return [f"NSValue *kept = {there};", f"{declare(t, 'value')} = {{ 0 }};" if c[0] in "{(" else f"{declare(t, 'value')} = 0;", "", "[kept getValue: &value];", "return value;"]

    # ---- a class that Darling has already, and that only gets what it lacks

    def kept_there(self, cls, own):
        """What Darling's own class answers itself: {property: {"t": type, "set": its setter if there is one, "in": the instance variable that it is kept in}}"""
        me, out, ours = self.i.classes[cls]["adds"], {}, {m["n"] for m in own if m["k"] == "-"}
        for m in self.asker.members(cls):
            if m["k"] == "p" and "class" not in m["is"]: g, s = getter(m), setter(m)
            elif m["k"] == "-" and not m["args"] and self.i.code(m["t"]) != "v" and not NO_CALL.match(m["n"]): g, s = m["n"], ""
            else: continue
            s = s or f"set{g[:1].upper()}{g[1:]}:"
            if g not in out: out[g] = {"t": m["t"], "p": m if m["k"] == "p" else None, "set": s if s in ours or self.there.answers(me, "-", s) else "", "in": self.variable(me, m, g), "kept": True, "weak": False, "loose": m["k"] == "p" and bool({"assign", "unsafe_unretained", "weak"} & set(m["is"]))}
        return out

    def variable(self, me, m, g):
        """The instance variable of Darling's class that has this property's name and type, or "" """
        have, c = self.ivars.get(me, {}), self.i.code(m["t"])
        for n in dict.fromkeys(["_" + m["n"], "_" + g, m["n"], g, *(["_" + g[2:3].lower() + g[3:]] if re.match(r"is[A-Z]", g) else [])]):
            if n in have and (have[n] == c or c == "@" and have[n].startswith("@") and have[n] != "@?" or c in "qQ" and have[n] in ("q", "Q")): return n
        return ""

    def places(self, cls):
        """Where a category has the properties from that it adds: always the same, from the class's own variable, following from another property, or kept beside the object"""
        there = {g: f for g, f in self.others.items() if self.there and self.there.answers(self.me, "-", g)}
        for g, f in self.fields.items():
            f["in"] = self.variable(self.me, f["p"] or {"n": g, "t": f["t"]}, g) if self.others or self.i.classes[cls].get("own") else ""
            got = self.follows(cls, g, f, there)
            f["always"] = f["from"] = f["first"] = None
            f["kept"] = True
            if got and got[0] is None and not f["set"] and not f["in"]: f["always"], f["kept"] = got[1], False
            elif got and got[0] and not f["in"]: f["from"] = got
            elif got and got[0] is None and not f["in"]:
                if got[1].x not in (None, 0, False): f["first"] = got[1]
            elif not f["in"]:
                first = self.at_first(cls, g)
                if first is not None and first.x not in (None, 0, False): f["first"] = first
                if self.i.classes[cls].get("own"): f["why"], f["also"] = self.otherwise(cls, g, f, first)
            if f["first"]:
                try: self.literal(f["first"].x, f["t"])
                except No: f["first"], f["why"] = None, "what it is at first can't be written down"
            f["seen"] = got is not None

    def states(self, cls):
        """What objects of this class said of themselves at one time: [({property: value}, the steps of that session)], no two alike"""
        if ("states", cls) not in self.memo:
            out, seen = [], set()
            for q in ("look", "make", "make nil", "make case", "set", "method", "method nil", "copy"):
                for s in self.by[cls][q]:
                    now = None
                    for x in s["said"]:
                        if not isinstance(x, dict): continue
                        if isinstance(x.get("has"), dict): now = dict(x["has"])
                        elif isinstance(x.get("now"), dict) and now is not None: now = {**now, **x["now"]}
                        else: continue
                        if (k := key(now)) not in seen: seen.add(k); out.append((now, s["steps"]))
            self.memo["states", cls] = out
        return self.memo["states", cls]

    def otherwise(self, cls, g, f, first):
        """What else gives a property that is kept beside the object another value than its first one and than its setter: (made in another way, one of Darling's own methods), "" if nothing does"""
        usual, made, by = first.x if first is not None else None, collections.Counter(), collections.Counter()
        ours = {m["k"] + m["n"] for m in self.i.classes[cls]["has"]}
        same = lambda x: alike(x, usual) or x in (None, 0, False) and usual in (None, 0, False)
        for q in ("look", "make", "make nil", "make case", "set", "method", "method nil", "copy"):
            for s in self.by[cls][q]:
                for step, x in zip(s["steps"], s["said"]):
                    if not isinstance(x, dict): continue
                    if isinstance(x.get("has"), dict): made[g in x["has"] and not dark(x["has"][g]) and not same(x["has"][g]) and (step.get("sel") or "")] += 1
                    elif isinstance(x.get("now"), dict) and g in x["now"] and step.get("sel") not in (f["set"], None) and "-" + step["sel"] not in ours: by[step["sel"]] += 1
        others = {k: n for k, n in made.items() if k is not False}
        if sum(others.values()) * 10 > sum(made.values()): return f"Darling's own {self.me} would have to keep it where one is made", ""
        first = [*sorted(others, key=lambda k: -others[k]), *sorted(by, key=lambda k: -by[k])]
        return "", f"-[{self.me} {first[0]}] gives it another value too" if first else ""

    def at_first(self, cls, g):
        """What a property mostly is when one was just made"""
        some = collections.Counter(key(s["said"][0]["has"][g]) for q in ("make", "make nil", "make case") for s in self.by[cls][q] if s["said"] and isinstance(s["said"][0], dict) and g in (s["said"][0].get("has") or {}))
        some = {k: n for k, n in some.items() if '"is"' not in k and '"varies"' not in k}
        return Const(json.loads(max(some, key=some.get))) if some else None

    def follows(self, cls, g, f, there):
        """(None, constant) if macOS always told the same of a property, (another property that is there, a rule over it) if it follows from that one, else None"""
        rows = [(now, steps) for now, steps in self.states(cls) if g in now and not dark(now[g])]
        below = [(now, steps) for c in self.below(cls) for now, steps in self.states(c) if g in now and not dark(now[g])]  # one of a class below it that can be changed shows more
        if below and rows and not all(alike(now[g], rows[0][0][g]) for now, _ in rows + below):
            got = self.follows_in(rows + below, g, f, there)
            if got and got[0]: return got
        return self.follows_in(rows or below, g, f, there)

    def below(self, cls):
        """The classes of the same framework that inherit from this one"""
        out, left = [], [self.i.classes[cls].get("adds", cls)]
        while left:
            for c in self.i.subs.get(left.pop(), []):
                if c not in out and self.i.classes[c]["by"] == self.framework: out.append(c); left.append(c)
        return out

    def follows_in(self, rows, g, f, there):
        if not rows: return None
        first = rows[0][0][g]
        if all(alike(now[g], first) for now, _ in rows):
            if isinstance(first, dict) and "is" in first: return None
            if first in (None, 0, False, "", []) or not echo(Const(first), [{"args": [(a, "")]} for _, steps in rows for x in steps for a in x.get("args", [])]): return None, Const(first)
        c = self.i.code(f["t"])
        order = sorted((h for h in there if h != g), key=lambda h: (self.i.code(there[h]["t"]) != c, h))
        some = {}
        for h in order:  # the same two values are one case, however often macOS said them; and what is one value of h must be one value of g, or nothing follows
            pairs, one = {}, {}
            for now, steps in rows:
                if h not in now or (a := self.told_as(now, h, steps)) is None: break
                b = self.told_as(now, g, steps)
                if one.setdefault(a[1], b[2]) != b[2]: break
                pairs.setdefault((a[0], b[0]), (now[h], now[g], a[3], a[1]))
            else:
                if len(one) > 1: some[h] = list(pairs.values())
        for h, r in some.items():
            if self.i.code(there[h]["t"]) == c and all(alike(a, b) for a, b, _, _ in r): return h, Arg(0, SAME)
        for h, r in some.items():
            cases = [{"args": [(x, "@.0")], "value": b, "before": {}} for a, b, x, _ in r]
            if any(x["args"][0][0] == {"unknown": 1} for x in cases) or len({key(x["value"]) for x in cases}) < 2: continue
            rule = self.known.explainer.rule(cases, lambda k, h=h: self.cases_of(there[h]["t"]), 1)
            if rule is None or echo(rule, cases): continue
            plain_ = lambda x: isinstance(x, (Part, Way, Count, Item, Format))
            if plain_(rule) or isinstance(rule, Either) and rule.test == "is nil" and isinstance(rule.yes, Const) and rule.yes.x in (None, 0, False) and plain_(rule.no) or isinstance(rule, Table) and len(rule.rows) > 2 and self.cases_of(there[h]["t"]):
                try: self.value(rule, f["t"], [f"[self {h}]"], [there[h]["t"]])
                except No: continue
                return h, rule
        return None

    def told_as(self, now, g, steps):
        """A property's value in one state: (as text, as text with what a session's own names stand for, as text without those names, what it was given as); None if it tells nothing"""
        k = ("told", id(now), g)
        if k not in self.memo:
            x = now[g]
            if dark(x): self.memo[k] = None
            else:
                raw, spec = key(x), given(x, steps)
                self.memo[k] = raw, key(spec) if '"is"' in raw else raw, re.sub(r'"is": "[^"]*"', '"is"', raw) if '"is"' in raw else raw, spec
        return self.memo[k]

    def usual(self, g, init):
        """What a property is without anybody saying so, or None if nobody knows"""
        f = self.fields.get(g)
        if f and not f.get("in"): return f.get("first") or Const(None)
        return init.get(g) or Const(None)

    def set_lines(self, g, f, s, arg):
        i, v, t = self.i, self.ivar(g), f["t"]
        rule = s["rule"] if s and s["rule"] is not None else Arg(0, COPY if f["p"] and "copy" in f["p"]["is"] else SAME)
        out = self.raises(s["out"], [arg], [t], f["set"]) if s and s["out"] is not None else []
        if isinstance(rule, Either) and isinstance(rule.yes, Field) and rule.yes.name == g and not (s and s["also"]):
            out += [f"if ({self.test(rule, [arg], [t])}) {{", "    return;", "}"]; rule = rule.no
        for other, r in self.in_order([(g, rule), *(s["also"] if s else {}).items()]):
            if other == g: out += self.store(g, rule, [arg], [t])
            elif other in self.fields and self.fields[other]["kept"] or other in self.others: out += self.store(other, r, [arg], [t])
            elif other not in self.fields and not isinstance(r, Field): self.needs.add((self.cls, other))
        return out

    def store(self, g, rule, args, types, fresh=False, on=""):
        """Gives a property's instance variable a new value; fresh: it has none yet"""
        stays = lambda r: isinstance(r, Field) and r.name == g
        if stays(rule): return []
        if isinstance(rule, (Either, When)) and stays(rule.yes) != stays(rule.no) and not isinstance(rule.yes, Raise) and not isinstance(rule.no, Raise):
            said, turned = self.condition(rule, args, types), stays(rule.yes)
            return [f"if ({self.unless(said) if turned else said}) {{", *("    " + l for l in self.store(g, rule.no if turned else rule.yes, args, types, fresh, on)), "}"]
        if g in self.others and g not in self.fields:  # Darling's own class has it: by its setter, or in the variable where it keeps it
            f = self.others[g]
            if f["set"]: return [f"[{on[:-2] or 'self'} {f['set']} {self.value(rule, f['t'], args, types)}];"]
            if not f["in"]: raise No(f"Darling's own {self.me} has {g}, and no way to change it")
        else: f = self.fields[g]
        if f.get("rule"): return []
        if f.get("from"):
            if isinstance(f["from"][1], Arg) and f["from"][1].how == SAME: return self.store(f["from"][0], rule, args, types, fresh, on)
            raise No(f"{g} follows from {f['from'][0]}")
        v = on + self.ivar(g)
        c = self.i.code(f["t"])
        if self.adds and not f.get("in"):
            x = self.value(rule, f["t"], args, types)
            if c in self.KINDS: x = f"@({x})"
            elif c not in OBJECT and c != "#":
                own = words(f["t"])
                if c.startswith("^{") and "__CF" in c or "Ref" in plain(f["t"]): x = f"(id){x}"
                elif re.fullmatch(r"\w+", x): x = f"[NSValue valueWithBytes: &{x} objCType: @encode({own})]"
                else: x = f"({{ {declare(own, 'one')} = {x}; [NSValue valueWithBytes: &one objCType: @encode({own})]; }})"
            if f.get("first") and c in OBJECT and x == "nil": x = "[NSNull null]"
            elif f.get("first") and c in OBJECT and not isinstance(rule, Const): x = f"{x} ?: (id)[NSNull null]"
            how = "ASSIGN" if f["weak"] or f["loose"] else "COPY_NONATOMIC" if isinstance(rule, Arg) and rule.how == COPY or f["p"] and "copy" in f["p"]["is"] else "RETAIN_NONATOMIC"
            return [f"objc_setAssociatedObject({on[:-2] or 'self'}, @selector({g}), {x}, OBJC_ASSOCIATION_{how});"]
        if f["weak"]: return [f"objc_storeWeak(&{v}, {self.value(rule, f['t'], args, types)});"]
        if c not in OBJECT or f["loose"]: return [f"{v} = {self.value(rule, f['t'], args, types)};"]
        new = self.value(rule, f["t"], args, types, True)
        if fresh: return [f"{v} = {new};"]
        if isinstance(rule, Arg): return [f"if ({v} != {args[rule.k]}) {{", f"    [{v} release];", f"    {v} = {new};", "}"]
        return ["{", f"    {declare(words(f['t']), 'was')} = {v};", f"    {v} = {new};", "    [was release];", "}"]  # the new one first: it may be the old one, or only the old one may keep it alive

    def leads_to(self, cls):
        """The designated initializer, with arguments, that init leads to in the nearest class that isn't written here: -[NSView init] sends initWithFrame:, and so does whoever makes a view. What a new object starts with belongs there"""
        for c in self.i.above(self.i.classes[cls].get("adds", cls))[1:]:
            x = self.i.classes.get(c)
            if not x or c in self.made_here: continue
            some = [m for m in x["has"] if m["k"] == "-" and "objc_designated_initializer" in (m.get("at") or []) and m["n"] != "initWithCoder:"]
            if some: return None if any(not m["args"] for m in some) else some[0]
        return None

    def plainly(self, mk):
        """Does init simply give one?"""
        return mk["out"] is None or isinstance(mk["out"], Const) and mk["out"].x == "one"

    def begins(self, sel, m, args):
        """What an initializer begins with: init, or the one that init would lead to with those arguments that belong to it"""
        if self.base is None or not m["args"]: return f"[{'self' if self.adds else 'super'} init]"
        word = lambda n: re.sub(r"^(init)?(With)?", "", n).lower()
        mine, give, any_ = [word(p) for p in m["n"].split(":")], [], False
        for p, (t, _) in zip(self.base["n"].split(":"), self.base["args"]):
            k = next((k for k, w in enumerate(mine[:len(args)]) if w == word(p) and self.i.code(m["args"][k][0]) == self.i.code(t)), None)
            any_ |= k is not None; give.append(self.zero(t) if k is None else args[k])
        if not any_: return f"[{'self' if self.adds else 'super'} init]"
        return f"[{'super' if sel == '-' + self.base['n'] or not self.adds else 'self'} " + " ".join(f"{p}: {a}" for p, a in zip(self.base["n"].split(":"), give)) + "]"

    def defaults(self, mk):
        """The properties of its own that a new object has at something other than nothing; of a class that Darling has already, all that aren't what its init makes them"""
        nothing = lambda r: isinstance(r, Const) and r.x in (None, 0, False) and not isinstance(r.x, float)
        if self.i.classes[self.cls].get("own"):
            init = self.makers(self.cls).get("-init", {"fields": {}})["fields"]
            there = {g: r for g, r in mk["fields"].items() if g in self.others or g in self.fields and self.fields[g]["kept"] and not self.fields[g].get("from")}
            return {g: r for g, r in there.items() if not (isinstance(r, Const) and isinstance(u := self.usual(g, init), Const) and (alike(u.x, r.x) or nothing(u) and nothing(r)))}
        return {g: r for g, r in mk["fields"].items() if g in self.fields and self.fields[g]["kept"] and not (isinstance(r, Const) and r.x in (None, 0, False) and not isinstance(r.x, float))}

    def head(self, m, names=None):
        t = "instancetype" if plain(m["t"]) == "instancetype" else words(m["t"])
        if not m["args"]: return f"{m['k']} ({t}){m['n']}"
        return f"{m['k']} ({t})" + " ".join(f"{p}:({words(a[0])}){n}" for p, a, n in zip(m["n"].split(":"), m["args"], names or self.arg_names(m))) + (", ..." if m.get("open") else "")

    def arg_names(self, m):
        out = []
        for k, (t, n) in enumerate(m["args"]):
            n = n or "value"
            if n in KEYWORDS or n in out: n = f"{n}Value" if n in KEYWORDS else f"{n}{k + 1}"
            out.append(n)
        return out

    def write_maker(self, sel, mk, all_, add):
        m, sign = mk["m"], sel[0]
        m = {**m, "k": sign, "n": sel[1:]}
        args, types = self.arg_names(m), [a[0] for a in m["args"]]
        lost = [f for f in mk["lost"] if f in self.fields and not self.fields[f].get("from") and not self.fields[f].get("rule") or f in self.others]
        try:
            before = self.raises(mk["out"], args, types, m["n"]) if mk["out"] is not None else []
            none = []
            r = mk["out"]
            nothing = lambda r: isinstance(r, Const) and r.x is None
            while isinstance(r, (Either, When)):
                if nothing(r.yes) or nothing(r.no):
                    said = self.condition(r, args, types)
                    none += [f"if ({said if nothing(r.yes) else self.unless(said)}) {{", "    [self release];" if sign == "-" else "", "    return nil;", "}"]
                    r = r.no if nothing(r.yes) else r.yes
                else: r = r.no if isinstance(r.yes, (Raise, Const)) and not (isinstance(r.yes, Const) and r.yes.x == "one") else r.yes
            if isinstance(r, Const) and r.x is None: none = (["[self release];"] if sign == "-" else []) + ["return nil;"]
            none = [x for x in none if x]
            whole = none[-1:] == ["return nil;"] and len(none) <= 2
            if sign == "-":
                other = None if whole or lost else self.through(sel, mk, all_, args, types)
                if whole: lines = none
                elif other: lines = before + none + [f"return {other};"]
                else:
                    put, gone = self.puts(mk, args, types)
                    lost += gone
                    put += [] if self.adds else self.inherited(mk, all_, args, types)
                    lost += mk.pop("unsaid", [])
                    start = self.begins(sel, m, args)
                    lines = before + none + ([f"return {start};"] if not put else [f"self = {start};", "if (self != nil) {", *("    " + l for l in put), "}", "return self;"])
            else:
                other = self.through(sel, mk, all_, args, types)
                again = any(s["m"] == sel and s["said"][-1:] and isinstance(s["said"][-1], dict) and s["said"][-1].get("itself") for s in self.by[self.cls]["make again"])
                made = other or self.fresh("self")
                put, gone = ([], []) if other else self.puts(mk, args, types, "made->")
                lost += gone
                if whole: lines = none
                elif again: lines = [f"static {self.me} *shared;", "static dispatch_once_t once;", "", "dispatch_once(&once, ^{", f"    shared = {made.replace('[self alloc]', f'[{self.me} alloc]')};", *("    " + l.replace("made->", "shared->") for l in put), "});", "return shared;"]
                elif put: lines = before + none + [f"{self.me} *made = [{self.fresh('self')} autorelease];", "", *put, "return made;"]
                else: lines = before + none + [f"return [{made} autorelease];"]
            add(sel, [self.head(m, args), "{", *("    " + l if l else l for l in lines), "}"], "open" if lost or mk["out"] is None else "real", f"no simple rule for {', '.join(lost)}" if lost else "" if mk["out"] is not None else "no simple rule for when it fails")
        except No as e:
            add(sel, self.unfinished(m, "self" if sign == "-" else ""), "open", str(e))

    def puts(self, mk, args, types, on=""):
        """(the lines that give a new object its properties, those that can't be said here: one of them doesn't take the others along)"""
        lines, lost, own = [], [], self.i.classes[self.cls].get("own")
        for g, r in self.defaults(mk).items():
            try: lines += self.store(g, r, args, types, not own, on)
            except No: lost.append(g)
        return lines, lost

    def inherited(self, mk, all_, args, types):
        """What a maker gives to properties that a class above it in the same framework declares, where its own init gives them something else"""
        out = []
        up = self.i.classes[self.cls]["up"]
        base = self.above_init.get(up, {})
        for g, r in mk["fields"].items():
            if g in self.fields or g not in base: continue
            f, b = base[g]
            if f.get("rule"): continue
            if isinstance(r, Const) and isinstance(b, Const) and alike(r.x, b.x): continue
            if not f["kept"]:
                self.needs.add((f["of"], g)); continue
            mine = self.fields
            self.fields = {g: f}
            try: out += self.store(g, r, args, types)
            except No: mk.setdefault("unsaid", []).append(g)
            finally: self.fields = mine
        return out

    def through(self, sel, mk, all_, args, types):
        """The call of another initializer that gives exactly the same, or None"""
        for other, o in sorted(all_.items(), key=lambda x: len(x[1]["m"]["args"])):
            if other == sel or other[0] != "-" or o["lost"] or o["out"] is None or sel[0] == "-" and len(o["m"]["args"]) <= len(mk["m"]["args"]) or "-" + o["m"]["n"] not in self.declared: continue
            if sel[0] == "+" and not o["m"]["args"] and mk["m"]["args"]: continue
            fill, ok = [None] * len(o["m"]["args"]), True
            for g, r in o["fields"].items():
                mine = mk["fields"].get(g)
                if isinstance(r, Arg):
                    if mine is None: ok = False; break
                    if isinstance(mine, Arg) and (mine.how == r.how or self.i.code(types[mine.k]) not in OBJECT): new = args[mine.k]
                    elif isinstance(mine, Const):
                        try: new = self.literal(mine.x, o["m"]["args"][r.k][0])
                        except No: ok = False; break
                    else: ok = False; break
                    if fill[r.k] not in (None, new): ok = False; break
                    fill[r.k] = new
                elif not (isinstance(r, Const) and isinstance(mine, Const) and alike(r.x, mine.x)): ok = False; break
            if not ok or None in fill or any(a not in fill for a in args): continue
            if not isinstance(o["out"], Const) and any(f == "nil" for f in fill): continue
            call = o["m"]["n"] if not fill else " ".join(f"{p}: {f}" for p, f in zip(o["m"]["n"].split(":"), fill))
            return f"[self {call}]" if sel[0] == "-" else self.fresh("self", call)
        return None

    def unfinished(self, m, gives="", why=""):
        """A method that nobody has written yet: it says so, and it fails where it can"""
        args, types = self.arg_names(m), [a[0] for a in m["args"]]
        lines = [f"NSLog(@\"Stub called: {m['k']}[{self.me} {m['n']}]\");"]
        error = "[NSError errorWithDomain: NSCocoaErrorDomain code: NSFeatureUnsupportedError userInfo: nil]"
        for a, t in zip(args, types):
            c = self.i.code(t)
            if c == "^@" and "NSError" in t: lines += [f"if ({a} != NULL) {{", f"    *{a} = {error};", "}"]
            elif c == "@?":
                result, takes = parts(self.i.real(t))
                if any("NSError" in x for x in takes) and self.i.code(result) == "v":
                    given = [error if "NSError" in x else self.zero(x) for x in takes]
                    lines += [f"if ({a} != nil) {{", "    dispatch_async(dispatch_get_global_queue(DISPATCH_QUEUE_PRIORITY_DEFAULT, 0), ^{", f"        {a}({', '.join(given)});", "    });", "}"]
        c = self.i.code(m["t"])
        if gives == "self": lines.append(f"return {self.begins('-' + m['n'], m, args)};")
        elif c != "v": lines.append(f"return {self.zero(m['t'])};")
        return [self.head(m, args), "{", *("    " + l for l in lines), "}"]

    def zero(self, t):
        c = self.i.code(t)
        return "nil" if c in OBJECT else "Nil" if c == "#" else "NO" if c == "B" else "NULL" if c[0] in "^*:" else f"({words(t)}){{0}}" if c[0] in "{(" else "0"

    def write_method(self, m, seen, add):
        k = m["k"] + m["n"]
        if m["k"] == "+" and NO_CALL.match(m["n"]) and m["n"] != "new" or m["n"] in ("new", "copyWithZone:", "mutableCopyWithZone:", "encodeWithCoder:", "isEqual:", "hash", "supportsSecureCoding"): return
        if seen is None or "out" not in seen: return add(k, self.unfinished(m), "unseen", (seen or {}).get("lost") or "macOS could not be asked")
        if seen["lost"]: return add(k, self.unfinished(m), "open", seen["lost"])
        args, types = self.arg_names(m), [a[0] for a in m["args"]]
        try:
            lines = self.raises(seen["out"], args, types, m["n"])
            void = self.i.code(m["t"]) == "v"
            early = not void and bool(self.reads_of(seen["out"]) & {g for g, r in seen["now"].items() if not (isinstance(r, Field) and r.name == g)})  # it gives what was there before
            if early:
                kind, was = words(m["t"]) if words(m["t"]) != "instancetype" else "id", self.value(seen["out"], m["t"], args, types)
                lines += [f"{declare(kind, 'was')} = {f'[[{was} retain] autorelease]' if self.i.code(m['t']) in OBJECT else was};"]
            for g, r in self.in_order(seen["now"].items()):
                if g in self.fields and self.fields[g]["kept"] or g in self.others: lines += self.store(g, r, args, types)
                elif g not in self.fields: raise No(f"it changes {g}, which a class above declares")
            if seen["error"] is not None:
                k_ = next(n for n, t in enumerate(types) if self.i.code(t) == "^@")
                lines += [f"if ({args[k_]} != NULL) {{", f"    *{args[k_]} = {self.value(seen['error'], 'NSError *', args, types)};", "}"]
            for e in seen["events"]: lines += self.event(e, args, types)
            again = m["k"] == "+" and not m["args"] and any(s["m"] == k and len(s["said"]) > 1 and s["said"][1] == {"is": "a"} for s in self.by[self.cls]["class"])
            if not void:
                r = seen["out"]
                v = "was" if early else self.value(r, m["t"], args, types)
                if again and self.i.code(m["t"]) in OBJECT and not re.match(r'@"|nil$|[A-Z]\w+$', v): lines += [f"static {declare(words(m['t']) if words(m['t']) != 'instancetype' else 'id', 'shared')};", "static dispatch_once_t once;", "", "dispatch_once(&once, ^{", f"    shared = {v.removesuffix(' autorelease]')[1:] if v.endswith(' autorelease]') else f'[{v} retain]'};", "});", "return shared;"]
                else: lines.append(f"return {v};")
            quiet = void and not lines
            if quiet: lines = ["// macOS shows no effect of this call, and nothing here depends on it."]
            add(k, [self.head(m, args), "{", *("    " + l if l else l for l in lines), "}"], "silent" if quiet else "constant" if isinstance(seen["out"], Const) and len(lines) == 1 and not void else "real")
        except No as e:
            add(k, self.unfinished(m), "open", str(e))

    def event(self, e, args, types):
        if e["who"] == "delegate":
            if "delegate" not in self.fields and "delegate" not in self.others: raise No("a delegate that a class above declares")
            p = re.findall(r"<(.*)>", self.i.real((self.fields.get("delegate") or self.others["delegate"])["t"]))
            told = {m["n"]: m for q in (p[0].split(",") if p else []) for r in self.i.adopted(q.strip()) for m in self.i.protocols[r]["has"] if m["k"] == "-"}
            if e["sel"] not in told: raise No(f"a delegate's {e['sel']}")
            m = told[e["sel"]]
            given = [self.value(r, a[0], args, types) for r, a in zip(e["args"], m["args"])]
            call = m["n"] if not given else " ".join(f"{p}: {g}" for p, g in zip(m["n"].split(":"), given))
            target = "[self delegate]"
            call = f"[{target} {call}];"
            if m.get("opt"): call = f"if ([{target} respondsToSelector: @selector({m['n']})]) {{\n    {call}\n}}"
        else:
            takes = (parts(self.i.real(types[e["who"]])) or [0, None])[1]
            if takes is None: raise No("something else than a block is called")
            call = f"if ({args[e['who']]} != nil) {{\n    {args[e['who']]}({', '.join(self.value(r, t, args, types) for r, t in zip(e['args'], takes))});\n}}"
        if e["when"] == "during": return call.split("\n")
        queue = "dispatch_get_main_queue()" if e["when"] == "later" else "dispatch_get_global_queue(DISPATCH_QUEUE_PRIORITY_DEFAULT, 0)"
        return [f"dispatch_async({queue}, ^{{", *("    " + l for l in call.split("\n")), "});"]

    # ---- copying, archiving, comparing

    def takes_up(self, cls, *protocols):
        """0 if not, 1 if this class is the first to, 2 if one above it (written here too) does already"""
        up = self.i.classes[cls]["up"]
        of = lambda c: {q for p in self.i.classes[c]["of"] for q in self.i.adopted(p)} if c in self.i.classes else set()
        if any(of(c) & set(protocols) for c in self.i.above(up)): return 2
        return 1 if of(cls) & set(protocols) else 0

    def objects(self): return [(g, f) for g, f in self.fields.items() if f["kept"]]

    def write_copy(self, cls, add):
        for selector, protocol, q in (("copyWithZone:", "NSCopying", "copy"), ("mutableCopyWithZone:", "NSMutableCopying", "mutable")):
            up = self.takes_up(cls, protocol)
            if not up or up == 2 and not self.objects(): continue
            s = next((s for s in self.by[cls]["copy"] if s["m"] == q), None)
            at = next((k for k, x in enumerate(s["steps"]) if x["do"] == q), None) if s else None
            said = s["said"][at] if s and at < len(s["said"]) else None
            if isinstance(said, dict) and said.get("itself"):
                add("-" + selector, [f"- (id){selector[:-1]}:(NSZone *)zone", "{", "    return [self retain];", "}"], "real"); continue
            looks = [x for x in s["said"][at + 1:] if isinstance(x, dict) and "equal" not in x] if s else []
            a, b = (looks + [None, None])[:2] if q == "copy" else (None, None)
            lines = [f"{cls} *copy = [super {selector[:-1]}: zone];" if up == 2 else f"{cls} *copy = [[[self class] allocWithZone: zone] init];", ""]
            for g, f in self.objects():
                if a and b and g in a and g in b and not alike(a[g], b[g]) and b[g] in (None, 0, False): continue  # macOS doesn't take it along
                v = self.ivar(g)
                if f["weak"]: lines.append(f"objc_storeWeak(&copy->{v}, [self {g}]);")
                elif self.i.code(f["t"]) in OBJECT and not f["loose"]: lines += ([f"[copy->{v} release];"] if self.starts_with_something(cls, g) else []) + [f"copy->{v} = [{v} {'copy' if f['p'] and 'copy' in f['p']['is'] else 'retain'}];"]
                else: lines.append(f"copy->{v} = {v};")
            add("-" + selector, [f"- (id){selector[:-1]}:(NSZone *)zone", "{", *("    " + l if l else l for l in lines), "    return copy;", "}"], "real" if said else "declared")

    def starts_with_something(self, cls, g):
        mk = self.made_here.get(cls, {}).get("-" + self.base["n"] if self.base else "-init") or self.made_here.get(cls, {}).get("-init")
        return bool(mk and g in mk["fields"] and not (isinstance(mk["fields"][g], Const) and mk["fields"][g].x is None))

    CODERS = {"@": "Object", "B": "Bool", "q": "Int64", "Q": "Int64", "i": "Int", "I": "Int", "s": "Int", "S": "Int", "c": "Int", "C": "Int", "d": "Double", "f": "Float"}

    def write_code(self, cls, add):
        up = self.takes_up(cls, "NSCoding", "NSSecureCoding")
        if not up: return
        s = next(iter(self.by[cls]["code"]), None)
        at = next((k for k, x in enumerate(s["steps"]) if x["do"] == "code"), None) if s else None
        said = s["said"][at] if s and at < len(s["said"]) else None
        a, b = ([x for x in s["said"][at + 1:] if isinstance(x, dict) and "equal" not in x] + [None, None])[:2] if s and at is not None else (None, None)
        secure = self.takes_up(cls, "NSSecureCoding")
        if secure == 1 or up == 1 and isinstance(said, dict) and said.get("secure"): add("+supportsSecureCoding", ["+ (BOOL)supportsSecureCoding", "{", "    return YES;", "}"], "real" if said else "declared")
        if up == 2 and not self.objects(): return
        there = [f for f in self.objects() if not f[1]["weak"] and self.i.code(f[1]["t"])[0] in "@BqQiIsScCdf{" and self.i.code(f[1]["t"]) != "@?" and not (a and b and f[0] in a and f[0] in b and not alike(a[f[0]], b[f[0]]) and b[f[0]] in (None, 0, False))]
        first = self.i.above(cls)[1:2]
        super_codes = up == 2 or any(c in self.i.classes and {q for p in self.i.classes[c]["of"] for q in self.i.adopted(p)} & {"NSCoding"} for c in self.i.above(self.i.classes[cls]["up"]))
        enc, dec = [], []
        for g, f in there:
            c, v, k = self.i.code(f["t"]), self.ivar(g), f["p"]["n"] if f["p"] else g
            if c == "@":
                enc.append(f"[coder encodeObject: {v} forKey: @\"{k}\"];")
                classes = self.classes_in(f["t"])
                got = f"[coder decodeObjectOfClass: [{classes[0]} class] forKey: @\"{k}\"]" if len(classes) == 1 else f"[coder decodeObjectOfClasses: [NSSet setWithObjects: {', '.join(f'[{x} class]' for x in classes)}, nil] forKey: @\"{k}\"]"
                dec += ([f"[{v} release];"] if self.starts_with_something(cls, g) else []) + [f"{v} = [{got} {'copy' if f['p'] and 'copy' in f['p']['is'] else 'retain'}];"]
            elif c[0] == "{":
                enc.append(f"[coder encodeObject: [NSValue valueWithBytes: &{v} objCType: @encode({words(f['t'])})] forKey: @\"{k}\"];")
                dec.append(f"[[coder decodeObjectOfClass: [NSValue class] forKey: @\"{k}\"] getValue: &{v}];")
            else:
                kind = self.CODERS[c]
                enc.append(f"[coder encode{kind}: {v} forKey: @\"{k}\"];")
                dec.append(f"{v} = [coder decode{kind}ForKey: @\"{k}\"];" if not re.match(r"enum ", self.i.real(f["t"])) else f"{v} = ({words(f['t'])})[coder decode{kind}ForKey: @\"{k}\"];")
        mk = self.base and not self.adds and self.made_here.get(cls, {}).get("-" + self.base["n"])
        if mk and super_codes:  # out of a nib, which has other names for what it keeps: what isn't there stays as it is in a new one
            start = []
            for g, r in self.defaults(mk).items():
                if not isinstance(r, Const): continue
                try: lines = self.store(g, r, [], [], True)
                except No: continue
                start += lines
                f = self.fields[g]; k = f["p"]["n"] if f["p"] else g; v = self.ivar(g)
                at = [n for n, l in enumerate(dec) if f'forKey: @"{k}"' in l or f'ForKey: @"{k}"' in l]
                if not at: continue
                n = at[0]; first = n - 1 if n and dec[n - 1] == f"[{v} release];" else n
                dec[first:n + 1] = [f'if ([coder containsValueForKey: @"{k}"]) {{', *("    " + l for l in dec[first:n + 1]), "}"]
            dec = start + dec
        how = "real" if said else "declared"
        add("-encodeWithCoder:", ["- (void)encodeWithCoder:(NSCoder *)coder", "{", *(["    [super encodeWithCoder: coder];"] if super_codes else []), *("    " + l for l in enc), "}"], how)
        add("-initWithCoder:", ["- (instancetype)initWithCoder:(NSCoder *)coder", "{", f"    self = [super {'initWithCoder: coder' if super_codes else 'init'}];", *(["    if (self != nil) {", *("        " + l for l in dec), "    }"] if dec else []), "    return self;", "}"], how)

    def classes_in(self, t):
        """The classes that an archive may give for a property of this type"""
        name, inner = generics(self.i.real(t))
        if name not in self.i.classes: return ["NSObject"]
        out = [name]
        for x in inner:
            for c in self.classes_in(x):
                if c not in out: out.append(c)
        return [c for c in out if c != "NSObject"] or ["NSObject"]

    def write_equal(self, cls, makers, sets, add):
        s = next(iter(self.by[cls]["equal"]), None)
        if not s or len(s["said"]) < 3 or not isinstance(s["said"][2], dict) or not s["said"][2].get("equal") or s["said"][2].get("itself"): return
        how = s["steps"][0]
        mk = makers.get(("-" if how["do"] == "new" else "+") + how["sel"])
        counts, tested = [], set()
        touches = lambda r, k: isinstance(r, (Arg, Part, Table, Count)) and r.k == k or isinstance(r, Either) and (r.k == k or touches(r.yes, k) or touches(r.no, k))
        for x in self.by[cls]["equal with"]:
            if len(x["said"]) < 3 or not isinstance(x["said"][2], dict) or "equal" not in x["said"][2] or not mk: continue
            for g, r in mk["fields"].items():
                if touches(r, int(x["m"])):
                    tested.add(g)
                    if not x["said"][2]["equal"] and g not in counts: counts.append(g)
        order = s["m"].split()
        for n, p in enumerate(order):
            k = 4 + 4 * n
            if k >= len(s["said"]) or not isinstance(s["said"][k], dict) or "equal" not in s["said"][k]: break
            g = next((g for g, f in self.fields.items() if f["p"] and f["p"]["n"] == p), None) or p
            if not s["said"][k]["equal"] and g not in counts: counts.append(g)
        there = [g for g in counts if self.reads(g)]
        if self.takes_equal(self.i.classes[cls]["up"]) and not self.objects(): return
        lines = ["- (BOOL)isEqual:(id)object", "{", "    if (object == self) {", "        return YES;", "    }", f"    if (![object isKindOfClass: [{cls} class]]) {{", "        return NO;", "    }"]
        if there: lines += ["", f"    {cls} *other = object;", ""]
        tests, hashes = [], []
        for g in there:
            t = self.type_of(g)
            c, v = self.i.code(t), self.ivar(g) if g in self.fields and self.fields[g]["kept"] and not self.fields[g]["weak"] else f"[self {g}]"
            o = f"other->{v}" if v.startswith("_") else f"[other {g}]"
            if c == "@": tests.append(f"({v} == {o} || [{v} isEqual: {o}])"); hashes.append(f"[{v} hash]")
            elif c[0] == "{": tests.append(f"memcmp(&{v}, &{o}, sizeof({v})) == 0") if v.startswith("_") else None
            else: tests.append(f"{v} == {o}"); hashes.append(f"(NSUInteger){v}")
        tests = [t for t in tests if t]
        lines += [f"    return {(chr(10) + '        && ').join(tests) or 'YES'};", "}"]
        add("-isEqual:", lines, "real")
        add("-hash", ["- (NSUInteger)hash", "{", f"    return {' ^ '.join(hashes) or f'[[{cls} class] hash]'};", "}"], "real")
        self.equal_written.add(cls)

    def takes_equal(self, up): return any(c in self.equal_written for c in self.i.above(up))
    def reads(self, g): return g in self.fields or any(g in self.names_of.get(c, []) for c in self.i.above(self.cls)[1:])
    def type_of(self, g):
        if g in self.fields: return self.fields[g]["t"]
        return next(m["t"] for m in self.asker.members(self.cls) if (getter(m) if m["k"] == "p" else m["n"]) == g)

    # ---- the whole framework

    def write(self, only=None):
        """{class: (source of its @implementation, its instance variables)} of all classes, those above first. Once more if a class turns out to need a place that a class above it doesn't have"""
        self.writing = {c for c in self.asker.classes if only is None or c in only}
        for c in self.asker.classes:
            if self.i.classes[c].get("own"): self.by[c] = self.by[self.i.classes[c]["adds"]]
        self.known.explainer.ours = self.ours
        for _ in range(8):
            before = len(self.needs), sum(map(len, self.makes.values()))
            out = self.once(only)
            if before == (len(self.needs), sum(map(len, self.makes.values()))): break
        return out

    def once(self, only):
        self.equal_written, self.above_init, self.made_here, self.report, self.declared_privately, out = set(), {}, {}, {}, {}, {}
        self.used = {}  # {class: {instance variable of Darling's own class: its type}}
        classes = [c for c in self.asker.classes if only is None or c in only]
        done = set()
        def visit(c):
            if c in done or c not in classes: return
            done.add(c); visit(self.i.classes[c]["up"])
            if any(isinstance(x, dict) and x.get("none") == "class" for s in self.by[c]["has"] for x in s["said"][:1]): return  # macOS itself has it only in its headers
            self.names_of[c] = self.asker.names(c)
            self.declared = {m["k"] + m["n"] for m in self.own(c)}
            if self.i.classes[c].get("own"): self.declared |= {m["k"] + m["n"] for m in self.asker.members(c) if m["k"] in "+-" and self.there.answers(self.i.classes[c]["adds"], m["k"], m["n"])}
            self.made_here[c] = self.makers(c)
            out[c] = self.write_class(c)
            init = self.made_here[c].get("-init", {"fields": {}})["fields"]
            if self.adds: return
            self.above_init[c] = {**self.above_init.get(self.i.classes[c]["up"], {}), **{g: (f, init.get(g, Const(None))) for g, f in self.fields.items()}}
        for c in classes: visit(c)
        return out


if __name__ == "__main__":
    i = Interface(); known = Known(i)
    w = Writer(i, known, sys.argv[1])
    got = w.write()
    for c in sys.argv[2:] or list(got)[:3]:
        body, kept = got[c]
        print("@implementation", c); print(body); print("@end\n"); print(kept and [k[1] for k in kept]); print({k: v for k, v in w.report[c].items() if v[0] not in ("real",)})
    print(collections.Counter(v[0] for r in w.report.values() for v in r.values()))
    why = collections.Counter(re.sub(r"\b[a-z]\w*[A-Z]\w*\b", "X", v[1])[:90] for r in w.report.values() for v in r.values() if v[0] in ("open", "unseen"))
    print(*why.most_common(25), sep="\n")
    if os.environ.get("WHY") == "2":  # the answers that no rule gives, as a table
        short = lambda x: json.dumps(x, ensure_ascii=False)[:int(os.environ.get("WIDE") or 110)]
        for c in w.report:
            for sel, mk in known.makers(c).items():
                for f, some in mk["lost"].items():
                    print(f"--- {c} {sel} -> {f}")
                    for x in some: print("   ", " | ".join(short(a) for a, _ in x["args"]), "=>", short(x["value"]))
    elif os.environ.get("WHY"):
        for c, r in w.report.items():
            for k, v in r.items():
                if v[0] in ("open", "unseen"): print(c, k, *v, sep="\t")
