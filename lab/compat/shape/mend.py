#!/usr/bin/env python3
"""mend.py FACTS FINDINGS TREE [--write]: corrects in Darling's source what shape.py found and what can be corrected by rule, whole groups at a time.
  constant  the enumeration that has a wrong number gets the numbers of macOS, written out
  parent    a placeholder class that inherits from NSObject inherits from what it does on a Mac (Apple's documentation, "Inherits From"), if its parent lives in the same framework
What it can't do is listed. FINDINGS: the TSV of shape.py. Look at the difference before you keep it."""
import collections, json, re, sys
from pathlib import Path

facts, findings, tree, write = json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2]), Path(sys.argv[3]).resolve(), "--write" in sys.argv
rows = [l.split("\t") for l in findings.read_text().splitlines()]
places = [tree / "src/frameworks", tree / "src/private-frameworks", tree / "src/external/cocotron", tree / "src/external/foundation", tree / "src/external/metal", tree / "src/CoreAudio", tree / "src"]
files = {}
for place in places:
    for p in place.rglob("*.[hm]"):
        s = str(p.relative_to(tree))
        if p in files or "/tests/" in s or p.is_symlink() or s.startswith("src/external") and not s.startswith(("src/external/cocotron", "src/external/foundation", "src/external/metal")):
            continue
        files[p] = p.read_text(errors="surrogateescape")
changed, left = collections.Counter(), []


def put(p, text):
    if text != files[p]:
        files[p] = text
        changed[p] += 1


def framework(p):
    m = re.match(r"src/(?:frameworks|private-frameworks)/(?:dev-stubs/)?([^/]+)|src/external/[^/]+/([^/]+)|src/CoreAudio/([^/]+)", str(p.relative_to(tree)))
    return next((g for g in m.groups() if g), "") if m else ""


comments = re.compile(r"//[^\n]*|/\*.*?\*/", re.S)
wrong = {r[3] for r in rows if r[0] == "constant"}
for p in [p for p in files if p.suffix == ".h"]:
    text = files[p]
    if not any(re.search(rf"\b{w}\b", text) for w in wrong if w in text):
        continue
    for m in reversed(list(re.finditer(r"\{([^{}]*)\}", text))):
        body = comments.sub(lambda c: " " * len(c[0]), m[1])
        if not any(re.search(rf"\b{w}\b", body) for w in wrong):
            continue
        out = m[1]
        for e in reversed(list(re.finditer(r"(?:^|,)\s*(?:#[^\n]*\n\s*)*(\w+)\b([^,=]*)(=[^,]*?)?(?=\s*(?:,|$))", body, re.S))):
            known = facts["constants"].get(e[1])
            if not known:
                continue
            value = known[0]
            number = f"= {value}" if -2**31 <= value < 2**31 else f"= {value:#x}" if value < 2**32 else f"= {value:#x}ULL"
            if e[3]:
                out = out[:e.start(3)] + number + out[e.end(3):]
            else:
                out = out[:e.end(1)] + " " + number + out[e.end(1):]
            wrong_here = e[1] in wrong
            if wrong_here:
                changed["constants"] += 1
        text = text[:m.start(1)] + out + text[m.end(1):]
    put(p, text)

HOME = {"src/external/foundation": "Foundation", "src/external/corefoundation": "Foundation", "src/external/cocotron/AppKit": "AppKit", "src/external/cocotron/QuartzCore": "QuartzCore",
        "src/frameworks/CoreLocation": "CoreLocation"}
links = collections.defaultdict(set)
declared = collections.defaultdict(list)
for p, text in files.items():
    for m in re.finditer(r"^@interface (\w+)\s*:\s*(\w+)", text, re.M):
        declared[m[1]].append(p)
for r in rows:
    if r[0] != "parent":
        continue
    child, parent = r[3], re.search(r"from (\w+),", r[4])[1]
    mine, above = declared.get(child, []), declared.get(parent, [])
    done = False
    for p in mine:
        near = [a for a in above if framework(a) == framework(p) and (a.suffix == ".h" or a == p)]
        if not near:
            continue
        a, text = sorted(near, key=lambda a: a.stem != parent)[0], files[p]
        new = re.sub(rf"^(@interface {child}\s*:\s*)NSObject\b", rf"\g<1>{parent}", text, count=1, flags=re.M)
        if new == text:
            continue
        if a != p:
            include = str(a).split("/include/", 1)[1] if "/include/" in str(a) else a.name
            line = f"#import <{include}>\n" if "/include/" in str(a) else f'#import "{include}"\n'
            if line not in new and include not in new:
                at = [m.end() for m in re.finditer(r"^#\s*(?:import|include)[^\n]*\n", new[:new.index(f"@interface {child}")], re.M)]
                at = at[0] if at else new.index(f"@interface {child}")
                new = new[:at] + line + new[at:]
        elif new.index(f"@interface {parent}") > new.index(f"@interface {child}"):
            continue  # the parent is declared further down in the same file
        put(p, new)
        changed["parents"] += 1
        done = True
        break
    home = next((HOME[k] for k in HOME if any(str(a.relative_to(tree)).startswith(k) for a in above)), None)
    if not done and home and mine:
        p = sorted(mine, key=lambda p: p.suffix != ".h")[0]
        new = re.sub(rf"^(@interface {child}\s*:\s*)NSObject\b", rf"\g<1>{parent}", files[p], count=1, flags=re.M)
        if new != files[p]:
            header = next((a.stem for a in above if a.stem == parent and a.suffix == ".h"), home)
            if f"<{home}/{home}.h>" not in new:
                at = [m.end() for m in re.finditer(r"^#\s*(?:import|include)[^\n]*\n", new[:new.index(f"@interface {child}")], re.M)]
                at = at[0] if at else new.index(f"@interface {child}")
                new = new[:at] + f"#import <{home}/{header}.h>\n" + new[at:]
            put(p, new)
            changed["parents"] += 1
            done = True
            links[framework(p)].add(home)
    if not done:
        left.append((r[1], child, parent, framework(mine[0]) if mine else "not declared", framework(above[0]) if above else "not declared"))
WIDE = {"int": "NSInteger", "signed": "NSInteger", "signed int": "NSInteger", "unsigned": "NSUInteger", "unsigned int": "NSUInteger", "uint32_t": "NSUInteger", "int32_t": "NSInteger", "UInt32": "NSUInteger",
        "SInt32": "NSInteger", "BOOL": None, "float": None}
types = collections.defaultdict(set)
for r in rows:
    m = re.match(r"([-+])\[(\w+) ([^\]]+)\]", r[3])
    fit = re.match(r"(answer|argument (\d+)): (\S+), not (\S+)", r[4]) if m else None
    if not fit or (fit[3], fit[4]) not in (("i8", "i4"), ("f8", "f4"), ("f4", "f8")):
        continue
    sign, cls, selector, n = m[1], m[2], m[3], int(fit[2] or 0)
    words = selector.split(":")
    find = rf"^([ \t]*\{sign}\s*)\(([^()]*)\)(\s*)" + (re.escape(words[0]) + r"(?=\s*[;{\n])" if ":" not in selector else r"\s+".join(rf"{re.escape(w)}\s*:\s*(?:\(([^()]*(?:\([^()]*\)[^()]*)*)\))?\s*\w+" for w in words[:-1]) + r"(?=\s*(?:[;{\n]|//))")
    hit = False
    for p in [p for p, t in files.items() if cls in t]:
        text = files[p]
        inside = [(a.start(), text.find("@end", a.start())) for a in re.finditer(rf"^@(?:interface|implementation)\s+{cls}\b", text, re.M)]
        for f in reversed(list(re.finditer(find, text, re.M))):
            if not any(a <= f.start() < b for a, b in inside):
                continue
            group = 2 if n == 0 else 3 + n
            have = (f[group] or "").strip() if f[group] is not None else None
            if have is None:
                continue
            plain = re.sub(r"\b(?:null\w+|const|oneway|in|bycopy)\b", "", have).strip()
            new = {"f4": "float", "f8": "CGFloat"}[fit[3]] if fit[3] in ("f4", "f8") else WIDE.get(plain)
            if new:
                text = text[:f.start(group)] + new + text[f.end(group):]
                changed["values"] += 1
                hit = True
            elif plain in ("NSInteger", "NSUInteger", "CGFloat", "long", "unsigned long"):
                hit = True
            else:
                types[plain].add(f"{sign}[{cls} {selector}]")
                hit = True
        put(p, text)
    if not hit:
        left.append((r[1], f"{sign}[{cls} {selector}] {r[4]}", "?", r[2], "not found"))
print(changed.pop("values", 0), "kinds of values corrected;", "types that are too short themselves:", {k: sorted(v)[:3] + [len(v)] for k, v in types.items()})
print(changed.pop("constants", 0), "constants and", changed.pop("parents", 0), "parents corrected in", len(changed), "files")
for name, wanted in sorted(links.items()):
    for home in sorted(wanted):
        lists = [f for f in (tree / "src/frameworks" / name / "CMakeLists.txt", tree / "src/private-frameworks" / name / "CMakeLists.txt") if f.exists()]
        text = lists[0].read_text() if lists else ""
        if re.search(rf"^\s*{home}\s*$", text, re.M) or re.search(rf"(?:DYLIBS|DEPENDENCIES)[^)]*\b{home}\b", text):
            continue
        new = re.sub(r"(\b(?:DYLIBS|DEPENDENCIES)\s*\n)(\s*)", rf"\g<1>\g<2>{home}\n\g<2>", text, count=1)
        if new == text:
            print(f"  {name} must be linked to {home} by hand")
        elif write:
            lists[0].write_text(new)
        print(f"  {name} is linked to {home}" if new != text else "", end="\n" if new != text else "")
for l in sorted(left, key=lambda l: -int(l[0])):
    print("  by hand:", l[1], "from", l[2], f"({l[3]} <- {l[4]}), {l[0]} apps")
if write:
    for p in changed:
        p.write_text(files[p], errors="surrogateescape")
