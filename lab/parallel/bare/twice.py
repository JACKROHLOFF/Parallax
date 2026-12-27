#!/usr/bin/env python3
"""Methods that are written twice. A category's method silently replaces the class's own, and of two categories the one
that is loaded last wins, so one of the two is dead code: often the better one, after patches from several places have
been put together. Reads the names in the compiled objects; nothing has to run.

    twice.py [WORD]        all, or those whose line holds WORD
"""
import collections, os, re, subprocess, sys
W = os.environ["WORK"]; objects = []
for d, _, fs in os.walk(W + "/obj"): objects += [os.path.join(d, f) for f in fs if f.endswith(".o")]
found = collections.defaultdict(set)
for i in range(0, len(objects), 400):
    out = subprocess.run(["llvm-nm" if not os.environ.get("NM") else os.environ["NM"], "-A", "--defined-only", "--no-sort", *objects[i:i + 400]], capture_output=True, text=True, errors="replace").stdout
    for m in re.finditer(r"^(\S+\.o): *\S+ [tT] ([-+])\[(\w+)(?:\((\w*)\))? (\S+)\]$", out, re.M):
        path, sign, cls, cat, sel = m.groups(); lib, f = os.path.relpath(path, W + "/obj").split("/", 1)
        found[(cls, sign + sel)].add((cat or "", lib, f[:-2]))
rows = []
for (cls, sel), at in found.items():
    if len(at) < 2 or sel in ("+load", "+initialize"): continue
    libs = {}
    for cat, lib, f in at: libs.setdefault((cat, f), lib)       # one source in two libraries is one
    if len(libs) < 2 or len({c for c, _ in libs}) < 2 and "" in {c for c, _ in libs}: continue  # two classes of one name are another matter
    rows.append((cls, sel, sorted((c or "class", l, f) for (c, f), l in libs.items())))
word = sys.argv[1] if len(sys.argv) > 1 else ""
rows = [r for r in sorted(rows) if word in repr(r)]
for cls, sel, at in rows: print(f"{cls} {sel}\t" + "\t".join(f"{c}:{l}/{f}" for c, l, f in at))
print(len(rows), "methods are written twice, in", len({r[0] for r in rows}), "classes", file=sys.stderr)
