"""explain.py: the simplest rule that gives all the answers macOS gave. A rule is one of a few shapes: a constant, an argument (the very object or a copy), a property of an argument, another property of the object,
an array with one thing more or less, a table over one argument, or one of two rules by whether an argument is nil, zero, negative, a known case... A rule counts only if it gives every single answer.

A case is {"args": [(what was given, its label)...], "value": what macOS said, "before": {property: what it said until then}}; see probe.m for how a value is told."""
import json, os, re

SAME, COPY = "same", "copy"


def key(x): return json.dumps(x, sort_keys=True)


def alike(a, b):
    """Two told values are equal; true is not 1"""
    if a is b: return True
    x, y = type(a), type(b)
    if x is bool or y is bool: return x is y and a == b
    if x in (int, float) and y in (int, float): return a == b
    if x is not y: return False
    if x is list: return len(a) == len(b) and all(map(alike, a, b))
    if x is dict: return len(a) == len(b) and all(k in b and alike(v, b[k]) for k, v in a.items())
    return a == b


class Told:
    """How probe.m tells what it was given"""
    lax = False  # does any object of the same class count as a copy? Only when nothing better was found
    def __init__(self, constants, looks=lambda spec: None): self.constants, self.looks = constants, looks

    def handed(self, value, spec, label):
        """SAME if the value is that very argument, COPY if it is an equal other one, None if neither"""
        if isinstance(value, dict) and "was" in value: return SAME if alike(value["was"], spec) else None  # what an earlier call gave and what this one gives are equal: macOS keeps the first
        if spec is None or isinstance(spec, (bool, int, float)): return SAME if alike(value, spec) or isinstance(spec, float) and isinstance(value, (int, float)) and abs(value - spec) < 1e-6 * max(1, abs(spec)) else None
        if alike(value, {"is": label}): return SAME
        return (SAME if isinstance(spec, list) and synth.flat(spec) else COPY) if self.equal(value, spec, label) else None

    def equal(self, value, spec, label):
        if isinstance(spec, str): return value == spec
        if isinstance(spec, list):
            if (a := synth.flat(spec)) and (b := synth.flat(value)) and isinstance(value, list): return len(a) == len(b) and all(map(synth.close, a, b))  # a structure: given as one row of numbers, told in its own shape
            some = [(n, s) for n, s in enumerate(spec) if s is not None]  # probe.m leaves nothing out of a list by not putting it in
            return isinstance(value, list) and len(value) == len(some) and all(self.handed(v, s, f"{label}.{n}") for v, (n, s) in zip(value, some))
        if "n" in spec: return alike(value, spec)
        if "const" in spec: return spec["const"] in self.constants and alike(value, self.constants[spec["const"]])
        if not isinstance(value, dict): return False
        if "decimal" in value: return spec.get("on") == "NSDecimalNumber" and [str(a) for a in spec.get("args", [])[:1]] == [value["decimal"]]
        if "null" in spec: return "null" in value
        if "date" in spec: return alike(value, spec)
        if "data" in spec: return value.get("hex") == spec["data"].encode().hex()
        if "url" in spec: return value.get("url") == spec["url"]
        if "file" in spec: return value.get("url", "").rstrip("/") == "file://" + spec["file"]
        if "uuid" in spec: return alike(value, spec)
        if "text" in spec: return "Attributed" in value.get("c", "") and value.get("text") == spec["text"]
        if "error" in spec: return value.get("error") == spec["error"][0] and value.get("code") == spec["error"][1]
        if "class" in spec or "sel" in spec and "on" not in spec: return alike(value, spec)
        if "set" in spec or "ordered" in spec:
            k = "set" if "set" in spec else "ordered"
            got, want = value.get(k), spec[k]
            if not isinstance(got, list) or len(got) != len(want): return False
            left = list(got)
            for n, s in enumerate(want):
                hit = next((g for g in left if self.handed(g, s, f"{label}.{n}")), None)
                if hit is None: return False
                left.remove(hit)
            return True
        if "dict" in spec:
            got = value.get("dict")
            if not isinstance(got, list) or len(got) != len(spec["dict"]): return False
            return all(any(self.handed(g[0], k, f"{label}.k{n}") and self.handed(g[1], v, f"{label}.{n}") for g in got) for n, (k, v) in enumerate(spec["dict"]))
        if "on" in spec and isinstance(spec["on"], str): return value.get("c") == spec["on"] and "is" not in value and (self.lax or not self.differs(value, spec, label))
        return False

    def differs(self, value, spec, label):
        """In which properties an object looks different from the argument (of the same class) that it could be a copy of; None if macOS was never asked how the argument looks"""
        seen = self.looks(spec)
        if not seen or "has" not in value: return None
        return [f for f, x in value["has"].items() if f in seen and not self.still(x, seen[f], spec, label)]

    def still(self, x, was, spec, label):
        """Is what a copy says (x) what the object itself said when it was looked at alone (was)?"""
        if isinstance(x, dict) and "varies" in x or isinstance(was, dict) and "varies" in was or was == {"unknown": 1}: return True
        if alike(x, relabel(was, label)): return True
        if isinstance(was, dict) and "is" in was and was["is"].startswith("0."):  # an argument of its own: the copy may have a copy of that
            at = spec
            for n in was["is"].split(".")[1:]:
                at = at["args"] if isinstance(at, dict) and "args" in at else at.get("set") or at.get("ordered") or [] if isinstance(at, dict) else at
                if not n.isdigit() or not isinstance(at, list) or int(n) >= len(at): return False
                at = at[int(n)]
            return self.handed(x, at, label + was["is"][1:]) is not None
        if isinstance(was, list) and isinstance(x, list) and len(x) == len(was): return all(self.still(a, b, spec, label) for a, b in zip(x, was))
        if isinstance(was, dict) and isinstance(x, dict) and "has" in was and "has" in x and was.get("c") == x.get("c"): return all(self.still(x["has"].get(k), v, spec, label) for k, v in was["has"].items())
        return False


class Rule:
    cost, near = 1, False
    def holds(self, told, case): return alike(self.value(told, case), case["value"])


class Const(Rule):
    def __init__(self, x): self.x = x
    def holds(self, told, case): return alike(self.x, case["value"])
    def __repr__(self): return f"{key(self.x)[:80]}"


class Raise(Rule):
    def __init__(self, x): self.name, self.why = x["x"], x.get("why", "")
    def holds(self, told, case): return isinstance(case["value"], dict) and case["value"].get("x") == self.name
    def __repr__(self): return f"raises {self.name}"


class Arg(Rule):
    def __init__(self, k, how): self.k, self.how = k, how
    def holds(self, told, case): return told.handed(case["value"], *case["args"][self.k]) in ((SAME, COPY) if self.how == COPY else (SAME,))
    def __repr__(self): return f"argument {self.k}{' copied' if self.how == COPY else ''}"


class Field(Rule):
    def __init__(self, name): self.name = name
    def holds(self, told, case): return self.name in case["before"] and alike(case["before"][self.name], case["value"])
    def __repr__(self): return f"its {self.name}"


class Self(Rule):
    def holds(self, told, case): return alike(case["value"], {"is": "a"})
    def __repr__(self): return "itself"


class Part(Rule):
    """A property of an argument that is an object of a class macOS was asked about"""
    def __init__(self, k, name, looks): self.k, self.name, self.looks = k, name, looks
    def holds(self, told, case):
        seen = self.looks(case["args"][self.k][0])
        if case["args"][self.k][0] is None: return case["value"] in (None, 0, False)
        return bool(seen) and self.name in seen and alike(relabel(seen[self.name], case["args"][self.k][1]), case["value"])
    def __repr__(self): return f"argument {self.k}'s {self.name}"


class More(Rule):
    """The array (or set) that was there, with the argument at its end"""
    def __init__(self, name, k, less=False): self.name, self.k, self.less = name, k, less
    def holds(self, told, case):
        was, now = case["before"].get(self.name), case["value"]
        if isinstance(was, dict) and "set" in was and isinstance(now, dict) and "set" in now: was, now = was["set"], now["set"]
        if was is None: was = []
        if not isinstance(was, list) or not isinstance(now, list): return False
        if self.less: return len(now) == len(was) - 1
        return len(now) == len(was) + 1 and all(any(alike(x, y) for y in now) for x in was) and any(told.handed(x, *case["args"][self.k]) for x in now)
    def __repr__(self): return f"its {self.name} {'without' if self.less else 'and'} argument {self.k}"


class Count(Rule):
    def __init__(self, k): self.k = k
    def holds(self, told, case):
        x = case["args"][self.k][0]
        n = len(x) if isinstance(x, (str, list)) else len(next(iter(x.values()))) if isinstance(x, dict) and next(iter(x)) in ("set", "ordered", "dict") else 0 if x is None else -1
        return alike(case["value"], n)
    def __repr__(self): return f"how many argument {self.k} has"


# What public calls make of an argument: (name, what macOS would tell of the result, the call). None: not for this argument
def words_of(spec, key_): return next((a[0] for s, a in spec.get("then", []) if s == key_), None) if isinstance(spec, dict) else None
def person(s):
    if not isinstance(s, dict) or s.get("on") != "NSPersonNameComponents": return None
    return " ".join(w for w in (words_of(s, "setGivenName:"), words_of(s, "setFamilyName:")) if w) or None
def of(k, f): return lambda s: f(s[k]) if isinstance(s, dict) and k in s and "on" not in s else None
def string(f): return lambda s: f(s) if isinstance(s, str) else None
def listed(f): return lambda s: f(s) if isinstance(s, list) else None
def num(f): return lambda s: f(s) if number(s) else None
WAYS = [
    ("text", person, "[NSPersonNameComponentsFormatter localizedStringFromPersonNameComponents: {} style: NSPersonNameComponentsFormatterStyleDefault options: 0]", "@"),
    ("absoluteString", of("url", lambda u: u), "[{} absoluteString]", "@"), ("absoluteString", of("file", lambda u: "file://" + u), "[{} absoluteString]", "@"),
    ("path", of("file", lambda u: u), "[{} path]", "@"), ("path", of("url", lambda u: re.sub(r"^\w+://[^/]*|[?#].*$", "", u)), "[{} path]", "@"), ("host", of("url", lambda u: (re.match(r"\w+://([^/:?#]+)", u) or [None, None])[1]), "[{} host]", "@"),
    ("lastPathComponent", of("file", lambda u: u.rstrip("/").split("/")[-1]), "[{} lastPathComponent]", "@"), ("lastPathComponent", of("url", lambda u: re.sub(r"[?#].*$", "", u).rstrip("/").split("/")[-1]), "[{} lastPathComponent]", "@"),
    ("length", string(len), "[{} length]", "Q"), ("uppercaseString", string(lambda s: s.upper() if s.upper() != s else None), "[{} uppercaseString]", "@"), ("lowercaseString", string(lambda s: s.lower() if s.lower() != s else None), "[{} lowercaseString]", "@"),
    ("NSURL", string(lambda s: {"url": s} if ":" in s else None), "[NSURL URLWithString: {}]", "@"), ("file NSURL", string(lambda s: {"url": "file://" + s} if s.startswith("/") else None), "[NSURL fileURLWithPath: {}]", "@"),
    ("length", of("data", lambda d: len(d.encode())), "[{} length]", "Q"), ("count", listed(len), "[{} count]", "Q"),
    ("count as a number", listed(lambda l: {"n": len(l)}), "@([{} count])", "@"),
    ("integerValue", of("n", lambda n: int(n) if not isinstance(n, bool) else None), "[{} integerValue]", "q"), ("doubleValue", of("n", lambda n: float(n) if not isinstance(n, bool) else None), "[{} doubleValue]", "d"), ("boolValue", of("n", lambda n: bool(n)), "[{} boolValue]", "B"),
    ("number as a double", of("n", lambda n: {"n": n, "t": "d"}), "[NSNumber numberWithDouble: [{} doubleValue]]", "@"),
    ("NSNumber", num(lambda n: {"n": n} if isinstance(n, int) else {"n": n, "t": "d"}), "@({})", "@"), ("NSNumber", lambda s: {"n": s} if isinstance(s, bool) else None, "@({})", "@"),
    ("timeIntervalSinceReferenceDate", of("date", lambda d: float(d) if number(d) else None), "[{} timeIntervalSinceReferenceDate]", "d"),
    ("NSDate", num(lambda n: {"date": n}), "[NSDate dateWithTimeIntervalSinceReferenceDate: {}]", "@"),
    ("name", of("class", lambda c: c), "NSStringFromClass({})", "@"), ("name", of("sel", lambda c: c), "NSStringFromSelector({})", "@"),
    ("UUIDString", of("uuid", lambda u: u), "[{} UUIDString]", "@"), ("string", of("text", lambda s: s), "[{} string]", "@"),
    ("NSAttributedString", string(lambda s: {"c": "NSAttributedString", "text": s}), "[[[NSAttributedString alloc] initWithString: {}] autorelease]", "@"),
    ("not", lambda s: (not s) if isinstance(s, bool) else None, "!{}", "B"), ("negative", num(lambda n: -n if n else None), "-{}", "="),
]


class Way(Rule):
    """What a public call makes of an argument"""
    def __init__(self, k, way): self.k, self.way = k, way
    def holds(self, told, case):
        spec = case["args"][self.k][0]
        if spec is None: return case["value"] in (None, 0, False) or alike(case["value"], {"n": 0}) and "count" in self.way[0]
        got = self.way[1](spec)
        return got is not None and (alike(got, case["value"]) or isinstance(got, float) and number(case["value"]) and abs(got - case["value"]) < 1e-6 * max(1, abs(got)))
    def __repr__(self): return f"argument {self.k}'s {self.way[0]}"


class Format(Rule):
    """A text with arguments in it"""
    def __init__(self, bits): self.bits = bits  # texts and numbers of arguments
    def text(self, case):
        out = ""
        for b in self.bits:
            if isinstance(b, str): out += b; continue
            s = case["args"][b][0]
            if isinstance(s, bool) or not isinstance(s, (str, int)): return None
            out += str(s)
        return out
    def holds(self, told, case): return isinstance(case["value"], str) and self.text(case) == case["value"]
    def __repr__(self): return "text " + " ".join(repr(b) if isinstance(b, str) else f"argument {b}" for b in self.bits)


class Table(Rule):
    def __init__(self, k, rows): self.k, self.rows = k, rows  # [(argument, value)]
    def holds(self, told, case): return any(alike(a, case["args"][self.k][0]) and alike(v, case["value"]) for a, v in self.rows)
    def __repr__(self): return f"by argument {self.k}: {len(self.rows)} cases"


class Either(Rule):
    """One rule if something is true of an argument, another if not"""
    def __init__(self, test, k, limit, yes, no): self.test, self.k, self.limit, self.yes, self.no = test, k, limit, yes, no
    def __repr__(self): return f"({self.yes!r} if argument {self.k} {self.test} {self.limit if self.limit is not None else ''} else {self.no!r})"


TESTS = {"is nil": lambda x, l: x is None, "is 0": lambda x, l: number(x) and x == 0, "< 0": lambda x, l: number(x) and x < 0, "<= 0": lambda x, l: number(x) and x <= 0, "is no known case": lambda x, l: number(x) and x not in l,
         ">": lambda x, l: number(x) and x > l, "is": lambda x, l: alike(x, l), "is YES": lambda x, l: x is True}


class Its:
    """What a test asks of an argument that is an object: is its property NAME this value?"""
    def __init__(self, name, x, looks): self.name, self.x, self.looks = name, x, looks
    def __repr__(self): return f"{self.name} {self.x}"


TESTS["has"] = lambda x, l: x is not None and alike((l.looks(x) or {}).get(l.name), l.x)


def number(x): return isinstance(x, (int, float)) and not isinstance(x, bool)


def relabel(x, label):
    """What an argument's own argument 0.k was called when it was made by itself is label.k here"""
    if isinstance(x, dict): return {"is": re.sub(r"^0\.", label + ".", x["is"])} if "is" in x else {k: relabel(v, label) for k, v in x.items()}
    return [relabel(v, label) for v in x] if isinstance(x, list) else x


class Explainer:
    """looks(spec) gives what macOS said of an object made in that way, if it was asked; cases(k) the known cases of argument k's enumeration, if it has one"""
    def __init__(self, told, looks, makers=lambda c: {}, zero=lambda t: None):
        self.told, self.looks, self.makers, self.zero = told, looks, makers, zero
        self.synth = synth.Synth(self)

    def part(self, k, name): return Part(k, name, self.looks)

    def all(self, rule, cases): return all(rule.holds(self.told, c) for c in cases)

    def quick(self, cases):
        """A rule for a part of an answer: one of the simple ones, or nothing where an argument is nil"""
        if r := self.simple(cases): return r
        for k in range(len(cases[0]["args"])):
            yes, no = [c for c in cases if c["args"][k][0] is None], [c for c in cases if c["args"][k][0] is not None]
            if yes and no and (a := self.simple(yes)) and (b := self.simple(no)): return Either("is nil", k, None, a, b)
        return None

    @staticmethod
    def keys(c):
        """What was given, each as one text (kept with the case: cases are copied with new values, not with new arguments)"""
        if "keys" not in c or c["keys"][0] is not c["args"]: c["keys"] = c["args"], [key(a[0]) for a in c["args"]]
        return c["keys"][1]

    def simple(self, cases, self_too=False):
        first = cases[0]["value"]
        if isinstance(first, dict) and "x" in first:
            r = Raise(first)
            return r if self.all(r, cases) else None
        n = len(cases[0]["args"])
        given = [self.keys(c) for c in cases]
        differ = any(g != given[0] for g in given)
        constant = all(alike(first, c["value"]) for c in cases)
        if self_too and self.all(Self(), cases): return Self()
        blank = first in (None, 0, False, "", []) or first == {"dict": []}
        if constant and (differ or blank or not n): return Const(first)
        for k in range(n):
            if differ and not constant and all(g[k] == given[0][k] for g in given): continue
            for how in (SAME, COPY):
                if self.all(Arg(k, how), cases): return Arg(k, how)
        for f in cases[0]["before"]:
            if self.all(Field(f), cases): return Field(f)
        if constant and not echo(Const(first), cases): return Const(first)
        for k in range(n):
            for at in (0, -1):
                if any(isinstance(c["args"][k][0], list) and c["args"][k][0] for c in cases) and self.all(Item(k, at), cases): return Item(k, at)
        for k in range(n):
            seen = self.looks(cases[0]["args"][k][0]) if isinstance(cases[0]["args"][k][0], dict) else None
            for g in seen or {}:
                if self.all(Part(k, g, self.looks), cases) and (len({key(c["value"]) for c in cases}) > 1 or constant): return Part(k, g, self.looks)
        for f in cases[0]["before"]:
            for k in range(n):
                if self.all(More(f, k), cases): return More(f, k)
        for k in range(n):
            if self.all(Count(k), cases): return Count(k)
        for k in range(n):
            one = next((c for c in cases if c["args"][k][0] is not None), None)
            for way in WAYS if one else ():
                if way[1](one["args"][k][0]) is not None and Way(k, way).holds(self.told, one) and self.all(Way(k, way), cases): return Way(k, way)
        if r := self.altered(cases): return r
        if r := self.made(cases): return r
        if isinstance(first, str) and first and (r := Format(self.bits(first, cases[0]["args"]))) and len(r.bits) > 1 and self.all(r, cases) and differ: return r
        if r := self.listed(cases): return r
        return Const(first) if constant else None

    def listed(self, cases):
        values = [c["value"] for c in cases]
        if self.nested > 2 or not all(isinstance(v, list) for v in values): return None
        self.nested += 1
        try:
            for k in range(len(cases[0]["args"])):
                some = [c["args"][k] for c in cases]
                if all(isinstance(s, list) and len(s) == len(v) for (s, _), v in zip(some, values)) and any(values):
                    r = self.quick([{"args": [(x, f"{l}.{n}")], "value": y, "before": {}} for (s, l), v in zip(some, values) for n, (x, y) in enumerate(zip(s, v))])
                    if r is not None: return Each(k, r)
            if len({len(v) for v in values}) == 1 and 0 < len(values[0]) < 4:
                rules = [self.quick([{**c, "value": c["value"][n]} for c in cases]) for n in range(len(values[0]))]
                if all(r is not None for r in rules): return ListOf(rules)
        finally: self.nested -= 1
        return None

    def altered(self, cases):
        """A copy of an argument in which some properties are different"""
        if self.nested > 2: return None
        for k in range(len(cases[0]["args"])):
            left, same, cls = set(), 0, None
            for c in cases:
                (spec, label), v = c["args"][k], c["value"]
                if not (isinstance(spec, dict) and isinstance(spec.get("on"), str) and isinstance(v, dict) and v.get("c") == spec["on"] and "has" in v and cls in (None, v["c"])): break
                cls = v["c"]
                d = self.told.differs(v, spec, label)
                if d is None: break
                left |= set(d); same += len([f for f, x in v["has"].items() if f not in d and x not in (None, 0, False)])
            else:
                if not left or not same or not self.ours(cls) or left - set(self.ours(cls)): continue
                self.nested += 1
                try:
                    more = {}
                    for f in sorted(left):
                        r = self.quick([{**c, "value": c["value"]["has"].get(f)} for c in cases])
                        if r is None or echo(r, cases): break
                        more[f] = r
                    else: return Altered(k, cls, more)
                finally: self.nested -= 1
        return None

    def made(self, cases):
        """An object of the same class in all answers, made of the arguments in one of the ways that are known for its class"""
        values = [c["value"] for c in cases]
        cls = values[0].get("c") if isinstance(values[0], dict) else None
        if not cls or self.nested > 2 or not all(isinstance(v, dict) and v.get("c") == cls and "has" in v for v in values): return None
        self.nested += 1
        try:
            found = []
            ways = dict(self.makers(cls))
            good = lambda mk: not mk["lost"] and isinstance(mk["out"], Const) and mk["out"].x == "one"
            if self.ours(cls) and not ("-init" in ways and good(ways["-init"])):  # a class of our own can be made without anybody's leave
                ways["-init"] = {"m": {"k": "-", "n": "init", "args": [], "t": "id", "bare": 1}, "out": Const("one"), "lost": {}, "fields": {f: Const(self.zero(t)) for f, t in self.ours(cls).items()}}
            for sel, mk in ways.items():
                if not good(mk): continue
                need, left = [], set()
                for v in values:
                    row = {}
                    for f, r in mk["fields"].items():
                        if f not in v["has"]: continue
                        a = asked(r, v["has"][f], None)
                        if a is None or any(k in row and not alike(row[k], x) for k, x in a.items()): left.add(f); continue
                        row.update(a)
                    need.append(row)
                    for f, r in mk["fields"].items():  # what follows from the other arguments has to be what macOS says too
                        if f in v["has"] and f not in left and isinstance(r, (Way, Either)):
                            try: x = evaluate(r, [row.get(k) for k in range(len(mk["m"]["args"]))])
                            except Exception: continue
                            if not (isinstance(x, dict) and ("unknown" in x or "is" in x)) and not alike(x, v["has"][f]): left.add(f)
                if left and (not self.ours(cls) or left - set(self.ours(cls))): continue
                found.append((len(left), len(mk["m"]["args"]), sel, mk, need, sorted(left)))
            for _, _, sel, mk, need, left in sorted(found, key=lambda x: x[:3]):
                rules = []
                for k, (t, _) in enumerate(mk["m"]["args"]):
                    if not all(k in row for row in need): rules.append(Const(self.zero(t))); continue
                    r = self.quick([{**c, "value": row[k]} for c, row in zip(cases, need)])
                    if r is None: break
                    rules.append(r)
                if len(rules) < len(mk["m"]["args"]): continue
                more = {}
                for f in left:
                    r = self.quick([{**c, "value": v["has"].get(f)} for c, v in zip(cases, values)])
                    if r is None or echo(r, cases): break
                    more[f] = r
                if len(more) == len(left): return New(cls, sel[0], mk["m"], rules, more)
        finally: self.nested -= 1
        return None

    nested, rich = 0, os.environ.get("RICH") != "0"  # RICH=0: only the fixed shapes
    ours = staticmethod(lambda cls: None)  # {property: type} of a class whose source is written here too, so that one can be made that no public way gives

    @staticmethod
    def bits(text, args):
        out = [text]
        for k, (s, _) in sorted(enumerate(args), key=lambda x: -len(str(x[1][0]))):
            if isinstance(s, bool) or not isinstance(s, (str, int)) or not str(s): continue
            new = []
            for b in out:
                if not isinstance(b, str): new.append(b); continue
                for n, piece in enumerate(b.split(str(s))): new += ([k] if n else []) + ([piece] if piece else [])
            out = new
        return out

    def rule(self, cases, known=lambda k: None, deep=2, self_too=False):
        """The simplest rule for these cases, or None"""
        for self.told.lax in (False, True):
            try:
                for depth in range(deep + 1):  # one question about the arguments before two
                    if cases and (r := self.at(cases, known, depth, self_too)):
                        r.near = self.told.lax  # an object like it, but not all of its properties are the same
                        return r
            finally: self.told.lax = False
        if self.rich and (r := self.synth.find(cases, self_too)) is not None: return r
        if cases:
            for k in range(len(cases[0]["args"])):
                rows = {}
                for c in cases:
                    a = c["args"][k][0]
                    if not (isinstance(a, (bool, int, float)) or isinstance(a, dict) and "const" in a): break
                    if not alike(rows.setdefault(key(a), (a, c["value"]))[1], c["value"]): break
                else:
                    if len(rows) > 1: return Table(k, list(rows.values()))
        return None

    def at(self, cases, known, depth, self_too):
        if r := self.simple(cases, self_too): return r
        if not depth: return None
        best = None
        for k in range(len(cases[0]["args"])):
            values = [c["args"][k][0] for c in cases]
            tests = [("is nil", None), ("is YES", None), *([("is no known case", known(k))] if known(k) else []), ("< 0", None), ("is 0", None), ("<= 0", None)]
            tests += [(">", v) for v in sorted({v for v in values if number(v)} | {c["value"] for c in cases if number(c["value"])})]
            for test, limit in tests:
                yes = [c for c in cases if TESTS[test](c["args"][k][0], limit)]
                no = [c for c in cases if not TESTS[test](c["args"][k][0], limit)]
                if not yes or not no: continue
                a = self.simple(yes, self_too)
                if a is None or test == ">" and not (isinstance(a, Const) and alike(a.x, limit)): continue  # above a limit only the limit itself makes sense
                b = self.at(no, known, depth - 1, self_too)
                if b is None: continue
                r = Either(test, k, limit, a, b)
                if not self.odd(r): return r
                best = best or r
        for k in range(len(cases[0]["args"])) if best is None else ():
            seen = [self.looks(c["args"][k][0]) if isinstance(c["args"][k][0], dict) else None for c in cases]
            for g in next((s for s in seen if s), {}):
                given = {key(s[g]): s[g] for s in seen if s and g in s and isinstance(s[g], (bool, int))}
                if len(given) < 2: continue
                for v in given.values():
                    limit = Its(g, v, self.looks)
                    yes, no = [c for c in cases if TESTS["has"](c["args"][k][0], limit)], [c for c in cases if not TESTS["has"](c["args"][k][0], limit)]
                    if not yes or not no: continue
                    a, b = self.simple(yes, self_too), None
                    if a is None or isinstance(a, Const) and a.x not in (None, 0, False): continue
                    b = self.at(no, known, depth - 1, self_too)
                    if b is not None and not (isinstance(a, Const) and isinstance(b, Const)): return Either("has", k, limit, a, b)
        return best

    def odd(self, r):
        """A constant that isn't nothing and that only some of the answers have: more likely made of the arguments in a way we don't know"""
        if isinstance(r, Either): return self.odd(r.yes) or self.odd(r.no)
        return isinstance(r, Const) and not isinstance(r.x, (bool, int, float)) and r.x not in (None, "", []) and r.x != {"dict": []} and not (isinstance(r.x, dict) and ("x" in r.x or "class" in r.x))


def form(spec):
    """How probe.m tells a copy of what it was given; Unknown to us: None"""
    if spec is None or isinstance(spec, (str, bool, int, float)): return spec
    if isinstance(spec, list): return [form(x) for x in spec]
    if "date" in spec or "url" in spec or "uuid" in spec or "n" in spec: return spec
    if "file" in spec: return {"url": "file://" + spec["file"]}
    if "data" in spec: return {"data": len(spec["data"].encode()), "hex": spec["data"].encode().hex()}
    if "text" in spec: return {"c": "NSAttributedString", "text": spec["text"]}
    return {"unknown": 1}


def evaluate(rule, args):
    """What an object that was made of these arguments says, by its rule: as probe.m would tell it, with argument k called 0.k"""
    if isinstance(rule, Const): return rule.x
    if isinstance(rule, Arg): return args[rule.k] if args[rule.k] is None or isinstance(args[rule.k], (bool, int, float)) or isinstance(args[rule.k], dict) and "const" in args[rule.k] else {"is": f"0.{rule.k}"} if rule.how == SAME else form(args[rule.k])
    if isinstance(rule, Either): return evaluate(rule.yes if TESTS[rule.test](args[rule.k], rule.limit) else rule.no, args)
    if isinstance(rule, Way): return None if args[rule.k] is None else rule.way[1](args[rule.k])
    if isinstance(rule, synth.Composed) and (x := rule.say(None, {"args": [(a, f"0.{k}") for k, a in enumerate(args)], "before": {}})) is not synth.BLANK: return x
    return {"unknown": 1}


def said_words(x):
    """The words in the texts of a value"""
    if isinstance(x, str): return set(re.findall(r"\w{3,}", x.lower()))
    return set().union(*map(said_words, x)) if isinstance(x, list) else set().union(*(said_words(v) for k, v in x.items() if k not in ("c", "on", "sel", "is", "class", "do", "slot"))) if isinstance(x, dict) else set()


def echo(rule, cases):
    """Is there a constant in the rule that repeats what an argument said? Then macOS made it of the argument in a way that no rule here knows, and the constant is wrong for every other argument"""
    if isinstance(rule, synth.Composed): return rule.echoes(cases)
    if isinstance(rule, (New, ListOf)): return any(echo(r, cases) for r in [*rule.rules, *(rule.more.values() if isinstance(rule, New) else ())])
    if isinstance(rule, Altered): return any(echo(r, cases) for r in rule.more.values())
    if isinstance(rule, Each): return isinstance(rule.rule, Const) and echo(rule.rule, cases)
    if isinstance(rule, Either): return echo(rule.yes, [c for c in cases if TESTS[rule.test](c["args"][rule.k][0], rule.limit)]) or echo(rule.no, [c for c in cases if not TESTS[rule.test](c["args"][rule.k][0], rule.limit)])
    if isinstance(rule, Table): return any(echo(Const(v), [c for c in cases if alike(c["args"][rule.k][0], a)]) for a, v in rule.rows)
    if not isinstance(rule, Const): return False
    given = set().union(set(), *(said_words(a) for c in cases for a, _ in c["args"]))
    return bool(said_words(rule.x) & given)


def normal(x, step, steps=()):
    """Arguments of the call that is explained are called @.0, @.1..., whatever step of the session it was; {"was": what was given} is an argument of an earlier step"""
    if isinstance(x, list): return [normal(v, step, steps) for v in x]
    if not isinstance(x, dict): return x
    if "is" not in x: return {k: normal(v, step, steps) for k, v in x.items()}
    if x["is"].startswith(f"{step}."): return {"is": "@." + x["is"][len(str(step)) + 1:]}
    at = x["is"].split(".")
    if len(at) > 1 and all(a.isdigit() for a in at) and int(at[0]) < len(steps):
        s = steps[int(at[0])].get("args", [])
        for a in at[1:]:
            if isinstance(s, dict): s = s.get("set") or s.get("ordered") or s.get("args") or []
            if not isinstance(s, list) or int(a) >= len(s): return x
            s = s[int(a)]
        return {"was": s}
    return x


def unclear(x): return isinstance(x, dict) and ("varies" in x or "none" in x)


def steps_of(s):
    """[(kind, class, selector, arguments, state before, what it gave, state after)] of a history. Kind: make, call. The state: {property: value}, an argument of this very step being @.k"""
    said, steps, out = s["said"], s["steps"], []
    if not said or not isinstance(said[0], dict) or unclear(said[0]): return out
    first = steps[0]
    args = lambda j: [(a, f"@.{k}") for k, a in enumerate(steps[j].get("args", []))]
    if "x" in said[0]: return [("make", s["c"], first["sel"], args(0), {}, normal(said[0], 0, steps), None)] if first.get("sel") else out
    state = said[1] if len(said) > 1 and isinstance(said[1], dict) and not unclear(said[1]) else said[0].get("has")
    if not isinstance(state, dict): return out
    if first["do"] in ("new", "call") and first.get("on") == s["c"]:
        out.append(("make", s["c"], first["sel"], args(0), {}, "one", normal(state, 0, steps)))
    state = dict(state)
    for j, step in enumerate(steps):
        if j < 2 or step["do"] != "call": continue
        if j >= len(said) or not isinstance(said[j], dict) or "now" not in said[j]: break
        if unclear(said[j]["said"]) or unclear(said[j]["now"]): break  # from here on nobody knows the state
        before = normal(state, j, steps)
        state.update(said[j]["now"])
        out.append(("call", s["c"], step["sel"], args(j), before, normal(said[j]["said"], j, steps), normal(state, j, steps)))
    return out


class Item(Rule):
    """The first or last of an argument that is a list"""
    def __init__(self, k, at): self.k, self.at = k, at
    def holds(self, told, case):
        spec, label = case["args"][self.k]
        if not isinstance(spec, list) or not spec: return case["value"] is None and spec in (None, [])
        return told.handed(case["value"], spec[self.at], f"{label}.{self.at % len(spec)}") is not None
    def __repr__(self): return f"argument {self.k}'s {'first' if self.at == 0 else 'last'}"


class ListOf(Rule):
    """A list of things that each have a rule"""
    def __init__(self, rules): self.rules = rules
    def __repr__(self): return f"list of {self.rules}"


class Each(Rule):
    """A list with something made of each one in an argument, by a rule over argument 0"""
    def __init__(self, k, rule): self.k, self.rule = k, rule
    def __repr__(self): return f"for each of argument {self.k}: {self.rule}"


class Altered(Rule):
    """A copy of an argument, an object of a class that is written here, with some properties changed"""
    def __init__(self, k, cls, more): self.k, self.cls, self.more = k, cls, more
    def __repr__(self): return f"argument {self.k} copied with {self.more}"


class New(Rule):
    """An object made in a way that is known already, each argument by a rule of its own"""
    def __init__(self, cls, sign, m, rules, more=None): self.cls, self.sign, self.m, self.rules, self.more = cls, sign, m, rules, more or {}  # more: {property: rule}, what this way of making doesn't give
    def __repr__(self): return f"{self.sign}[{self.cls} {self.m['n']}] of {self.rules}{f' with {self.more}' if self.more else ''}"


def asked(rule, value, args):
    """What a rule of a maker says of its arguments when a property has this value: {number of the argument: its value}, or None if the property can't have this value"""
    if isinstance(rule, Const): return {} if alike(rule.x, value) else None
    if isinstance(rule, Arg): return {rule.k: value}
    if isinstance(rule, Way) and rule.way[0] in ("NSNumber",) and isinstance(value, dict) and "n" in value: return {rule.k: value["n"]}
    if isinstance(rule, Either) and rule.test == "is nil" and isinstance(rule.yes, Const) and alike(rule.yes.x, value): return {rule.k: None}
    if isinstance(rule, Either): return asked(rule.no, value, args)
    return {}  # follows from another argument: checked when Darling is asked the same


import synth  # at the end: it is made of what is above
