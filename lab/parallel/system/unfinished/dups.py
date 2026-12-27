"""Objective-C classes that more than one library of the image defines: classes and libraries, by pair."""
import collections, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
roots = [Path(p) for p in sys.argv[1:]]
files = {}
for r in roots:
    for d in ("System/Library/Frameworks", "System/Library/PrivateFrameworks", "usr/lib"):
        for at, _, names in os.walk(r / d):
            for n in names:
                p = Path(at, n)
                if p.is_symlink() or p.suffix in (".plist", ".h", ".nib", ".png", ".strings"): continue
                k = str(p.relative_to(r))
                if k in files: continue
                with p.open("rb") as f:
                    if f.read(4) in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"): files[k] = p
def classes(item):
    k, p = item
    o = subprocess.run(["llvm-nm", "--arch=x86_64", "-gU", "--defined-only", str(p)], capture_output=True, text=True).stdout
    return k, {l.split(" ")[-1] for l in o.splitlines() if "_OBJC_CLASS_$_" in l and " S " in l}
owners = collections.defaultdict(list)
with ThreadPoolExecutor(3) as pool:
    for k, cs in pool.map(classes, files.items()):
        for c in cs: owners[c[14:]].append(k)
pairs = collections.defaultdict(list)
for c, o in owners.items():
    if len(o) > 1: pairs[tuple(sorted(x.split("/")[-1] for x in o))].append(c)
print(len(files), "libraries,", len(owners), "classes,", sum(map(len, pairs.values())), "in more than one")
for p, c in sorted(pairs.items(), key=lambda x: -len(x[1])): print(len(c), " + ".join(p), ":", ", ".join(sorted(c)[:6]))
