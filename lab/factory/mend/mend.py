#!/usr/bin/env python3
"""mend.py: puts right what Darling's own classes answer wrongly, many faults in one go, in their sources.

    mend.py find FRAMEWORK          the wrong answers and which repair fits each: $LAB/mend/FRAMEWORK/plan.json
    mend.py run FRAMEWORK           writes all repairs into the source at once, builds once, asks Darling everything that macOS was asked, and takes back each repair that didn't help or made another answer wrong.
                                    Until nothing changes. What stays is in the source tree; $LAB/mend/FRAMEWORK/{done.json,left.txt}
    mend.py blame FRAMEWORK A B     which repair breaks which of Darling's own tests: those that passed in the run A and fail in B (alltests.py). One build in which each repair can be switched off; then every test
                                    with a few repairs at a time, then with each alone. What breaks one goes into done.json's "breaks"; "mend.py settle" decides
    mend.py settle FRAMEWORK [KEY...]   the repairs that hold go into the source for good (the next search begins there); those named, those that didn't help and those that break a test are left out
    mend.py test FRAMEWORK          writes the test that goes with the settled repairs: each fresh object says what it says on macOS (Darling's tests/FRAMEWORK-starting-values.m)
    mend.py sheet FRAMEWORK [N] [CLASS...]   what no kind of repair reaches, the values that most apps read first: what macOS answers, what Darling answers, and the source that does it
    mend.py back FRAMEWORK          the sources as they were
    mend.py worth                   which kinds of repair held how often (worked.tsv, kept for ever): the next search begins with what works

The answers of macOS are in objc/learned, those of Darling come from "objc/ask.py here". A repair is one of a few kinds (KINDS): each looks at a wrong answer together with the source that gives it, and says what to write.
Judging needs no thought and no order: the answers of all repairs are asked for in the same run.

SHEETS=folder: method bodies written by hand, as many as you like in one go: FRAMEWORK*.m with "@implementation Class ... @end" and in it whole methods (each takes the place of the one with that name, or is new),
"//start LVALUE = VALUE;" (a first value for every initializer of the class), "//ivar TYPE NAME;" and "//top CODE" (a line above the implementation). Each is one repair and is judged like all others."""
import collections, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "objc"), str(HERE.parent)]
sys.dont_write_bytecode = True
import ask
from sources import Code, File, Method

LAB = Path(os.environ.get("LAB", "/srv/lab"))
TREE = LAB / "src/darling-work"
WORKED = HERE / "worked.tsv"
FOLDERS = {"AppKit": ["src/external/cocotron/AppKit"], "Foundation": ["src/external/foundation/src", "src/external/foundation/include"], "QuartzCore": ["src/external/cocotron/QuartzCore"], "CoreData": ["src/external/cocotron/CoreData"], "CoreText": ["src/external/cocotron/CoreText"]}
# What isn't the same on two computers, or in two runs
ELSEWHERE = re.compile(r"^(?:backingScaleFactor|deviceDescription|mouseLocation\w*|screen|deepestScreen|windowNumber|hash|timestamp|gState|userActivity|graphicsContext|currentEvent|windowRef|dpi\w*|processIdentifier|localizedName|visibleFrame|frame|convertedFrame|n|value|set|scrollerStyle|preferredScrollerStyle)$")
OWN = re.compile(r"\bprobe\b")  # the name of the program that asked


# ---- the evidence ----

def fresh(framework):
    """{(class, getter): {"mac": {value: times}, "here": {...}, "raises": n}} of objects that were just made, and {(class, getter): (wrong, of)} over everything"""
    head, sessions = ask.learned(framework)
    got, fixed = ask.heard(LAB / f"factory/objc/{framework}/here{os.environ.get('SAYS', '-now')}.jsonl"), ask.immutable()
    start = collections.defaultdict(lambda: {"mac": collections.Counter(), "here": collections.Counter(), "how": collections.Counter(), "seen": []})
    for s in sessions:
        g = got.get(s["id"])
        if not g: continue
        made = None
        for k, (step, said) in enumerate(zip(s["steps"], s["said"])):
            ours = g["said"][k] if k < len(g["said"]) else None
            if step["do"] == "new" or step["do"] == "call" and step.get("as") == "a" and k == 0 and str(step["on"])[:1].isupper():
                if made or not isinstance(said, dict) or not isinstance(ours, dict) or said.get("c") != ours.get("c") or "c" not in said: break
                made, how, given = said["c"], step["do"] + " " + step["sel"], step.get("args") or []
                a, b = said.get("has"), ours.get("has")
            elif step["do"] == "look" and made and step["on"] == "a": a, b = said, ours
            else: break
            if not isinstance(a, dict) or not isinstance(b, dict): continue
            for p, v in a.items():
                if p not in b or p in ("none", "x", "why"): continue
                x = start[made, p]
                same = not ask.differences(v, b[p], fixed)
                x["mac"][json.dumps(v, sort_keys=True)] += 1
                x["here"]["=" if same else json.dumps(b[p], sort_keys=True)] += 1
                x["how"][how] += 1
                if len(x["seen"]) < 3000: x["seen"].append((how, given, v, same))
    return start


def wrong(framework, says):
    """{(class, getter or method): (wrong answers, class of the session...)} for one state of Darling"""
    head, sessions = ask.learned(framework)
    got, fixed = ask.heard(LAB / f"factory/objc/{framework}/here{says}.jsonl"), ask.immutable()
    out, right, of = collections.Counter(), 0, 0
    for s in sessions:
        g = got.get(s["id"], {"said": []})
        for k, said in enumerate(s["said"]):
            if said == {"varies": 1}: continue
            of += 1
            ours = g["said"][k] if k < len(g["said"]) else {"none": g.get("end", "answer")}
            some = ask.differences(said, ours, fixed)
            right += not some
            for c, at, _, _ in some: out[c or s["c"], at or s["m"]] += 1
    return out, right, of


# ---- macOS's value as Objective-C ----

class Words:
    """Numbers by the names that the public headers give them"""
    def __init__(self):
        try:
            from interface import Interface
            self.i = Interface()
        except Exception as e: self.i, self.trouble = None, e

    def named(self, value, type):
        name = type.strip()
        if not self.i: return None
        e = self.i.enums.get(name) or self.i.enums.get(name + "_")
        if not e:
            real = self.i.real(name) if hasattr(self.i, "real") else ""
            m = re.match(r"enum (\w+)$", real or "")
            e = self.i.enums.get(m[1]) if m else None
        if not e: return None
        has = [(x[0], int(x[1])) for x in e["has"] if str(x[1]).lstrip("-").isdigit()]
        for n, v in has:
            if v == value: return n
        some, left = [], value
        for n, v in sorted(has, key=lambda x: -x[1]):
            if v > 0 and v & left == v and v & (v - 1) == 0: some.append(n); left &= ~v
        return " | ".join(reversed(some)) if some and not left else ""


WORDS = None


def number(v):
    if isinstance(v, bool): return "YES" if v else "NO"
    if isinstance(v, int): return {9223372036854775807: "NSIntegerMax", 18446744073709551615: "NSUIntegerMax", -9223372036854775808: "NSIntegerMin"}.get(v, str(v))
    if v >= 1.7e308: return "CGFLOAT_MAX"
    if 3.40282e38 < v < 3.40283e38: return "FLT_MAX"
    if v <= -1.7e308: return "-CGFLOAT_MAX"
    return repr(int(v)) if float(v).is_integer() and abs(v) < 1e9 else repr(v)


def literal(v, type):
    """macOS's value as an expression of that type; None if it can't be written down from what was recorded"""
    global WORDS
    t = re.sub(r"\b(?:const|nullable|nonnull|_Nullable|_Nonnull|__kindof|instancetype|oneway|in|out)\b", "", type).strip()
    if v is None: return "nil" if "*" in t or t in ("id", "Class", "SEL") or not t else None
    if isinstance(v, bool): return "YES" if v else "NO"
    if t in ("BOOL", "bool", "Boolean"): return {0: "NO", 1: "YES"}.get(v) if isinstance(v, int) else None
    if isinstance(v, (int, float)):
        if "*" in t or t in ("id", ""): return None
        WORDS = WORDS or Words()
        named = WORDS.named(v, t) if isinstance(v, int) else None
        if named == "": return None  # a type with names, and none of them says this
        if v == 9223372036854775807 and t == "NSRange": return None
        return named or number(v)
    if isinstance(v, str) and OWN.search(v): return None
    if isinstance(v, str): return '@"' + v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"' if "*" in t or t in ("id", "") or re.fullmatch(r"NS\w+(?:Name|Identifier|Type|Key|Mode)", t) else None
    if isinstance(v, list) and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v):
        n = [number(x) for x in v]
        if t == "NSRange" and len(v) == 2: return f"NSMakeRange({'NSNotFound' if v[0] == 9223372036854775807 else n[0]}, {n[1]})"
        if t in ("NSSize", "CGSize") and len(v) == 2: return "NSZeroSize" if v == [0, 0] else f"NSMakeSize({', '.join(n)})"
        if t in ("NSPoint", "CGPoint") and len(v) == 2: return "NSZeroPoint" if v == [0, 0] else f"NSMakePoint({', '.join(n)})"
        if t in ("NSRect", "CGRect") and len(v) == 4: return "NSZeroRect" if not any(v) else f"NSMakeRect({', '.join(n)})"
        if t == "NSEdgeInsets" and len(v) == 4: return f"NSEdgeInsetsMake({', '.join(n)})"
    if v == [] and re.match(r"NSArray\b", t): return "@[]"
    return None


# ---- the kinds of repair: each gives [{"kind", "class", "at", "edits": [[file, from, to, text]], "says"}] for one wrong value ----

def opposite(text): return {"YES": "NO", "NO": "YES"}.get(text)


class Plan:
    def __init__(self, framework):
        self.framework, self.code = framework, Code([TREE / f for f in FOLDERS[framework]])
        self.start, self.left, self.repairs = fresh(framework), [], []

    def value(self, cls, at):
        """macOS's value of a fresh one, if it always is the same, else None"""
        x = self.start.get((cls, at))
        return json.loads(next(iter(x["mac"]))) if x and len(x["mac"]) == 1 else ...

    def find(self):
        todo = collections.defaultdict(list)
        for (cls, at), x in self.start.items():
            if set(x["here"]) == {"="}: continue
            n = sum(v for k, v in x["here"].items() if k != "=")
            if ELSEWHERE.match(at): self.left.append((n, cls, at, "differs from computer to computer")); continue
            m = self.code.find(cls, at)
            if m is None: self.left.append((n, cls, at, "no such method in these sources")); continue
            owner = m[2] if isinstance(m, tuple) else m.cls
            todo[owner, at].append((cls, n))
        for (owner, at), some in sorted(todo.items()): self.one(owner, at, some)
        return self

    def one(self, owner, at, some):
        m = self.code.find(owner, at)
        what = self.code.gives(m)
        type = m[1] if isinstance(m, tuple) else m.type
        no = lambda why: [self.left.append((n, c, at, why)) for c, n in some]
        if isinstance(m, tuple) and not type: type = self.declared(owner, at)
        if (what[0] == "kept" or what[0] == "other") and (got := self.copies(owner, at, some)):
            self.repairs.append({"kind": "can't be changed", "class": owner, "at": at, **got})
            return
        if what[0] == "other": return no("the getter works it out: " + what[1])
        values = {c: self.value(c, at) for c, _ in some}
        if what[0] == "constant":
            if any(v is ... for v in values.values()): return no(f"always {what[1]} here, macOS's isn't always the same")
            everyone = {json.dumps(self.value(c, at)) for c, g in self.start if g == at and (o := self.code.find(c, at)) is m}
            if len(everyone) > 1: return no(f"always {what[1]} here, on macOS it depends on the class")
            v = next(iter(values.values()))
            text = literal(v, type)
            if text is None: return no(f"always {what[1]} here; macOS's {json.dumps(v)[:60]} can't be written down")
            keeps = self.code.find(owner, "set" + at[2:] + ":" if re.match(r"is[A-Z]", at) else "set" + at[0].upper() + at[1:] + ":")
            kind = "constant" if not keeps or isinstance(keeps, tuple) or not keeps.text.strip() else "constant though it can be set"
            self.repairs.append({"kind": kind, "class": owner, "at": at, "n": sum(n for _, n in some), "says": f"{what[1]} -> {text}", "edits": [[str(m.file.path), what[2], what[3], text]]})
            return
        lvalue, turned = what[1], what[2]
        inherited = {}
        for cls, n in sorted(some, key=lambda x: len(self.code.above(x[0]))):  # from the top down: what is right for a class is right for those below, until they say otherwise
            v = values[cls]
            if v is ...:
                got = self.split(cls, at, lvalue, turned, type)
                if isinstance(got, str): self.left.append((n, cls, at, f"kept in {lvalue}; {got}"))
                else: self.repairs.append({"kind": "starting value by initializer", "class": cls, "at": at, "n": n, **got})
                continue
            text = literal(v, type)
            if turned and text is not None: text = opposite(text)
            if text is None: self.left.append((n, cls, at, f"kept in {lvalue}; macOS's {json.dumps(v)[:60]} can't be written down")); continue
            if text in ('@""', "@[]") and not turned and not isinstance(m, tuple):  # never nothing: said where it is read, for what it is kept in is changed and let go of in other places
                at0 = m.file.text.find(";", m.body + re.search(r"return", m.text).end())
                if cls == owner and at0 < m.end: self.repairs.append({"kind": "never nothing", "class": cls, "at": at, "n": n, "says": f"{lvalue} ?: {text}", "edits": [[str(m.file.path), at0, at0, f" ?: {text}"]]})
                else: self.left.append((n, cls, at, f"kept in {lvalue}; never nothing on macOS"))
                continue
            over = next((inherited[c] for c in self.code.above(cls)[1:] if c in inherited), None)
            if over == text: continue
            makers = self.code.makers(cls)
            if not makers:
                near = next((c for c in self.code.above(cls) if self.code.makers(c)), None)
                if near and near in self.code.above(cls) and owner in self.code.above(near) and all(self.value(c, at) in (..., v) for c, g in self.start if g == at and near in self.code.above(c)): makers = self.code.makers(near)
                else: self.left.append((n, cls, at, f"kept in {lvalue}; {cls} has no initializer of its own")); continue
            edits = self.first(near, lvalue, text) if (near := makers[0].cls) else None
            if isinstance(edits, str): self.left.append((n, cls, at, f"kept in {lvalue}; {edits}")); continue
            inherited[cls] = text
            self.repairs.append({"kind": "starting value", "class": cls, "at": at, "n": n, "says": f"{lvalue} = {text}", "edits": edits})

    def split(self, cls, at, lvalue, turned, type):
        """macOS's first value isn't always the same: does it follow from the initializer that was used, or from what that was given? {"says", "edits"}, or why not"""
        by, wrong = collections.defaultdict(list), set()
        for how, given, v, same in self.start[cls, at]["seen"]:
            if not how.startswith("new "): continue
            by[how[4:]].append((given, v))
            if not same: wrong.add(how[4:])
        if not wrong: return "macOS's first value isn't always the same, and those of new ones are right"
        want = {}
        for sel, some in by.items():
            m = self.code.find(cls, sel)
            if not isinstance(m, Method) or m.cls != cls:
                if sel in wrong: return f"macOS's first value isn't always the same; {cls} has no -{sel} of its own"
                continue
            if len({json.dumps(v, sort_keys=True) for _, v in some}) == 1:
                text = literal(some[0][1], type)
                if turned and text is not None: text = opposite(text)
            else:
                k = next((k for k in range(len(m.args)) if all(len(g) > k and g[k] == v for g, v in some)), None)
                text = None if k is None or turned else m.args[k]
                if text and "*" in type: text = f"[{text} copy]"
            if text is None: return f"macOS's first value isn't always the same after -{sel}"
            want[sel] = (m, text)
        makers = self.code.makers(cls)
        edits, says = [], []
        base = {}
        for sel, (m, text) in want.items():
            if m in makers: base[sel] = text
        plain = next(iter(base.values()), None)
        for sel, (m, text) in sorted(want.items(), key=lambda x: x[1][0] not in makers):
            if m in makers:
                if sel not in wrong and all(w not in wrong for w in want): continue
                sets = self.code.sets(m, lvalue)
                if len(sets) > 1 or sets and sel in wrong and re.search(r"\b(?:" + "|".join(map(re.escape, m.args)) + r")\b", sets[0][2]) if m.args else len(sets) > 1: return f"-{sel} works it out: {sets[0][2][:50]}"
                if sets:
                    if sel in wrong: edits.append([str(m.file.path), sets[0][0], sets[0][1], text]); says.append(f"-{sel}: {text}")
                    continue
                room = self.code.room(m)
                if not room: return f"no plain place in -{sel}"
                edits.append([str(m.file.path), room[0], room[0], f"{room[1]}{lvalue} = {text};\n"]); says.append(f"-{sel}: {text}")
            else:
                on = re.search(r"\[\s*self\s+(init\w*)", m.text)
                if not on: 
                    if sel in wrong: return f"no plain place in -{sel}"
                    continue
                if text == plain and len(set(base.values())) == 1: continue
                room = self.code.room(m, "self")
                if not room: return f"no plain place in -{sel}"
                edits.append([str(m.file.path), room[0], room[0], f"{room[1]}{lvalue} = {text};\n"]); says.append(f"-{sel}: {text}")
        return {"says": f"{lvalue} = " + ", ".join(says), "edits": edits} if edits else "macOS's first value isn't always the same"

    def copies(self, owner, at, some):
        """macOS gives an attributed string that can't be changed, the same text as here: {"says", "edits"} or None"""
        m = self.code.find(owner, at)
        if not isinstance(m, Method): return None
        n = 0
        for (c, g), x in self.start.items():
            if g != at or self.code.find(c, at) is not m: continue
            if not all('"c": "NSAttributedString"' in k or k == "null" for k in x["mac"]): return None
            n += sum(v for k, v in x["here"].items() if '"c": "NSMutableAttributedString"' in k)
        if not n: return None
        edits = []
        for x in re.compile(r"\breturn\s+([^;]+);").finditer(m.file.clean, m.body, m.end):
            what = m.file.text[x.start(1):x.end(1)]
            if what.strip() not in ("nil", "NULL", "0"): edits.append([str(m.file.path), x.start(1), x.end(1), f"[[({what}) copy] autorelease]" if re.search(r"[?:](?![^\[]*\])", what) else f"[[{what} copy] autorelease]"])
        return {"n": n, "says": "a text that can't be changed", "edits": edits} if edits else None

    def sheets(self, folder):
        """The repairs that were written by hand"""
        for p in sorted(Path(folder).glob(self.framework + "*.m")):
            text = p.read_text()
            f = File(p, text)
            for part in re.finditer(r"^@implementation\s+(\w+)[^\n]*\n(.*?)^@end", text, re.S | re.M):
                cls, a, b = part[1], part.start(2), part.end(2)
                home = self.code.parts.get(cls)
                if not home: self.left.append((0, cls, p.name, "no such class in these sources")); continue
                own = Code.__new__(Code)
                own.methods, own.made = {}, {}
                own.inside(f, cls, a, b)
                extra = {"start": [], "ivar": [], "top": []}
                for m in re.finditer(r"^//(start|ivar|top) (.*)$", part[2], re.M): extra[m[1]].append(m[2].strip())
                common = [[str(home[0].path), at, at, "\n".join(extra["top"]) + "\n\n"] for at in [home[0].text.rfind("\n", 0, home[1]) + 1] if extra["top"]]
                for x in extra["ivar"]: common += self.ivar(cls, x)
                methods = list(own.methods.values())
                for k, m in enumerate(methods):
                    before = text[:m.start]
                    note = re.search(r"(?:^[ \t]*//(?!start|ivar|top)[^\n]*\n)+\Z", before, re.M)
                    whole = (note[0] if note else "") + text[m.start:m.end + 1]
                    old = self.code.methods.get((cls, m.sign, m.sel))
                    if old: edits = [[str(old.file.path), self.note(old) if note else old.start, old.end + 1, whole]]
                    else: edits = [[str(home[0].path), home[2], home[2], "\n" + whole + "\n\n"]]
                    self.repairs.append({"kind": "by hand", "class": cls, "at": m.sel, "n": 0, "says": f"{p.name}:{f.line(m.start)}", "edits": edits, "hand": True})
                for x in extra["start"]:
                    lvalue, _, value = x.rstrip(";").partition(" = ")
                    edits = self.first(cls, lvalue.strip(), value.strip())
                    if isinstance(edits, str): self.left.append((0, cls, x, edits)); continue
                    self.repairs.append({"kind": "by hand", "class": cls, "at": re.sub(r".*\W_?", "", lvalue), "n": 0, "says": x, "edits": edits, "hand": True})
                if common: self.repairs.append({"kind": "by hand", "class": cls, "at": "what the others need", "n": 0, "says": p.name, "edits": common, "hand": True, "needed": True})
        return self

    def note(self, m):
        """Where the comment that stands above a method begins"""
        t, at = m.file.text, m.start
        while (k := t.rfind("\n", 0, at - 1) + 1) < at and t[k:at].lstrip().startswith("//"): at = k
        return at

    def ivar(self, cls, declaration):
        """A new variable of the class: with the others that came later, or at the end of its own"""
        f, at = self.code.interfaces[cls]
        end = f.clean.find("@end", at)
        m = re.compile(r"^NS_(?:EXTRA|SIDE)_IVARS_END\w*\(\s*" + cls + r"\s*\)", re.M).search(f.clean, at, end) or re.compile(r"^\}", re.M).search(f.clean, at, end)
        return [[str(f.path), m.start(), m.start(), f"    {declaration}\n"]] if m else []

    def first(self, cls, lvalue, text):
        """The edits that give LVALUE its first value in every initializer of the class; or why not"""
        makers, edits = self.code.makers(cls), []
        if not makers: return "no initializer of its own"
        for w in [*makers, *self.code.makers(cls, True)]:
            sets, coder = self.code.sets(w, lvalue), w.sel == "initWithCoder:"
            plain = [s for s in sets if re.fullmatch(r"-?[\w.]+|@\"[^\"]*\"|NS(?:Make|Zero)\w+(?:\([^()]*\))?|nil|@\[\]", s[2]) and s[2] not in w.args]
            if sets and coder: continue  # it takes it from the archive
            if coder and any(self.code.sets(x, lvalue) for c in self.code.above(cls)[1:] if isinstance(x := self.code.methods.get((c, "-", "initWithCoder:")), Method)): continue  # so does a class above it: a value given here would take the archive's away
            if sets and len(plain) == len(sets) == 1: edits.append([str(w.file.path), plain[0][0], plain[0][1], text]); continue
            if sets: return f"-{w.sel} works it out: {sets[0][2][:50]}"
            room = self.code.room(w)
            if not room and coder: continue
            if not room: return f"no plain place in -{w.sel}"
            edits.append([str(w.file.path), room[0], room[0], f"{room[1]}{lvalue} = {text};\n"])
        return edits

    def declared(self, cls, at):
        for c in self.code.above(cls):
            f = self.code.interfaces.get(c)
            if not f: continue
            end = f[0].clean.find("@end", f[1])
            m = re.search(r"@property\s*(?:\([^)]*\))?\s*([^;]*?[\s*])" + (re.escape(at) if not at.startswith("is") else f"(?:{re.escape(at)}|{at[2].lower() + at[3:]})") + r"\s*(?:[A-Z_]+[^;]*)?;", f[0].clean[f[1]:end])
            if m: return m[1].strip()
        return ""


# ---- writing, building, judging ----

def key(r): return f"{r['kind']}: {r['class']}.{r['at']}"


class Mend:
    def __init__(self, framework):
        self.framework, self.place = framework, LAB / "mend" / framework
        self.place.mkdir(parents=True, exist_ok=True)
        self.before = self.place / "before"

    def back(self):
        """The sources as they were before the first repair of this search"""
        if self.before.exists():
            for p in self.before.rglob("*"):
                if p.is_file():
                    to = TREE / p.relative_to(self.before)
                    if to.read_bytes() != p.read_bytes(): shutil.copyfile(p, to)

    def write(self, repairs, switches=False):
        """All repairs into the sources. Two that want different things at one place: the first one stays.
        SWITCHES: each can be switched off while a program runs (MEND_OFF=3,17 or all; MEND_ON=3,17: only these), so that one build serves for any number of experiments; for the lab only"""
        self.back()
        files, took, n = collections.defaultdict(list), [], 0
        for r in repairs:
            clash = any(a < y and x < b or (a, b) == (x, y) and a != b for f, a, b, _ in r["edits"] for x, y, _, _ in files[f])
            if clash: r["clash"] = True; continue
            for f, a, b, text in r["edits"]: files[f].append((a, b, text, n)); n += 1
            took.append(r)
        if switches: (self.place / "switches.json").write_text(json.dumps(self.names(took), indent=1))
        for f, edits in files.items():
            if not edits: continue
            p = Path(f)
            keep = self.before / p.relative_to(TREE)
            if not keep.exists(): keep.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(p, keep)
            t = keep.read_text(errors="surrogateescape")
            if switches: edits = [(a, b, switched(t[a:b], text, k), k) for a, b, text, k in edits]
            for a, b, text, _ in sorted(edits, key=lambda x: (-x[0], -x[1], x[2]), reverse=False): t = t[:a] + text + t[b:]
            p.write_text((f'#include "{HERE}/switch.h"\n' if switches else "") + t, errors="surrogateescape")
        return took

    @staticmethod
    def names(took):
        """The switches by number: one for every place that a repair changes, so that it can be right in one initializer and wrong in another: "KEY @ 2" is its second place"""
        return {n: k for n, k in enumerate(f"{key(r)} @ {i + 1}" for r in took for i in range(len(r["edits"])))}

    def build(self):
        t = time.monotonic()
        r = subprocess.run(["bash", str(HERE.parents[1] / "cloud/try.sh"), self.framework], env={**os.environ, "PARTS": os.environ.get("PARTS", str(LAB / "parts-dev"))}, capture_output=True, text=True)
        print(f"  build {'ended' if r.returncode == 0 else 'FAILED'} after {time.monotonic() - t:.0f} s", flush=True)
        return r.returncode == 0, r.stdout + r.stderr

    def ask(self, says):
        t = time.monotonic()
        subprocess.run([sys.executable, "-B", str(HERE.parent / "objc/ask.py"), "here", self.framework], env={**os.environ, "SAYS": says, "SCORES": str(self.place / "scores.tsv"), "PARTS": os.environ.get("PARTS", str(LAB / "parts-dev"))}, stdout=(self.place / "ask.log").open("w"), stderr=subprocess.STDOUT)
        out = wrong(self.framework, says)
        print(f"  asked in {time.monotonic() - t:.0f} s: {out[1]} of {out[2]} answers are macOS's ({100 * out[1] / max(out[2], 1):.1f} %)", flush=True)
        return out


def trial(wanted):
    """The tests under many settings, side by side (alltests.py trial): the same list, each with "got": [ok or FAIL, code, seconds, what it said last]"""
    place = LAB / "cache/trial"; place.mkdir(parents=True, exist_ok=True); place.chmod(0o777)
    a, b = place / "in.json", place / "out.json"
    a.write_text(json.dumps(wanted)); a.chmod(0o666); b.unlink(missing_ok=True)
    t = time.monotonic()
    tools = HERE.parents[1]
    r = subprocess.run(["bash", str(tools / "cloud/as-lab.sh"), "env", f"MACLAB_PARTS={os.environ.get('PARTS', LAB / 'parts-dev')}", f"JOBS={os.environ.get('JOBS', '6')}", sys.executable, str(tools / "mac-suite/tools/alltests.py"), "trial", str(a), str(b)], capture_output=True, text=True)
    if not b.exists(): sys.exit(f"the trial gave nothing: {(r.stdout + r.stderr)[-1500:]}")
    out = json.loads(b.read_text())
    print(f"  {len(out)} runs in {time.monotonic() - t:.0f} s, {sum('got' not in x for x in out)} without a result", flush=True)
    return out


def blame(framework, a, b):
    """{test: the repairs that break it}. MEND_ON=these: only these repairs are in force. A test that fails with a few of them on has a culprit among them, however many there are elsewhere"""
    m = Mend(framework)
    done = json.loads((m.place / "done.json").read_text())
    read = lambda tag: {l.split("\t")[0]: l.split("\t")[1] for l in (LAB / f"scratch/all-{tag}.tsv").read_text().splitlines()}
    x, y = read(a), read(b)
    tests = sorted(n for n in x if x[n] == "ok" and y.get(n) == "FAIL")
    took = m.write(done["good"], switches=True)
    if os.environ.get("BUILT") != "1":
        ok, log = m.build()
        if not ok: print(log[-3000:]); return
    names = m.names(took)
    numbers = sorted(names)
    size = max(2, round(len(numbers) ** 0.5))
    groups = [numbers[i:i + size] for i in range(0, len(numbers), size)]
    on = lambda some: ",".join(map(str, some)) or "none"
    say = lambda x: x.get("got", ["FAIL", "no result", "0", ""])
    print(f"{len(tests)} tests that passed in {a} and fail in {b}, {len(numbers)} places of {len(took)} repairs in {len(groups)} groups", flush=True)
    first = trial([{"test": t, "env": {"MEND_ON": "none"}, "scale": s, "as": "none"} for t in tests for s in "21"] + [{"test": t, "env": {"MEND_OFF": "none"}, "scale": "2", "as": "all"} for t in tests])
    scale, said = {}, {}
    for x in first:
        if x["as"] == "none" and say(x)[0] == "ok": scale.setdefault(x["test"], x["scale"])
        if x["as"] == "all": said[x["test"]] = say(x)
    out, others = {}, {}
    for t in tests:
        if t not in scale: others[t] = "fails without any repair too"
        elif said[t][0] == "ok": others[t] = "passes with all of them this time"
    left = [t for t in tests if t not in others]
    second = trial([{"test": t, "env": {"MEND_ON": on(g)}, "scale": scale[t], "group": k} for t in left for k, g in enumerate(groups)]) if left else []
    guilty = [(x["test"], x["group"]) for x in second if say(x)[0] != "ok"]
    third = trial([{"test": t, "env": {"MEND_ON": str(n)}, "scale": scale[t], "n": n} for t, k in guilty for n in groups[k]]) if guilty else []
    for x in third:
        if say(x)[0] != "ok": out.setdefault(x["test"], []).append([names[x["n"]], say(x)[3][-240:]])
    for t in left:
        if t not in out: others[t] = "only several repairs together break it" if any(g[0] == t for g in guilty) else "no single group of repairs breaks it"
    done["breaks"], done["other tests"] = out, others
    (m.place / "done.json").write_text(json.dumps(done, indent=1))
    for t, some in sorted(out.items()):
        for k, said1 in some: print(f"{t}: {k}\n      {said1}")
    for t, why in others.items(): print(f"{t}: {why}")


def settle(framework, *without):
    """The repairs that hold, for good: what the next search begins with"""
    m = Mend(framework)
    done = json.loads((m.place / "done.json").read_text())
    keep = os.environ.get("KEEP", "").split(";")
    out = set(without) | set(done.get("bad", {})) | {k for some in done.get("breaks", {}).values() for k, _ in some if k not in keep and k.rpartition(" @ ")[0] not in keep}
    good, part = [], []
    m.back()
    now = {key(r): r for r in Plan(framework).find().repairs}  # as the rules of today would write it
    for r in done["good"]:
        if key(r) in out: continue
        wrong = [e for i, e in enumerate(r["edits"]) if f"{key(r)} @ {i + 1}" in out]
        left = [e for e in now.get(key(r), r)["edits"] if e not in wrong]
        if len(left) < len(r["edits"]) and left: part.append(f"{key(r)} ({len(left)} of {len(r['edits'])} places)")
        if left: good.append({**r, "edits": left})
    out = {key(r) for r in done["good"]} - {key(r) for r in good}
    took = m.write(good)
    remember(framework, [(r["kind"], key(r) in {key(x) for x in took}) for r in done["good"]] + [(k.split(":")[0], False) for k in done.get("bad", {}) if k not in {key(r) for r in done["good"]}])
    n = 1
    while (old := m.place / f"settled-{n}").exists(): n += 1
    m.before.rename(old)
    (old / "done.json").write_text(json.dumps({**done, "kept": [[r["class"], r["at"]] for r in took]}, indent=1))
    (m.place / "done.json").unlink()
    print(f"{framework}: {len(took)} repairs are in the source for good, {len(out)} left out: {', '.join(sorted(out))}" + (f"; in part: {', '.join(part)}" if part else ""))


# ---- the test that goes with the repairs ----

HEAD = """// CFLAGS: -framework {framework} -fobjc-arc
// Copyright (C) 2026 Darling Developers
//
// What an object says before anybody has changed it. An application reads these values, or shows what follows from them, without ever having set them.
// The values were read on macOS 27.3.1 through the public getters of objects made in the same way (tier 2); this test passes there.
#import <{framework}/{framework}.h>
#include <stdio.h>

static int failures;

static void expect(BOOL ok, const char *what)
{{
    if (!ok)
        printf("FAIL: %s\\n", what);
    failures += !ok;
}}

int main(void)
{{
    @autoreleasepool {{
{start}{body}    }}
    if (failures == 0)
        printf("PASS: {n} starting values\\n");
    return failures != 0;
}}
"""


class Spoken:
    """A recorded way of making an object, and what it says then, as Objective-C"""
    def __init__(self):
        global WORDS
        WORDS = WORDS or Words()
        self.i = WORDS.i

    def member(self, cls, name, kinds="-+p"):
        for c in self.i.above(cls):
            for m in self.i.classes[c]["has"]:
                if m["k"] in kinds and (m["n"] == name or m["k"] == "p" and f"getter={name}" in m["is"]): return m

    def value(self, v, type):
        if not isinstance(v, dict): return literal(v, type)
        if "const" in v: return v["const"]
        if "class" in v: return f"[{v['class']} class]"
        if "block" in v:
            b = re.match(r"(\w+)\s*\(\^[^)]*\)\((.*)\)$", re.sub(r"\b_?(?:nullable|nonnull|Nullable|Nonnull)\b", "", type).strip())
            return f"^{b[1]}({b[2]}) {{ return{'' if b[1] == 'void' else ' 1'}; }}" if b else None
        return self.made(v["on"], v["sel"], v.get("args", []), v["sel"].startswith("init")) if v.get("make") else None

    def made(self, cls, sel, args, new):
        m = self.member(cls, sel, "-" if new else "+p")
        if m and m.get("bad"): return None  # the headers forbid it
        if sel == "init": return f"[[{cls} alloc] init]"
        if not m: return None
        if not args: return f"[[{cls} alloc] {sel}]" if new else f"[{cls} {sel}]"
        some = [self.value(v, t) for v, (t, _) in zip(args, m["args"])]
        if None in some: return None
        said = " ".join(f"{word}: {x}" for word, x in zip(sel.split(":"), some))
        return f"[[{cls} alloc] {said}]" if new else f"[{cls} {said}]"

    def same(self, name, cls, at, v):
        """The comparison, or None"""
        m = self.member(cls, at, "-p")
        if not m: return None
        text, type = literal(v, m["t"]), re.sub(r"\b_?(?:nullable|nonnull|Nullable|Nonnull)\b", "", m["t"]).strip()
        if text is None: return None
        got = f"[{name} {at}]"
        if text in ("YES", "NO"): return f"{'' if text == 'YES' else '!'}{got}"
        if text == '@""': return f"{got} != nil && [{got} length] == 0"
        if text == "@[]": return f"{got} != nil && [{got} count] == 0"
        if text.startswith('@"'): return f"[{got} isEqual: {text}]"
        for kind in ("Size", "Point", "Rect", "Range"):
            if text.startswith((f"NSMake{kind}", f"NSZero{kind}")): return f"NSEqual{kind}s({got}, {text})"
        return None if "(" in text else f"{got} == {text}"


def test(framework):
    """Every settled repair as a line of a test: made in the plainest way that was recorded, with macOS's value"""
    place, kept = LAB / "mend" / framework, []
    for p in sorted(place.glob("settled-*/done.json")): kept += [tuple(x) for x in json.loads(p.read_text())["kept"] if tuple(x) not in kept]
    start, code, spoken = fresh(framework), Code([TREE / f for f in FOLDERS[framework]]), Spoken()
    groups, out = collections.OrderedDict(), []
    for cls, at in sorted(kept):
        for c in [cls, *sorted(k for k, g in start if g == at and k != cls and cls in code.above(k))]:
            seen = {}
            for how, given, v, same in start[c, at]["seen"] if (c, at) in start else ():
                k = json.dumps([how, given])
                if k not in seen: seen[k] = (how, given, v, same)
                elif seen[k][2] != v: seen[k] = (how, given, v, False)  # not always the same
            found = None
            for how, given, v, same in sorted(seen.values(), key=lambda x: (any(isinstance(g, dict) for g in x[1]), x[0].startswith("call"), len(x[1]), len(json.dumps(x[1])))):
                name = re.sub(r"^(?:NS|CA|WK|PDF)?([A-Z])", lambda m: m[1].lower(), c)
                if not same: continue
                made, says = spoken.made(c, how.split(" ")[1], given, how.startswith("new")), spoken.same(name, c, at, v)
                if made and says: found = (name, c, made, says); break
            if found: groups.setdefault(found[:3], []).append((at, found[3])); break
        else: out.append(f"{cls}.{at}")
    lines, n = [], 0
    for (name, cls, made), some in sorted(groups.items(), key=lambda x: x[0][1]):
        lines += [f"        {{\n            {cls} *{name} = {made};\n"]
        for at, says in some: lines.append(f"            expect({says}, \"{cls} {at}\");\n"); n += 1
        lines.append("        }\n")
    to = TREE / f"src/external/cocotron/tests/{framework.lower()}-starting-values.m"
    to.write_text(HEAD.format(framework=framework, n=n, body="".join(lines), start="        [NSApplication sharedApplication];\n" if framework == "AppKit" else ""))
    print(f"{to}: {n} values of {len(groups)} objects; {len(out)} can't be said: {', '.join(out)}")


def switched(old, new, n):
    """The text of an edit, with the old one still in it: MEND_OFF and MEND_ON choose while the program runs (switch.h)"""
    on = f"mend_on({n})"
    if m := re.fullmatch(r"\s*\?:\s*(.+)", new, re.S) if not old.strip() else None: return f" ?: ({on} ? {m[1]} : nil)"
    method = lambda t: re.match(r"((?:\s*//[^\n]*\n)*\s*[-+]\s*\([^{]*)\{(.*)\}\s*$", t, re.S)
    if m := method(new):
        before = method(old)
        if not before: return new  # a new method: it is there or it isn't
        void = re.match(r"(?:\s*//[^\n]*\n)*\s*[-+]\s*\(\s*(?:void|IBAction)\s*\)", old)
        return f"{m[1]}{{\n    if (!{on}) {{{before[2]}{' return;' if void else ''} }}\n{m[2]}}}"
    if new.rstrip().endswith(";"): return f"{re.match(r'\s*', new)[0]}if ({on}) {{ {new.strip()} }}\n" if not old.strip() else new
    if new.lstrip()[:1] in ("#", "/") or not old.strip(): return new  # a line above the class, a variable
    return f"({on} ? ({new}) : ({old}))"


def related(code, a, b): return a in code.above(b) or b in code.above(a)


def run(framework):
    m, said = Mend(framework), os.environ.get("SAYS", "-now")
    m.back()
    plan = Plan(framework).find()
    if os.environ.get("SHEETS"): plan.sheets(os.environ["SHEETS"])
    was, right, of = wrong(framework, said)
    print(f"{framework}: {right} of {of} answers are macOS's ({100 * right / of:.1f} %); {len(plan.repairs)} repairs to try", flush=True)
    bad, good = {}, []
    for round in range(int(os.environ.get("ROUNDS", "5"))):
        some = [r for r in plan.repairs if key(r) not in bad]
        took = m.write(some)
        print(f"round {round + 1}: {len(took)} repairs in {len({e[0] for r in took for e in r['edits']})} files", flush=True)
        ok, log = m.build()
        while not ok:  # what the compiler doesn't take goes out first
            lines = {(Path(f).name, int(n)) for f, n in re.findall(r"([^\s:]+\.mm?):(\d+):\d+: error", log)}
            out = blamed(m, took, lines)
            if not out: print(log[-3000:]); m.back(); return
            for r in out: bad[key(r)] = "does not compile"
            print(f"  {len(out)} do not compile: {', '.join(key(r) for r in out[:6])}", flush=True)
            some = [r for r in some if key(r) not in bad]
            took = m.write(some)
            ok, log = m.build()
        now, right2, _ = m.ask("-mend")
        out = judged(plan, took, was, now)
        if lost := missing(framework, said, "-mend"):
            print(f"  STOPPED: {lost}. What was asked isn't the whole library, so nothing was learned about the repairs", flush=True)
            return
        bad.update(out)
        good = [r for r in took if key(r) not in bad]
        print(f"  {len(good)} hold, {len(out)} go: " + ", ".join(f"{k} ({w})" for k, w in list(out.items())[:8]), flush=True)
        if not out: break
    (m.place / "done.json").write_text(json.dumps({"right before": right, "right now": right2, "of": of, "good": good, "bad": bad}, indent=1))
    quiet = [key(r) for r in good if r.get("quiet")]
    if quiet: print(f"  {len(quiet)} written by hand changed no answer: {', '.join(quiet[:12])}")
    (m.place / "left.txt").write_text("".join(f"{n:6} {c}.{at}: {why}\n" for n, c, at, why in sorted(plan.left, key=lambda x: -x[0])))
    remember(framework, [(r["kind"], key(r) in {key(g) for g in good}) for r in plan.repairs])
    print(f"{framework}: {right} -> {right2} of {of} ({100 * right / of:.1f} % -> {100 * right2 / of:.1f} %) with {len(good)} repairs; {len(plan.left)} wrong first values have no repair yet: {m.place}/left.txt")


def judged(plan, took, was, now):
    """{repair: why it goes}: those that brought no right answer, and those that made something related worse. WAS and NOW: wrong answers by class and getter"""
    out, gain = {}, {}
    for r in took:
        pairs = [(c, r["at"]) for c in {c for c, _ in [*was, *now]} if c == r["class"] or r["class"] in plan.code.above(c)]
        gain[key(r)] = sum(was[p] - now[p] for p in pairs)
        if gain[key(r)] < 0 or not gain[key(r)] and not r.get("hand"): out[key(r)] = "didn't help" if not gain[key(r)] else f"made {-gain[key(r)]} answers worse"
        elif not gain[key(r)] and not r.get("needed"): r["quiet"] = True  # written by hand, and nobody asks for it: it stays, and is named
    meant = {(c, r["at"]) for r in took for c, _ in [*was, *now] if c == r["class"] or r["class"] in plan.code.above(c)}
    worse = {p: now[p] - was[p] for p in now if now[p] > was[p] and p not in meant}
    for (c, at), n in sorted(worse.items(), key=lambda x: -x[1])[:60]:
        near = [r for r in took if key(r) not in out and related(plan.code, r["class"], c)]
        print(f"  worse: {c}.{at} by {n}; {len(near)} repairs in its classes", flush=True)
        for r in near:
            if gain[key(r)] <= n and suspicious(r["at"], at): out[key(r)] = f"made {c}.{at} worse"
    return out


def missing(framework, before, after):
    """What a repair can't be the reason of: classes and methods that were there before and are gone now, so another library was asked (the factory's half wasn't in it: 83 good repairs looked as if they had cost 3,600 answers)"""
    a, b = (ask.heard(LAB / f"factory/objc/{framework}/here{x}.jsonl") for x in (before, after))
    gone = lambda v: isinstance(v, dict) and (v.get("none") in ("class", "method") or bool(v.get("without")))
    n = collections.Counter()
    for s in ask.learned(framework)[1]:
        x, y = a.get(s["id"], {}).get("said", []), b.get(s["id"], {}).get("said", [])
        n[s["c"]] += any(gone(q) and not gone(p) for p, q in zip(x, y))
    n = +n
    return f"{sum(n.values())} sessions of {len(n)} classes find a class or method missing that was there before ({', '.join(c for c, _ in n.most_common(4))})" if sum(n.values()) > 20 else ""


def suspicious(repaired, worse):
    """Do two names have to do with each other? Words in common"""
    words = lambda s: {w.lower() for w in re.findall(r"[A-Z]?[a-z]+|[A-Z]+", s) if len(w) > 3}
    return bool(words(repaired) & words(worse))


def blamed(m, took, lines):
    """The repairs that stand at the lines that the compiler complains about"""
    out = []
    files = collections.defaultdict(list)
    for r in took:
        for f, a, b, text in r["edits"]: files[f].append((a, b, text, r))
    for f, edits in files.items():
        if Path(f).name not in {n for n, _ in lines}: continue
        t = (m.before / Path(f).relative_to(TREE)).read_text(errors="surrogateescape")
        shift = 0
        for a, b, text, r in sorted(edits, key=lambda x: (x[0], x[1], x[2])):
            line = t.count("\n", 0, a) + 1 + shift
            if any(n == Path(f).name and line <= at <= line + text.count("\n") for n, at in lines): out.append(r)
            shift += text.count("\n") - t.count("\n", a, b)
    return out


def remember(framework, some):
    """How often each kind of repair held: what the next search should begin with, and what is worth improving"""
    old = {tuple(l.split("\t")[:2]): l.split("\t")[2:] for l in WORKED.read_text().splitlines()} if WORKED.exists() else {}
    for kind in {k for k, _ in some}: old[framework, kind] = [str(sum(1 for k, _ in some if k == kind)), str(sum(ok for k, ok in some if k == kind))]
    WORKED.write_text("".join("\t".join([*k, *v]) + "\n" for k, v in sorted(old.items())))


def readers():
    """{(class, getter): how many of the apps that were run read it}: SHARE/used-*.json from farm/used.py, the newest"""
    some = sorted(Path(os.environ.get("SHARE", "/share")).glob("used-fac-*.json"))
    out = collections.Counter()
    if some:
        for method, apps in json.loads(some[-1].read_text()).items():
            if x := re.match(r"-(\w+) (\S+)$", method): out[x[1], x[2]] = len(apps)
    return out


def sheet(framework, most="40", *classes):
    p, reads, shown = Plan(framework).find(), readers(), set()
    def weight(x):
        m = p.code.find(x[1], x[2])
        owner = m[2] if isinstance(m, tuple) else m.cls if m else x[1]
        return (reads[owner, x[2]] or reads[x[1], x[2]], x[0])
    for x in sorted(p.left, key=weight, reverse=True):
        n, cls, at, why = x
        m = p.code.find(cls, at)
        if classes and cls not in classes or (id(m) in shown and m): continue
        shown.add(id(m))
        if len(shown) > int(most): break
        v = p.start.get((cls, at))
        if not v: continue
        print(f"== {cls}.{at}  read by {weight(x)[0]} apps, {n} times wrong here: {why}")
        for k, c in v["mac"].most_common(3): print(f"   macOS   {c:4} {k[:240]}")
        for k, c in v["here"].most_common(3): print(f"   Darling {c:4} {k[:160]}")
        print("   made by " + ", ".join(k for k, _ in v["how"].most_common(4)))
        if isinstance(m, tuple): print(f"   kept in {m[0]}")
        elif m: print(f"   {m.file.path.relative_to(TREE)}:{m.file.line(m.start)}\n" + "\n".join("      " + l for l in m.file.text[m.start:m.end + 1].splitlines()[:28]))


def main(what, framework="", *_):
    if what == "find":
        p = Plan(framework).find()
        place = LAB / "mend" / framework
        place.mkdir(parents=True, exist_ok=True)
        (place / "plan.json").write_text(json.dumps(p.repairs, indent=1))
        kinds = collections.Counter(r["kind"] for r in p.repairs)
        print(f"{framework}: {len(p.repairs)} repairs ({', '.join(f'{n} {k}' for k, n in kinds.most_common())}) for {sum(r['n'] for r in p.repairs)} wrong values; {len(p.left)} without one, {sum(x[0] for x in p.left)} values")
        for r in sorted(p.repairs, key=lambda r: -r["n"])[:int(os.environ.get("SHOW", "30"))]: print(f"{r['n']:6} {key(r)}: {r['says']}  [{', '.join(Path(e[0]).name for e in r['edits'])}]")
        why = collections.Counter()
        for n, c, at, w in p.left: why[re.sub(r"kept in [^;]+; |: .*|\b-init\S*", "", w)[:60]] += 1
        print("without:", *(f"{n} {w}" for w, n in why.most_common(14)), sep="\n   ")
    elif what == "run": run(framework)
    elif what == "judge":  # what is there now, once more: without writing or building anything
        done, plan = json.loads((LAB / "mend" / framework / "done.json").read_text()), Plan(framework)
        (was, a, of), (now, b, _) = wrong(framework, os.environ.get("SAYS", "-now")), wrong(framework, "-mend")
        print(missing(framework, os.environ.get("SAYS", "-now"), "-mend") or f"{framework}: {a} -> {b} of {of} ({100 * a / of:.1f} % -> {100 * b / of:.1f} %) with {len(done['good'])} repairs")
        out = judged(plan, done["good"], was, now)
        print(f"{len(done['good']) - len(out)} hold, {len(out)} go", *(f"  {k}: {w}" for k, w in out.items()), sep="\n")
    elif what == "blame": blame(framework, *_)
    elif what == "settle": settle(framework, *_)
    elif what == "test": test(framework)
    elif what == "sheet": sheet(framework, *_)
    elif what == "back": Mend(framework).back()
    elif what == "worth": print(WORKED.read_text() if WORKED.exists() else "nothing tried yet", end="")
    else: sys.exit(__doc__)


if __name__ == "__main__": main(*(sys.argv[1:] or sys.exit(__doc__)))
