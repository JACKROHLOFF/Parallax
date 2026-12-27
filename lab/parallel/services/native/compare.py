#!/usr/bin/env python3
"""compare.py SCORES.tsv [TREE]: how near the native replay (replay-all.sh) comes to a real Darling (factory/objc/scores.tsv). Frameworks of which TREE already has a part are counted apart: the factory writes only what is missing
there, so that alone they say little. MOST=n shows the n frameworks that are furthest apart: there GNUstep, a missing neighbour or a real fault is at work."""
import os, sys
from pathlib import Path
real = {f[0]: (int(f[1]), int(f[2])) for f in (l.split("\t") for l in open(Path(__file__).resolve().parents[3] / "factory/objc/scores.tsv")) if len(f) > 2 and f[1].isdigit()}
tree = Path(sys.argv[2]) if len(sys.argv) > 2 else None; kinds = {"only the factory's": [], "partly Darling's": []}; left = []
for f in (l.rstrip("\n").split("\t") for l in open(sys.argv[1])):
    if f[0] not in real: continue
    if f[1] in "-0" or (len(f) > 4 and f[4] not in ("", "0")) or int(f[2]) != real[f[0]][1]: left.append(f[0]); continue
    part = tree and any((tree / x / f[0]).is_dir() for x in ("src/frameworks", "src/private-frameworks", "src/external/cocotron"))
    kinds["partly Darling's" if part else "only the factory's"].append((f[0], int(f[1]), *real[f[0]]))
for kind, all_ in kinds.items():
    if not all_: continue
    apart = lambda x: abs(x[1] - x[2]) / x[3] * 100
    print(f"{kind}: {len(all_)} frameworks, {sum(x[1] for x in all_)} right natively, {sum(x[2] for x in all_)} in Darling, of {sum(x[3] for x in all_)}; {sum(apart(x) <= 5 for x in all_)} within 5 points, {sum(apart(x) <= 1 for x in all_)} within 1")
    for x in sorted(all_, key=apart, reverse=True)[:int(os.environ.get("MOST", 0))]: print("   %-40s native %5d, Darling %5d of %5d" % x)
print("not comparable (can't be compiled whole here, or another recording):", len(left))
