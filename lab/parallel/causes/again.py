#!/usr/bin/env python3
"""again.py foundation|appkit PATCH...: does the machine find again what people found? For each patch made by hand: the functions of the old source that it changes, and the best switch of causes.py inside them:
"rule": a change that a program could write heals recorded answers there and loses none; "place": only macOS's own value put in heals, so the place is found and the repair isn't; "no": nothing in these functions helped by itself."""
import re, sys
from lab import *

g = sys.argv[1]; table = sites(); bodies = collections.defaultdict(list); lines = {}
for s, (kind, file, cls, method, a, b, *_rest) in table.items():
    if kind == "body": bodies[file].append((a, b, cls, method))
rows = [l.rstrip("\n").split("\t") for l in open(CZ / f"{g}.switches.tsv", encoding="utf-8", errors="replace")]; best = collections.defaultdict(list)
for r in rows: best[r[8], r[9], r[10]].append(r)
total = collections.Counter()
for p in sys.argv[2:]:
    text = open(p, errors="replace").read(); touched = set(); new = 0
    for part in re.split(r"^diff --git ", text, flags=re.M)[1:]:
        m = re.search(r"^--- a/src/(\S+)", part, re.M)
        if not m or not re.search(r"\.(m|mm|c)$", m[1]) or "/tests/" in m[1]: continue
        f = m[1]; path = Path(TREE, "src", f)
        if not path.exists(): new += 1; continue
        starts = [0]
        for l in path.read_bytes().split(b"\n"): starts.append(starts[-1] + len(l) + 1)
        at = 0
        for l in part.split("\n"):
            if h := re.match(r"@@ -(\d+)", l): at = int(h[1]); continue
            if not at: continue
            if l[:1] in ("-", "+") and at - 1 < len(starts):
                o = starts[at - 1]
                for a, b, cls, method in bodies[f]:
                    if a <= o <= b: touched.add((f, cls, method))
            if l[:1] in ("-", " "): at += 1
    rules, places = [], []
    for k in touched:
        for r in best.get(k, ()): (places if r[6] == "*" else rules).append(r) if r[6] == "*" or not int(r[1]) else None
    verdict = "rule" if rules else "place" if places else "no"; total[verdict] += 1; r = max(rules or places, key=lambda r: int(r[0]), default=None)
    print(f"{verdict:6} {Path(p).name[:70]:70} {len(touched):3} functions, {len({(x[8], x[9], x[10]) for x in rules})} with a rule, {len({(x[8], x[9], x[10]) for x in places})} with a place" + (f"; best +{r[0]} {r[7]} in {r[9]} {r[10]}: {r[11][:50]} {r[6][:40]}" if r else ""))
print(dict(total))
