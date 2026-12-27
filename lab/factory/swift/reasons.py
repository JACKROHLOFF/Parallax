#!/usr/bin/env python3
"""reasons.py [MOST]: why the generator left declarations out, over all generated modules: how many declarations each reason costs, and in which modules. In the lab."""
import json, os, re, sys
from collections import Counter, defaultdict
from pathlib import Path
count, where = Counter(), defaultdict(Counter)
for r in Path(os.environ.get("LAB", "/srv/lab"), "factory").glob("*/report.json"):
    d = json.loads(r.read_text())
    for l in d.get("left", []):
        why = re.sub(r"\(aka.*?\)", "", l["why"]).strip()[:150]
        count[why] += 1; where[why][d["module"]] += 1
print(sum(count.values()), "declarations left out,", len(count), "reasons")
for why, n in count.most_common(int(sys.argv[1]) if len(sys.argv) > 1 else 40):
    print(f"{n:5} {why}   [{', '.join(f'{m} {k}' for m, k in where[why].most_common(4))}]")
