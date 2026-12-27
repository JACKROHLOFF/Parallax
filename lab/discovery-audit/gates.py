#!/usr/bin/env python3
"""gates.py: which places will stop an app in Darling, all of them at once, those behind the first one too, without running anything?

    gates.py [N]            the N (40) gates with most behind them, over all recorded apps
    gates.py --app APP      one app: its gates in the order in which it meets them (gate 1, gate 2...), with macOS's answer beside Darling's
    gates.py --json OUT     the worklist for machines (out/gates.json; TRIM=n rows, 700)
    gates.py --doubles      methods for which the factory wrote a fixed or empty answer and the merged source of Darling has its own by now
    gates.py --validate     how often the prediction was right, where runs in Darling are committed: precision and recall, however bad

New here: the border recordings of macOS (farm/reference/seam-*) say what each app asks and in which of its functions; the worklists and the factory's sources say which methods of Darling do nothing, keep a value that nobody
reads, answer with a fixed value, or are never sent to the app. Both are held against each other. farm/causes.py and seam.py need a run in Darling with the recorder and see an app only as far as it gets; farm/used.py needs a
run too and knows no functions; compat/demand and compat/shape count the names in an app's file and not what it really calls; factory/objc/used.py judges single answers in the lab. No blind list is read (common.py).

How sure (`sort`):  answer     Darling's code gives one fixed value, and macOS gave this app another one
                    absent     the class wasn't there on 24 December
                    effect     the call answers nothing, on macOS it may do something; Darling's does nothing (hollow, stub) or keeps the value unread (inert)
                    callback   the system called this method of the app on macOS, and no library of Darling had the method's name (unasked.tsv)
                    cluster    as "answer" or "effect", but Darling has private classes over this one (factory/objc/stand-ins.tsv) or macOS hands out one: the object may well have its own, better answer
                    doubt      macOS showed no effect either when it was asked alone (silent), or its answer can't be held against ours
`state`: "open", or "maybe repaired" (a patch or merged file changed after the worklists touches the method, or the factory wrote it): the lists are of 24 December.
Rank: WEIGHT[sort] x apps x functions behind it. Before the first function of an app every function lies behind a gate; later, that function and those reached through it. What apps lived with in Darling (WITNESS lines of
committed runs whose app was graded as working) counts less: x (1 + runs that didn't work) / (1 + all runs that met it). The weights are a judgement, not a measurement; the columns beside them are measured."""
import collections, functools, json, lzma, os, re, subprocess, sys, tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(HERE.parent / "seam"), str(HERE.parent / "farm")]
import common, seam
from causes import IDLE

DEV = common.DEV
LISTS = DEV / "compat/worklists-2026-12-24"
WEIGHT = {"answer": 1.0, "absent": 1.0, "callback": 0.5, "effect": 0.3, "cluster": 0.05, "doubt": 0.02}
SURE = ("answer", "absent", "callback")
FIRST_WINDOW = {"makeKeyAndOrderFront:", "orderFront:", "orderFrontRegardless", "showWindow:", "runModal", "beginSheetModalForWindow:completionHandler:", "windowDidLoad"}
PRIVATE = re.compile(r"_(?!Tt)|(?:NS(?!KVONotifying_)|CI|CA|AU|WK|AV|PDF|CB|MTL|UN)[A-Z_]")  # names of the system's own classes
METHOD = re.compile(r"([+-])\[(\w+) ([\w:]+)\]")


# ---- Objective-C sources, read as text ----

def selector(head):
    """'- (void)setA:(id)a b:(int)b' -> '-setA:b:'"""
    sign, bare, depth = head.lstrip()[0], "", 0
    for c in head.lstrip()[1:]:
        depth += (c == "(") - (c == ")")
        if not depth: bare += " " if c == ")" else c
    parts = re.findall(r"(\w*)\s*:", bare)
    name = "".join(p + ":" for p in parts) if parts else (re.findall(r"\w+", bare) or [""])[0]
    return sign + name if name else ""


def methods(text):
    """{(class, "-selector"): body} of an Objective-C source"""
    out, cls, lines, i = {}, "", text.split("\n"), 0
    while i < len(lines):
        if m := re.match(r"\s*@implementation\s+(\w+)", lines[i]): cls = m[1]
        elif lines[i].startswith("@end"): cls = ""
        elif cls and re.match(r"[+-]\s*\(", lines[i]):
            head = lines[i]
            while "{" not in head and ";" not in head and i + 1 < len(lines): i += 1; head += " " + lines[i]
            body, depth = head.partition("{")[2], head.count("{") - head.count("}")
            while depth > 0 and i + 1 < len(lines) and not lines[i + 1].startswith("@end"):  # a method ends with a brace at the line's beginning, whatever braces stand in texts and #if halves
                i += 1; body += "\n" + lines[i]
                if lines[i].rstrip() == "}": break
            if s := selector(head.partition("{")[0]): out[cls, s] = body.rstrip().removesuffix("}").strip()
        i += 1
    return out


LITERAL = re.compile(r"return (nil|NULL|NO|YES|self|-?[\d.]+f?|@\"[^\"]*\"|\((?:CG|NS)\w+\)\{[{}0., ]*\}|\[NS(?:Array array|Dictionary dictionary|Set set)\])(?: /\*.*?\*/)?;")


def judged(body):
    """(kind, what it always gives) of a method's body: stub, silent, constant, empty; ("", None) if it does something"""
    stub = "Stub called:" in body
    rest = re.sub(r"NSLog\(@\"Stub called:[^;]*;|//[^\n]*", "", body).strip()
    if not rest: return ("stub" if stub else "silent" if "no effect of this call" in body else "empty"), "nothing"
    if m := LITERAL.fullmatch(rest): return ("stub" if stub else "constant"), m[1]
    return ("stub", None) if stub else ("", None)


def touched(patch):
    """(methods, text) that a patch adds to or changes: {(class, "-selector")}, and all added lines"""
    out, cls, now, file, added, hold = set(), "", "", "", [], None
    for line in patch.split("\n"):
        if m := re.match(r"\+\+\+ (\S+)", line): file, cls, now, hold = re.split(r"[+.]", Path(m[1]).name)[0], "", "", None; continue
        if line.startswith("--- "): continue
        if m := re.match(r"@@ -\S+ \+\S+ @@ ?(.*)", line): fresh, line = False, " " + m[1]
        else: fresh = line.startswith("+")
        if line[:1] not in " +": continue
        text = line[1:]
        if fresh: added.append(text)
        if m := re.match(r"\s*@implementation\s+(\w+)", text): cls, now = m[1], ""
        if hold is not None: hold += " " + text
        elif re.match(r"[+-]\s*\(", text): hold, now = text, ""
        if hold is not None and re.search(r"[{;]", hold): now, hold = ("" if ";" in hold.partition("{")[0] else selector(hold.partition("{")[0])), None
        if fresh and now: out.add((cls or file, now))
    return out, "\n".join(added)


# ---- what Darling is known not to do ----

def mentions(text, names):
    """Which of these selectors does a source name, with @selector() or by sending the message?"""
    asked, sent = set(re.findall(r"@selector\(([\w:]+)\)", text)), collections.defaultdict(list)
    first = {n.split(":")[0] for n in names if ":" in n}
    for m in re.finditer(r"\b(\w+)\s*:", text):
        if m[1] in first: sent[m[1]].append(m.start())
    ends = set(re.findall(r"\b(\w+)\]", text))
    def said(n):
        if ":" not in n: return n in ends
        return any(all(p in after for p in n.split(":")[1:-1]) for at in sent[n.split(":")[0]][:500] for after in [set(re.findall(r"(\w+)\s*:", text[at:at + 400].partition(";")[0]))])
    return {n for n in names if n in asked or said(n)}


def git(*args):
    r = subprocess.run(["git", "-C", str(DEV), *args], capture_output=True)
    return r.stdout if r.returncode == 0 else b""


def unpacked(name, data):
    return (lzma.decompress(data) if name.endswith(".xz") and data else data).decode("utf-8", "replace")


@functools.lru_cache(1)
def repairs():
    """(methods, text, merged): what patches and merged files that are younger than the worklists touch. A patch that was there before counts only with what it has gained. merged: {(class, "-selector"): (kind, gives, file)} of the whole files that wait in unfinished/in-work"""
    done, text, merged = {}, [], {}
    base = git("log", "-1", "--format=%H", "--", str(LISTS)).decode().strip()
    prefix = git("rev-parse", "--show-prefix").decode().strip()
    files = [p for d in ("factory/source", "unfinished") for p in (DEV / d).rglob("*") if p.name.endswith((".patch", ".patch.xz"))]
    changed = set(git("diff", "--name-only", "--relative", base).decode().split("\n")) if base else None
    for p in files:
        rel = str(p.relative_to(DEV))
        if changed is not None and rel not in changed: continue
        new, words = touched(unpacked(rel, p.read_bytes()))
        old, before = touched(unpacked(rel, git("show", f"{base}:{prefix}{rel}"))) if base else (set(), "")
        for m in new - old: done.setdefault(m, p.name)
        text.append("\n".join(set(words.split("\n")) - set(before.split("\n"))) if before else words)
    pack = DEV / "unfinished/in-work/merged.tar.xz"
    if pack.exists():
        with tarfile.open(pack) as t:
            for m in t:
                if m.name.endswith((".m", ".mm", ".swift")):
                    source = t.extractfile(m).read().decode("utf-8", "replace"); text.append(source)
                    if not m.name.endswith(".swift"):
                        for k, body in methods(source).items():
                            merged[k] = (*judged(body), Path(m.name).name)
                            if merged[k][0] == "": done.setdefault(k, f"merged:{Path(m.name).name}")
    return done, "\n".join(text), merged


@functools.lru_cache(1)
def factory():
    """{(class, "-selector"): (kind, gives, framework)} of everything the factory wrote; kind "" does something"""
    out = {}
    for pack in sorted((DEV / "factory/objc/written").glob("*.tar.xz")):
        with tarfile.open(pack) as t:
            for m in t:
                if m.name.endswith((".m", ".mm")):
                    for k, body in methods(t.extractfile(m).read().decode("utf-8", "replace")).items(): out[k] = (*judged(body), pack.name.split(".")[0])
    return out


@functools.lru_cache(1)
def runs():
    """{run: {app: (graded, hollow methods it met, methods it lacked)}, ...} and {run: methods that were watched}, from the committed runs in Darling"""
    import farm
    met, watched = {}, {}
    for pack in sorted((DEV / "farm/results").glob("*.tar.xz")):
        tag = pack.name.removesuffix(".tar.xz")
        if common.blind(tag): continue
        with tarfile.open(pack) as t: files = {Path(m.name).name: t.extractfile(m).read().decode("utf-8", "replace") for m in t if m.isfile()}
        watched[tag] = {k for n in ("hollow.txt", "kept.txt") for k in METHOD.findall(files.get(n, ""))}
        met[tag] = {}
        for n, text in files.items():
            if not n.endswith(".json"): continue
            r = common.loads(text); log = r.get("log") or ""
            met[tag][n[:-5]] = (farm.grade(r)[0], {k for l in re.findall(r"^WITNESS (?:hollow|kept) (\S+ [^\]]+\])", log, re.M) for k in METHOD.findall(l)},
                                {k for l in re.findall(r"doesn't have this method yet: (\S+ [^\]]+\])|unrecognized selector[^\n]*?([+-]\[[^\]]+\])", log) for k in METHOD.findall(" ".join(l))})
    return met, watched


@functools.lru_cache(1)
def declared():
    """{class: {"-selector"}}: macOS's public interface, as the factory asked macOS about it (factory/objc/learned)"""
    out = {}
    for f in sorted((DEV / "factory/objc/learned").glob("*.jsonl.xz")):
        with lzma.open(f, "rt") as lines:
            for l in lines:
                if '"q":"has"' in l[:200]:
                    r = json.loads(l); out.setdefault(r["c"], set()).update(s for step in r["steps"] for s in step.get("sels", []))
    return out


def doubles():
    """[(class, method, what the factory's gives, what the merged source of Darling does)]: the factory wrote an empty or fixed answer for what Darling's own source has by now. In one library a category's method wins over the class's own."""
    wrote, merged = factory(), repairs()[2]
    return sorted((*k, v[1] if v[1] != "nothing" else v[0], merged[k][1] or "does something") for k, v in wrote.items() if v[0] and k in merged and merged[k][0] in ("", "constant") and merged[k][1] != v[1])


def stand_ins():
    return {(p := l.split("\t"))[0]: set(p[1].split(" ")) - {p[0]} for l in common.text(DEV / "factory/objc/stand-ins.tsv").split("\n") if "\t" in l and l[0] != "#"}


def rows(name):
    return [l.split("\t") for l in common.text(LISTS / name).split("\n") if l]


class Known:
    """What was known about Darling: methods {(class, "-selector"): {kind, gives, from, repaired}}, fine (written, does something), missing classes, calls that never come"""

    def __init__(self, methods=None, fine=(), classes=None, unasked=None, public=None, clusters=()):
        self.methods, self.fine, self.classes, self.unasked, self.public, self.clusters = methods or {}, set(fine), classes or {}, unasked or {}, public or {}, clusters

    @classmethod
    def load(cls):
        done, text, merged = repairs(); wrote = factory(); known = cls(public=declared(), clusters={c for c, some in stand_ins().items() if some and c != "NSObject"})
        def add(k, kind, gives, source):
            if k in known.methods: return
            how = done.get(k) or (f"merged:{merged[k][2]} gives {merged[k][1]}" if k in merged and merged[k][0] == "constant" and merged[k][1] != gives else None) or (f"factory:{wrote[k][2]}" if not wrote.get(k, ("x",))[0] else None)
            known.methods[k] = {"kind": kind, "gives": gives, "from": source, "repaired": how}
        for k, (kind, gives, framework) in wrote.items():
            if kind: add(k, kind, gives, f"factory/{framework}")
            else: known.fine.add(k)
        yes = {tuple(l.split("\t")[0].split("]")[0][0:1]) + tuple(l.split("\t")[0][2:-1].split(" ")) for f in ("honest.tsv", "empty-here.tsv") for l in common.text(DEV / "compat/shape" / f).split("\n") if f == "empty-here.tsv" and l or l.endswith("\tyes")}
        hollow = [(r[2], r[0]) for r in rows("hollow.tsv.xz")]
        had = {m for m, _ in hollow} | {r[1] for r in rows("inert.tsv.xz")}
        newer = "c84a-4"  # the last committed list that was made from the machine code of a build
        with tarfile.open(DEV / f"farm/results/{newer}.tar.xz") as t:
            hollow += [(l, "zero" if not re.search(r" set[A-Z]\w*:\]$", l) else "setter") for l in t.extractfile(f"{newer}/hollow.txt").read().decode().split("\n") if l and l not in had]
            inert = [(r[1], "inert.tsv") for r in rows("inert.tsv.xz")]
        for m, kind in hollow:
            if (k := METHOD.fullmatch(m)) and k.groups() not in yes: add((k[2], k[1] + k[3]), kind, "nothing" if kind != "zero" else "0", "hollow.tsv" if m in had else f"{newer}/hollow.txt")
        for m, source in inert:
            if (k := METHOD.fullmatch(m)) and k.groups() not in yes: add((k[2], k[1] + k[3]), "inert", "nothing", source)
        for tag, apps in runs()[0].items():
            for _, _, lacks in apps.values():
                for sign, c, s in lacks: add((c, sign + s), "lacks", None, f"farm/results/{tag}")
        for r in rows("missing.tsv.xz"):
            if len(r) > 3 and r[3].startswith("_OBJC_CLASS_$_"): known.classes[r[3][14:]] = next((v for (c, _), v in done.items() if c == r[3][14:]), None) or (f"factory:{f}" if (f := next((v[2] for (c, _), v in wrote.items() if c == r[3][14:]), None)) else None)
        for r in rows("unasked.tsv.xz"):
            known.unasked[r[3]] = {"framework": r[1], "protocol": r[2], "repaired": None}
        named = mentions(text, known.unasked)
        for s in named: known.unasked[s]["repaired"] = "named in a later patch"
        # our own test programs wait for some of these calls: then the list is wrong or old about that protocol as a whole
        ours = {s[1:] for (c, s) in done if s[1:] in known.unasked and c not in known.public}
        for p in [*(DEV / "webtests").glob("*.m"), *(DEV / "mac-suite/suite/programs").glob("*.m")]: ours |= {s[1:] for _, s in methods(common.text(p)) if s[1:] in known.unasked}
        waited = {p for s in ours for p in known.unasked[s]["protocol"].split(",") if p.startswith("WK")}
        for u in known.unasked.values():
            if waited & set(u["protocol"].split(",")): u["repaired"] = "the project's own test programs wait for this protocol"
        return known

    def of(self, chain, sign, name):
        """(class, what is known) of the nearest class above the receiver that says anything about this method; None if it is known to be fine or nothing is known. A class in between that declares the method itself ends the search: Darling's has its own, about which nothing is known."""
        for c in chain:
            if (c, sign + name) in self.fine: return None
            if k := self.methods.get((c, sign + name)): return c, k
            if sign + name in self.public.get(c, ()): return None
        return None


# ---- one app ----

NUMBERS = re.compile(r"-?\d+(?:\.\d+)?(?:e[+-]?\d+)?")


def differs(gives, back):
    """Is macOS's answer another one than the fixed value that Darling gives? None: can't be said"""
    b = back[0] if back else None
    if b is None or b in ("void", "?", "ptr", "out") or gives in (None, "self", "nothing"): return None
    empty = re.fullmatch(r"(?:array|set|dictionary|data)0\(\)|\"\"|url \"\"", b) is not None
    if gives in ("nil", "NULL"): return None if empty else b not in ("nil", "0")
    if gives.startswith("[NS"): return not empty if b != "nil" else None
    if gives.startswith("@"): return b != gives[1:]
    value = {"NO": 0.0, "YES": 1.0}.get(gives)
    if value is None and re.fullmatch(r"-?[\d.]+f?", gives): value = float(gives.rstrip("f"))
    if b == "nil": return value != 0
    if re.fullmatch(NUMBERS, b): return abs(float(b) - (value or 0)) > 1e-6
    if b.startswith("{") and NUMBERS.findall(b) and not re.search(r"[A-Za-z\"<]", re.sub(r"e[+-]?\d+|inf|nan", "", b)): return any(float(n) for n in NUMBERS.findall(b))
    return None if empty else True  # 0 or nil where macOS gives an object, a text


def sort_of(kind, gives, call):
    d = differs(gives, call.back)
    if kind == "lacks": return "answer" if call.back and call.back[0] not in ("void", "nil", "0") else "effect"
    if d: return "answer"
    if d is False: return None
    if kind in ("silent", "constant", "empty"): return "doubt"
    if kind == "zero" or kind == "stub" and gives not in ("nothing", None, "self"): return None if call.back and call.back[0] != "?" else "doubt"
    return "effect"


def look(record, known):
    """The gates of one recording in the order in which the app meets them: [{key, sort, kind, from, repaired, launch, window, functions, at, times, example, n}] and the app's functions"""
    parts, found = record.parts, {}
    begins = next((c.at for c in record.calls if c.part), len(record.calls))
    window = next((c.at for c in record.calls if c.name in FIRST_WINDOW), None)
    own = {c.who.lstrip("+-") for c in record.calls if c.kind == "c"}
    for c in record.calls:
        if IDLE.match(c.name): continue
        if c.kind == "c":
            if not (u := known.unasked.get(c.name)): continue
            if c.name.count(":") == 1 and len(c.values) == 1 and re.search(r"(?:MenuItem|Button|Control|Item|nil)>?$", c.values[0]) and f"[{c.name}]" in c.part: continue  # an action of the app that happens to have the name
            key, sort, k = f"{u['protocol'].split(',')[0]} {c.name}", "callback", {"kind": "never called", "gives": None, "from": "unasked.tsv", "repaired": u["repaired"]}
        elif c.kind == "m":
            who = c.who.replace("super ", ""); sign, chain = "+" if who.startswith("+") else "-", record.chain(who.lstrip("+"))
            if who == "nil": continue
            if hit := known.of(chain, sign, c.name):
                cls, k = hit
                if not (sort := sort_of(k["kind"], k["gives"], c)): continue
                key = f"{sign}[{cls} {c.name}]"
                if sign == "-" and sort != "doubt" and "super " not in c.who and k["kind"] != "inert" and (cls in known.clusters or chain[0] not in known.public and chain[0] not in own and PRIVATE.match(chain[0])): sort = "cluster"
            elif (cls := record.public(who.lstrip("+"))) in known.classes: key, sort, k = f"class {cls}", "absent", {"kind": "class missing", "gives": None, "from": "missing.tsv", "repaired": known.classes[cls]}
            else: continue
        else: continue
        g = found.get(key)
        if not g: g = found[key] = {"key": key, "sort": sort, "kind": k["kind"], "gives": k["gives"], "from": k["from"], "repaired": k["repaired"], "launch": c.at < begins, "window": window is not None and c.at <= window, "functions": [], "at": c.at, "times": 0, "example": c}
        elif list(WEIGHT).index(sort) < list(WEIGHT).index(g["sort"]): g["sort"], g["example"] = sort, c
        g["times"] += 1
        if c.part and c.part not in g["functions"]: g["functions"].append(c.part)
    out = sorted(found.values(), key=lambda g: g["at"])
    for n, g in enumerate(out, 1): g["n"] = n; g["behind"] = len(parts) if g["launch"] else sum(any(p == f or p.startswith(f + " / ") for f in g["functions"]) for p in parts)
    return out, parts


def carry(known): global KNOWN; KNOWN = known


def one(job): return (*look(seam.Record(job[2]), KNOWN), job[0])


def everything(known=None, only=None):
    """{app: (gates, functions, list)}"""
    jobs = [s for s in common.seams() if not only or s[1] in only]
    return {app: got for (_, app, _), got in zip(jobs, common.spread(one, jobs, carry, (known or Known.load(),)))}


def lived():
    """{"-[Class selector]": [runs of an app that met it, those whose app worked]}"""
    out = collections.defaultdict(lambda: [0, 0])
    for apps in runs()[0].values():
        for state, had, _ in apps.values():
            for sign, c, s in had: out[f"{sign}[{c} {s}]"][0] += 1; out[f"{sign}[{c} {s}]"][1] += state in ("works", "proven", "bypassed", "draws")
    return out


def table(apps, lives=None):
    """One row for each gate over all apps, the heaviest first"""
    lives, out = lives if lives is not None else lived(), {}
    for app, (gates, parts, _) in apps.items():
        for g in gates:
            r = out.setdefault(g["key"], {"gate": g["key"], "sort": g["sort"], "kind": g["kind"], "gives": g["gives"], "from": g["from"], "state": "maybe repaired" if g["repaired"] else "open", "repaired": g["repaired"],
                                          "apps": [], "at_launch": 0, "before_window": 0, "functions_in": 0, "functions_behind": 0, "positions": [], "where": [], "example": None})
            if list(WEIGHT).index(g["sort"]) < list(WEIGHT).index(r["sort"]) or not r["example"]: r["sort"] = g["sort"]; r["example"] = {"app": app, "asked": seam.plain(str(g["example"]))[:160], "macos": seam.plain(seam.short(g["example"].back))[:100]}
            r["apps"].append(app); r["at_launch"] += g["launch"]; r["before_window"] += g["window"]; r["functions_in"] += len(g["functions"]); r["functions_behind"] += g["behind"]; r["positions"].append(g["n"])
            if g["functions"] and len(r["where"]) < 3: r["where"].append(f"{app}: {g['functions'][0][:90]}")
    for r in out.values():
        met, fine = lives.get(r["gate"], (0, 0)); r["met_in_runs"], r["met_and_worked"] = met, fine
        r["position"] = sorted(r.pop("positions"))[len(r["apps"]) // 2]
        r["score"] = round(WEIGHT[r["sort"]] * len(r["apps"]) * r["functions_behind"] * (1 + met - fine) / (1 + met), 1)
    return sorted(out.values(), key=lambda r: (-r["score"], r["gate"]))


# ---- was it right? ----

def verdicts():
    """({app: (same, all)}, [(cause, app, function)]) of farm/results/functions-un-1-arm.txt"""
    text = common.text(DEV / "farm/results/functions-un-1-arm.txt"); causes, _, tail = text.partition("\napps:\n")
    apps = {m[1]: (int(m[2]), int(m[3])) for m in re.finditer(r"^  (\S+)\s+(\d+) of\s+(\d+)", tail, re.M)}
    return apps, [(m[1], m[2], m[3]) for m in re.finditer(r"^ +\d+ apps +\d+ functions  (.*)\n {15,}[^;\n]*; ([\w.+-]+): (.*)$", causes, re.M)]


def spearman(xs, ys):
    def ranks(v):
        order, r = sorted(range(len(v)), key=v.__getitem__), [0] * len(v)
        for i in range(len(v)):
            tie = [j for j in range(len(v)) if v[order[j]] == v[order[i]]]; r[order[i]] = sum(tie) / len(tie)
        return r
    a, b = ranks(xs), ranks(ys); ma, mb = sum(a) / len(a), sum(b) / len(b)
    up, down = sum((p - ma) * (q - mb) for p, q in zip(a, b)), (sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b)) ** 0.5
    return round(up / down, 3) if down else 0.0


def validate():
    """{what: numbers}"""
    out, (met, watched) = {}, runs()
    records = {a: seam.Record(p) for f, a, p in common.seams() if f.startswith("seam-macos") or f == "seam-unseen-1"}
    # A WITNESS line also comes for calls that Darling's AppKit makes itself: those can't be in a record of the app's own calls, so recall is a lower bound. A run that ended early lowers precision.
    # 1. the recording says "the app calls this method, which does nothing here"; did the app really meet it in Darling (WITNESS)?
    for tag in ("arm-1", "c84a-4"):
        only = Known({(c, s + m): {"kind": "action", "gives": "nothing", "from": tag, "repaired": None} for s, c, m in watched[tag]}, public=declared(), clusters={c for c, some in stand_ins().items() if some and c != "NSObject"})
        cl_tp = cl_fp = tp = fp = fn = start_tp = start_fp = apps = none = alive_tp = alive_fp = alive_fn = 0
        for app, (state, had, _) in met[tag].items():
            if app not in records: continue
            if not had: none += 1; continue
            apps += 1; gates, _ = look(records[app], only); base = {g["key"] for g in gates if g["sort"] == "cluster"}
            say, seen = {g["key"]: g["launch"] for g in gates if g["sort"] != "cluster"}, {f"{s}[{c} {m}]" for s, c, m in had if not IDLE.match(m)}
            cl_tp += len(base & seen); cl_fp += len(base - seen); seen -= base
            tp += len(say.keys() & seen); fp += len(say.keys() - seen); fn += len(seen - say.keys())
            start_tp += sum(l and k in seen for k, l in say.items()); start_fp += sum(l and k not in seen for k, l in say.items())
            if state in ("works", "proven", "bypassed", "draws", "partly"): alive_tp += len(say.keys() & seen); alive_fp += len(say.keys() - seen); alive_fn += len(seen - say.keys())
        rate = lambda a, b: round(a / (a + b), 3) if a + b else None
        out[f"met {tag}"] = {"apps": apps, "apps_without_any_witness_line_left_out": none, "predicted_and_met": tp, "predicted_not_met": fp, "met_not_predicted": fn, "precision": rate(tp, fp), "recall": rate(tp, fn),
                             "precision_at_launch": rate(start_tp, start_fp), "sort_cluster_met": cl_tp, "sort_cluster_not_met": cl_fp, "precision_apps_with_a_window": rate(alive_tp, alive_fp), "recall_apps_with_a_window": rate(alive_tp, alive_fn)}
    # 2. unfamiliar apps on Apple Silicon, 25 December: do the apps with more gates do less?
    share, causes = verdicts(); every = everything(only=set(share) | {a for _, a, _ in causes})
    here = [a for a in share if a in every and every[a][1]]
    strong = lambda a, sorts=SURE: [g for g in every[a][0] if g["sort"] in sorts and not g["repaired"]]
    whole, broken = [a for a in here if share[a][0] == share[a][1]], [a for a in here if share[a][0] < share[a][1]]
    mean = lambda v: round(sum(v) / len(v), 2) if v else None
    out["apps un-1"] = {"apps_listed_there": len(share), "apps": len(here), "all_the_same": len(whole), "gates_per_app_all_the_same": mean([len(strong(a)) for a in whole]), "gates_per_app_others": mean([len(strong(a)) for a in broken]),
                        "apps_all_the_same_with_a_predicted_gate": sum(bool(strong(a)) for a in whole), "apps_others_with_a_predicted_gate": sum(bool(strong(a)) for a in broken),
                        "spearman_gates_and_share_the_same": spearman([len(strong(a)) for a in here], [share[a][0] / share[a][1] for a in here]),
                        "spearman_calls_and_share_the_same": spearman([len(records[a].calls) for a in here], [share[a][0] / share[a][1] for a in here])}
    # 3. functions named as failing: does a gate lie in them (in the function itself, not at the start), and how often does one lie in any function?
    neat = lambda s: re.sub(r"\s+", " ", re.sub(r" \[(?:_alertButton:|buttonPressed:)\]", "", s)).strip()
    named = hit = other = other_hit = same = same_hit = 0
    failing = {(a, neat(f)) for _, a, f in causes}
    for a in every:
        inside = {neat(f) for g in strong(a) for f in g["functions"]}
        for p in {neat(p) for p in every[a][1]}:
            if a in whole: same += 1; same_hit += p in inside
            elif (a, p) in failing: named += 1; hit += p in inside
            else: other += 1; other_hit += p in inside
    # what the run itself blames by name
    blamed = [(a, m) for c, a, _ in causes for m in METHOD.findall(c)]; expect = [(a, f"{s}[{c} {n}]") for a, (s, c, n) in blamed if a in every]
    out["functions un-1"] = {"named_failing_found_in_recordings": named, "of_them_with_a_gate_inside": hit, "unnamed_functions": other, "unnamed_with_a_gate_inside": other_hit, "functions_of_apps_all_the_same": same, "false_alarms_there": same_hit,
                             "methods_blamed_by_name": len(expect), "blamed_and_predicted": sum(any(g["key"] == m for g in every[a][0]) for a, m in expect), "blamed": [f"{a}: {m}" for a, m in expect]}
    return out


def trimmed(rows, most):
    """As it goes to a file: an app list says how many there are, and names some"""
    out = []
    for r in rows[:most]:
        r = {k: v for k, v in r.items() if v not in (None, [], 0) or k in ("score", "met_in_runs")}
        out.append(r | {"apps": r["apps"][:25], "app_count": len(r["apps"])})
    return out


def main(args):
    if "--doubles" in args:
        for c, m, theirs, ours in doubles(): print(f"{m[0]}[{c} {m[1:]}]  factory: {theirs}; merged source: {ours}")
        return
    if "--validate" in args:
        for name, numbers in validate().items(): print(name); [print(f"    {k:45} {v}") for k, v in numbers.items()]
        return
    if "--app" in args:
        app = args[args.index("--app") + 1]; every = everything(only={app})
        if app not in every: sys.exit(f"no recording of {app}")
        gates, parts, folder = every[app]; lives = lived()
        print(f"{app} ({folder}): {len(parts)} functions, {len(gates)} gates: " + ", ".join(f"{n} {k}" for k, n in collections.Counter(g["sort"] for g in gates).most_common()))
        for g in gates:
            if g["sort"] in ("cluster", "doubt") and "--all" not in args: continue
            met = lives.get(g["key"], (0, 0))
            print(f"{g['n']:4} {'start   ' if g['launch'] else '        '}{g['sort']:8} {g['key']}  ({g['kind']}{', maybe repaired: ' + g['repaired'] if g['repaired'] else ''}{f', met in {met[0]} runs, {met[1]} of them worked' if met[0] else ''}); {g['behind']} functions behind")
            print(f"{'':22}{seam.plain(str(g['example']))[:170]} -> macOS {seam.short(g['example'].back)[:90]}" + (f", Darling {g['gives']}" if g["gives"] not in (None, "nothing") else "") + (f"\n{'':22}in: {g['functions'][0][:140]}" if g["functions"] else ""))
        return
    every = everything(); rows = table(every)
    if "--json" in args:
        to = Path(args[args.index("--json") + 1]); most = int(os.environ.get("TRIM", "700"))
        body = {"about": "gates.py: places where an app gets something else from Darling than from macOS, predicted from recordings and static lists; see its head for the words", "apps": len(every), "functions": sum(len(p) for _, p, _ in every.values()), "all_gates": len(rows), "weights": WEIGHT,
                "gates": trimmed([r for r in rows if r["sort"] != "doubt"], most), "first_gates": {a: [g["key"] for g in gates if g["sort"] in SURE and not g["repaired"]][:8] for a, (gates, _, _) in sorted(every.items())}}
        to.write_text(json.dumps(body, ensure_ascii=False, separators=(",", ":")).replace('},{"gate"', '},\n{"gate"') + "\n"); print(to, to.stat().st_size, "bytes"); return
    numbers = [a for a in args if a.isdigit()]
    count = collections.Counter((r["sort"], r["state"]) for r in rows)
    print(f"{len(every)} apps, {sum(len(p) for _, p, _ in every.values())} functions; {len(rows)} gates: " + ", ".join(f"{n} {s} {st}" for (s, st), n in count.most_common()))
    print(f"{'score':>8} {'apps':>4} {'start':>5} {'behind':>6} {'gate no.':>8}  sort      gate")
    for r in rows[:int(numbers[0]) if numbers else 40]:
        print(f"{r['score']:8.0f} {len(r['apps']):4} {r['at_launch']:5} {r['functions_behind']:6} {r['position']:8}  {r['sort']:8}  {r['gate']}  ({r['kind']}{'; maybe repaired: ' + r['repaired'] if r['repaired'] else ''}{'; met in %d runs, %d worked' % (r['met_in_runs'], r['met_and_worked']) if r['met_in_runs'] else ''})")
        print(f"{'':37}{r['example']['asked'][:130]} -> macOS {r['example']['macos'][:70]}" + (f"; Darling {r['gives']}" if r["gives"] not in (None, "nothing") else ""))


if __name__ == "__main__": main(sys.argv[1:])
