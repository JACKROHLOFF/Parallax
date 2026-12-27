#!/usr/bin/env python3
"""pairs.py FOLDER [CLASS,...]: properties that macOS's headers name and Darling lacks altogether, getter and setter: a program that sets one ends with "unrecognized selector". Writes them: the value is kept with the object and given back, as it is on macOS;
what macOS does with it beyond that isn't there yet, and the source says so. One patch for each class, and NSKeptValues.h, which holds the two macros.
The start value is the one that macOS was recorded with, where the part released for work shows it (../lab.py); otherwise zero or nil, and the patch says that this is assumed. FOLDER/pairs.tsv lists all of them with how many surveyed apps send each.
In env.sh's setting. Not written: what only one half of exists (the half that is there may keep the value elsewhere), blocks, and structures that Darling has no name for."""
import collections, os, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); OUT = Path(sys.argv[1]); ONLY = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else None
from lab import *; from search import survey, value, parts

FRAMEWORKS = {"AppKit", "QuartzCore", "Foundation"}; NUMBERS = {"_Bool": "BOOL", "char": "char", "signed char": "char", "unsigned char": "unsigned char", "short": "short", "unsigned short": "unsigned short", "int": "int", "unsigned int": "unsigned int", "long": "NSInteger", "unsigned long": "NSUInteger", "long long": "long long", "unsigned long long": "unsigned long long", "float": "float", "double": "CGFloat",
    "struct CGRect": "NSRect", "struct CGSize": "NSSize", "struct CGPoint": "NSPoint", "struct _NSRange": "NSRange", "SEL": "SEL", "struct NSEdgeInsets": "NSEdgeInsets", "Class": "Class"}
COPIED = re.compile(r"NS(String|AttributedString|Array|Dictionary|Set|IndexSet|URL|Data|Number|IndexPath)$"); WEAK = re.compile(r"(delegate|dataSource|target)$", re.I)
types, parent = survey(); methods = []
for l in open(f"{WORK}/calls/survey.tsv", encoding="utf-8"):
    f = l.rstrip("\n").split("\t")
    if f[0] == "M" and f[1] in FRAMEWORKS: methods.append((f[2], f[3], f[4]))
OUT.mkdir(parents=True, exist_ok=True); asked = Path(WORK, "root/Users/bare/have.txt"); asked.parent.mkdir(parents=True, exist_ok=True); asked.write_text("".join("\t".join(m) + "\n" for m in methods))
r = subprocess.run([str(BARE / "run.sh"), str(Path(__file__).parent / "have.m"), "/Users/bare/have.txt"], capture_output=True, text=True, env={**os.environ, "LIMIT": "60"}); lacks, gone = set(), set()
for l in r.stdout.splitlines():
    f = l.split("\t")
    if f[0] == "-" and len(f) == 2: gone.add(f[1])
    elif len(f) == 3: lacks.add((f[0], f[1] + f[2]))
assert lacks, r.stderr[-500:]

# where macOS was seen to start; only the released part
start, seen = {}, collections.defaultdict(set)
for g in ("appkit", "foundation"):
    lab = Lab(g, build=False)
    for c in lab.cases.values():
        if c.mac is not None and c.sign == "-" and ":" not in c.sel: seen[c.cls, c.sel].add(c.mac)
kin = collections.defaultdict(collections.Counter)  # the same property in macOS's other classes
for (cls, sel), said in seen.items():
    if len(said) == 1 and not next(iter(said)).startswith(("raises", "ends", "no ")): kin[sel][next(iter(said))] += 1
sent = demand()


def source(cls):
    """The file with the class's own implementation."""
    if not hasattr(source, "all"):
        source.all = {}
        for l in subprocess.run(["grep", "-rnE", r"^@implementation +\w+ *(\{|$|//|/\*)", "--include=*.m", "--include=*.mm", f"{TREE}/src/external/cocotron/AppKit", f"{TREE}/src/external/cocotron/QuartzCore", f"{TREE}/src/external/foundation/src", f"{TREE}/src/external/corefoundation", f"{TREE}/src/private-frameworks/UIFoundation"], capture_output=True, text=True, errors="replace").stdout.splitlines():
            m = re.match(r"([^:]+):\d+:@implementation +(\w+)", l); source.all.setdefault(m[2], m[1])
    return source.all.get(cls)


pairs = collections.defaultdict(list); left = collections.Counter()
for cls, name in sorted(lacks):
    if name[0] != "-" or not name.endswith(":") or not re.match(r"-set[A-Z]\w*:$", name) or cls in gone or ONLY and cls not in ONLY: continue
    P = name[4:-1]; getter = next((x for x in (P[0].lower() + P[1:], P, "is" + P) if (cls, "-" + x) in types), None)
    if not getter: left["no getter in the headers"] += 1; continue
    if (cls, "-" + getter) not in lacks: left["the getter is there"] += 1; continue
    t = types[cls, name].split(",", 1)[1]; back = types[cls, "-" + getter]
    if "(^" in t: left["a block"] += 1; continue
    said = seen.get((cls, getter), set()); said = {x for x in said if not x.startswith(("raises", "ends", "no "))}
    if len(said) > 1: left["starts differently"] += 1; continue
    known = bool(said); like = kin[getter].most_common(2) if not known else []
    if like and like[0][1] >= 2 and (len(like) == 1 or like[0][1] > 3 * like[1][1]): said = {like[0][0]}
    v, kinds = value(next(iter(said))) if said else (None, ""); told = "recorded" if known else "as in macOS's other classes" if said else "assumed"; known = bool(said)
    if t in NUMBERS or t.startswith("enum "):
        c = NUMBERS.get(t) or ("NSUInteger" if re.search(r"(Mask|Options|Flags)$", t) else "NSInteger"); zero = {"SEL": "NULL", "Class": "Nil", "NSRect": "NSZeroRect", "NSSize": "NSZeroSize", "NSPoint": "NSZeroPoint", "NSRange": "NSMakeRange(0, 0)", "NSEdgeInsets": "NSEdgeInsetsZero", "BOOL": "NO"}.get(c, "0")
        if known:
            p = (v or "").split()
            if v == "nil" or c in ("SEL", "Class"): v = zero if v == "nil" else None
            elif c == "BOOL": v = {"0": "NO", "1": "YES"}.get(v)
            elif c in ("NSRect", "NSSize", "NSPoint", "NSRange"): v = zero if all(float(x) == 0 for x in p) and c != "NSRange" else f"NSMake{c[2:]}({', '.join(p)})" if len(p) == {"NSRect": 4}.get(c, 2) else None
            elif not v or not re.fullmatch(r"-?[\d.]+(e[-+]?\d+)?", v): v = None
            if v is None: left["a start value that can't be written"] += 1; continue
        pairs[cls].append(("VALUE", c, getter, P, None, v if known else zero, told))
    elif t == "id" or re.fullmatch(r"\w+ \*", t) and not re.match(r"(void|char|int|long|double|float|struct|const|unsigned)\b", t):
        if known:
            v = {"nil": "nil", "array": "[NSArray array]", "dictionary": "[NSDictionary dictionary]", "set": "[NSSet set]"}.get(v) or ('@"' + v[2:].replace('"', '\\"') + '"' if v and v.startswith("s:") else None)
            if v is None: left["a start value that can't be written"] += 1; continue
        pairs[cls].append(("OBJECT", t, getter, P, "ASSIGN" if WEAK.search(getter) else "COPY_NONATOMIC" if COPIED.match(t.removesuffix(" *")) else "RETAIN_NONATOMIC", v if known else "nil", told))
    else: left[f"type {t}"] += 1

# each framework finds the two macros beside its own files: there is no private header that all of them see
COCOTRON = "src/external/cocotron/"; HEADER = {COCOTRON + "AppKit/": COCOTRON + "AppKit/private-include/AppKit/NSKeptValues.h", COCOTRON + "QuartzCore/": COCOTRON + "QuartzCore/NSKeptValues.h", "src/external/foundation/": "src/external/foundation/src/NSKeptValues.h", "src/private-frameworks/UIFoundation/": "src/private-frameworks/UIFoundation/src/NSKeptValues.h"}
(OUT / "00-kept-values.patch").write_text("Two macros for properties whose value is only kept\n\n" + "".join("--- /dev/null\n+++ b/" + h + "\n" + (lambda t: f"@@ -0,0 +1,{t.count(chr(10))} @@\n" + "".join("+" + l + "\n" for l in t.splitlines()))((Path(__file__).parent / "NSKeptValues.h").read_text()) for h in HEADER.values()))
rows, n = [], 0
for cls, ps in sorted(pairs.items(), key=lambda x: -sum(sent["set" + p[3] + ":"] + sent[p[2]] for p in x[1])):
    path = source(cls)
    if not path: left["no source of the class"] += len(ps); continue
    rel = os.path.relpath(path, TREE); raw = open(path, errors="surrogateescape").read(); used = {re.match(r"\w+", p[1])[0] for p in ps if p[0] == "OBJECT" and p[1] != "id"} - {cls}
    text = ("" if raw.endswith("\n") else "\n") + f"\n// Properties of macOS 27 whose value is kept for the program and given back. Nothing here acts on them yet.\n#import {'<AppKit/NSKeptValues.h>' if "/AppKit/" in rel else '"NSKeptValues.h"'}\n" + "".join(f"@class {u};\n" for u in sorted(used)) + f"\n@implementation {cls} (NSKeptValues)\n\n"
    for kind, t, getter, P, how, v, told in ps:
        text += f"NS_KEPT_{kind}({t}, {getter}, set{P}, " + (f"OBJC_ASSOCIATION_{how}, " if how else "") + f"{v})\n"; rows.append((max(sent["set" + P + ":"], sent[getter]), cls, getter, t, v, told))
    text += "\n@end\n"; n += 1; old = raw.splitlines(); context = old[-3:]; add = text.rstrip("\n").split("\n"); start_ = len(old) - len(context) + 1
    if not raw.endswith("\n"): add = add[1:]
    body = "".join(" " + l + "\n" for l in context) + "".join("+" + l + "\n" for l in add); assumed = [p[2] for p in ps if p[6] == "assumed"]; kin_ = [p[2] for p in ps if p[6].startswith("as ")]
    (OUT / f"{cls}.patch").write_text(f"{cls}: {len(ps)} properties that were missing altogether are kept\n\nA program that sets one ended with an unrecognized selector. The value is kept and given back; nothing acts on it yet.\nProperties: {', '.join(p[2] for p in ps)}\n" + (f"Start value assumed to be zero or nil, not recorded in the part released for work: {', '.join(assumed)}\n" if assumed else "") + (f"Start value taken from the same property of macOS's other classes: {', '.join(kin_)}\n" if kin_ else "") + f"Evidence: macOS's headers, start values from compat/calls. Written by causes/pairs/pairs.py.\n\n--- a/{rel}\n+++ b/{rel}\n@@ -{start_},{len(context)} +{start_},{len(context) + len(add)} @@\n" + body, errors="surrogateescape")
rows.sort(key=lambda r: -r[0]); (OUT / "pairs.tsv").write_text("apps\tclass\tproperty\ttype\tstart\tknown\n" + "".join("\t".join(map(str, r)) + "\n" for r in rows))
print(f"{len(lacks)} methods of macOS's headers missing in {len({c for c, _ in lacks})} classes, {len(gone)} classes missing; {len(rows)} properties written for {n} classes, {sum(r[5] == 'recorded' for r in rows)} with a recorded start; not written: {dict(left)}")
