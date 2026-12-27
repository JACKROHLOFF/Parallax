#!/usr/bin/env python3
"""missing.py PARTS: whole libraries that real applications ask for and this Darling hasn't got, by the number of applications. "weak": the application goes on without it."""
import collections, glob, json, os, sys
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab")); roots = [LAB / "exp/parts" / sys.argv[1] / "libexec/darling", Path(os.path.realpath(LAB / "builds/all95-lab/darling")) / "opt/libexec/darling"]
sealed = set(json.loads(Path("/srv/work/intel/lab/factory-next/reconstruction/loop/unseen.json").read_text())["sealed"]); want, weak, apps = collections.defaultdict(set), collections.defaultdict(set), set()
for f in glob.glob(str(LAB / "scratch/needs/**/*.json"), recursive=True):
    a = Path(f).stem
    if a in sealed: continue
    try: d = json.load(open(f))
    except Exception: continue
    if not isinstance(d, dict): continue
    apps.add(a)
    for kind, to in (("hard", want), ("weak", weak)):
        for lib in (d.get(kind) or {}): to[lib].add(a)
known = {}
def there(lib):
    if lib not in known: known[lib] = any(os.path.exists(r / lib.lstrip("/")) for r in roots) if lib.startswith("/") else None
    return known[lib]
names = {lib for lib in {*want, *weak} if there(lib) is False}
print(len(apps), "applications;", len(names), "libraries of the system are missing")
for lib in sorted(names, key=lambda l: -len(want[l] | weak[l]))[:40]: print(f"{len(want[lib]):4} need, {len(weak[lib] - want[lib]):4} weak  {lib[:95]:95} {' '.join(sorted(want[lib])[:3])}")
if not names: print("kinds of names:", collections.Counter(l.split("/")[0] for l in want).most_common(4), list(want)[:6])
