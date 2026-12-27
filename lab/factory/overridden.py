#!/usr/bin/env python3
"""overridden.py PARTS: methods that one library adds to another library's class although the class has them already. The one that is loaded later wins without a word: libswiftCoreData.dylib had an empty +[NSManagedObject fetchRequest] that replaced the real one. In the lab, some seconds.

Prints: library that adds it, method, library whose own it replaces. PARTS is laid over the nightly, so both are read."""
import os, re, subprocess, sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab"))
roots = [Path(sys.argv[1]) / "libexec/darling", LAB / "builds/official-darling/opt/libexec/darling"]
files = {}
for root in roots:
    for d in ("System/Library/Frameworks", "System/Library/PrivateFrameworks", "usr/lib"):
        for at, _, names in os.walk(root / d):
            for n in names:
                f = Path(at, n)
                if not f.is_symlink() and (n.endswith(".dylib") or ".framework/Versions/" in at and at.endswith(("/A", "/B", "/C", "/D")) and "." not in n):
                    files.setdefault(str(f.relative_to(root)), f)


def read(item):
    """(classes: name -> methods, categories: name -> methods), from the names of the methods' code and the class list"""
    name, f = item
    try:
        said = subprocess.run([LAB / "swift-compiler/usr/bin/llvm-objdump", "--macho", "--arch=arm64", "--objc-meta-data", f], capture_output=True, text=True, errors="replace", timeout=100).stdout
    except subprocess.TimeoutExpired:
        return name, None, None
    classes, added, where, cls, meta, method = defaultdict(set), defaultdict(set), None, None, False, None
    for l in said.splitlines():
        if l.startswith("Contents of"):
            where = classes if "__objc_classlist" in l else added if "__objc_catlist" in l else None
        elif where is None:
            continue
        elif re.match(r"[0-9a-f]{16} ", l):
            m = re.search(r"_OBJC_CLASS_\$_(\w+)", l) if where is classes else re.search(r"_?CATEGORY_(\w+?)_\$_", l)
            cls, meta, method = m and m[1], False, None
        elif l.startswith("Meta Class") or re.match(r"\s+classMethods 0x[1-9a-f]", l):
            meta = True
        elif re.match(r"\s+instanceMethods 0x[1-9a-f]", l):
            meta = False
        elif m := re.match(r"\t\t      name 0x[0-9a-f]+ (\S+)", l):
            method = m[1]
        elif re.match(r"\t\t       imp ", l) and cls and method:
            where[cls].add(("+" if meta else "-") + method)
            method = None
    return name, classes, added


with ThreadPoolExecutor(8) as pool:
    read_ = list(pool.map(read, files.items()))
own, adds = defaultdict(list), []
for name, classes, added in read_:
    if classes is None: print("not read:", name); continue
    for c, ms in classes.items():
        for m in ms: own[c, m].append(name)
    adds += [(name, c, m) for c, ms in added.items() for m in ms]
seen = defaultdict(list)
for name, c, m in adds: seen[c, m].append(name)
short = lambda n: Path(n).name
rows = sorted({(short(n), f"{m[0]}[{c} {m[1:]}]", short(o)) for n, c, m in adds for o in own.get((c, m), []) if o != n} | {(short(a), f"{m[0]}[{c} {m[1:]}]", short(b)) for (c, m), l in seen.items() for a in l for b in l if a > b})
print(len(files), "libraries,", len(adds), "added methods,", len(rows), "replace another library's")
for r in rows: print(*r, sep="\t")
