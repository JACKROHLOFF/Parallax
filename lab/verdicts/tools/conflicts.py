#!/usr/bin/env python3
"""conflicts.py BASE OURS THEIRS [OUT.tsv]: three source trees without a history (BASE: the upstream that OURS stands on). Which files upstream changed, which of them we changed too, and in which both changed the same lines
(git merge-file). OURS is only read. A clash whose two sides say the same but for blanks counts apart."""
import os, re, subprocess, sys, collections
from pathlib import Path
base, ours, theirs = map(Path, sys.argv[1:4]); skip = {".git"}
def tree(t):
    r = {}
    for d, ds, fs in os.walk(t):
        ds[:] = [x for x in ds if x not in skip]
        for f in fs:
            p = Path(d) / f; r[str(p.relative_to(t))] = ("l", os.readlink(p)) if p.is_symlink() else ("f", p)
    return r
A, B, C = map(tree, (base, ours, theirs)); same = lambda x, y: x is not None and y is not None and x[0] == y[0] and (x[1] == y[1] if x[0] == "l" else os.path.getsize(x[1]) == os.path.getsize(y[1]) and x[1].read_bytes() == y[1].read_bytes())
rows = []; n = collections.Counter()
for f in sorted(A.keys() | C.keys()):
    a, b, c = A.get(f), B.get(f), C.get(f)
    if same(a, c): continue
    n["changed upstream"] += 1
    if same(a, b) or (a is None and b is None): n["only upstream"] += 1; continue
    if same(b, c): n["the same change here"] += 1; continue
    if b is None or c is None: n["gone on one side"] += 1; rows.append((f, "gone " + ("here" if b is None else "there"), 0)); continue
    if "l" in (b[0], c[0]): rows.append((f, "link", 0)); n["clash"] += 1; continue
    first = str(a[1]) if a and a[0] == "f" else "/dev/null"
    r = subprocess.run(["git", "merge-file", "-p", str(b[1]), first, str(c[1])], capture_output=True)
    if r.returncode == 0: n["both, merges"] += 1; continue
    k = "clash" if a else "clash, new on both sides"; n[k] += 1; rows.append((f, k, r.returncode if r.returncode < 128 else r.stdout.count(b"\n=======\n")))
for k, v in n.most_common(): print(f"{v:5} {k}")
where = collections.Counter("/".join(f.split("/")[:3]) for f, k, _ in rows if k.startswith("clash"))
print("clashes by part:", ", ".join(f"{k} {v}" for k, v in where.most_common(25)))
if len(sys.argv) > 4: open(sys.argv[4], "w").writelines(f"{f}\t{k}\t{x}\n" for f, k, x in rows)
