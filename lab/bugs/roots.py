#!/usr/bin/env python3
"""roots.py TAG|PACK [--dev DARLING_DEV] [--json FILE] [--all]: the lost functions of a run, each under the one thing that lost it, and the ones that nobody tried kept apart.

farm/functions.py says "behind another" for every function whose way leads through one that wasn't the same. Two different things hide in it: the way is really shut, or the explorer's time ran out before it went there. This tool looks at how the exploring ended:
  shown       the function was tried and did something else, or it is behind one that did nothing, isn't there, hangs or raises
  the app     the app ended, or never got to a window, so nothing in it could be tried
  not tried   the explorer stopped by its time and the way was at least partly open. No statement about Darling: run these apps again with a longer EXPLORE_SECONDS
Each root is put to a piece of work of architecture.json by the rules of shown.py, after the two groups above are taken out. Seconds, nothing is run."""
import collections, json, os, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
args = sys.argv[1:] or sys.exit(__doc__)
opt = lambda n: args[args.index(n) + 1] if n in args else None
HERE = Path(__file__).resolve().parent; dev = Path(opt("--dev") or HERE.parent); sys.path[:0] = [str(dev / "farm"), str(dev / "runtime/farm"), str(HERE)]
os.environ.setdefault("LAB", "/nonexistent")
import against, functions as F, health, shown
tag = args[0]; run = health.load(tag if Path(tag).exists() else Path(os.environ["LAB"]) / "farm/results" / tag); mac = against.genuine()
SHUT = {"nothing", "missing", "off", "hangs", "raises", "ends the app", "other"}
roots, kinds, total, same = collections.defaultdict(list), collections.Counter(), 0, 0
for app, r in run.items():
    if app not in mac or F.farm.grade(r)[0] == "none": continue
    end = ((r.get("use") or {}).get("explored") or {}).get("end"); lines = [l for l in F.compare(mac[app], r) if not l.get("panel") and l["verdict"] != "quiet on macOS"]
    verdicts = {l["name"]: l["verdict"] for l in lines}; total += len(lines)
    dead = not F.functions(r) and end is None and (not r.get("windows") or (r.get("code") or 0) != 0 or not r.get("alive"))
    for l in lines:
        if l["verdict"] == "same": same += 1; continue
        root = l.get("by") or l["name"]
        if dead: kind, key = "the app", (app, "", health.look(r).get("it said") or health.look(r).get("signature") or health.look(r)["outcome"])
        elif l["verdict"] == "not reached" or l["verdict"] == "behind another" and end not in ("all", None) and verdicts.get(root) not in SHUT: kind, key = "not tried", (app, "", f"the explorer ended by: {end}")
        else: kind, key = "shown", (app, root, l.get("cause") or l["verdict"])
        kinds[kind] += 1; roots[kind, *key].append(l)
print(f"{Path(tag).name}: {total} functions, {same} the same, {total - same} not. Of these " + ", ".join(f"{n} {k}" for k, n in kinds.most_common()))
print(f"of those that were tried: {same} of {total - kinds['not tried']} the same ({100 * same / max(total - kinds['not tried'], 1):.1f} %). The share of all, {100 * same / max(total, 1):.1f} %, is the one to report; this one only bounds it from above")
pieces = collections.defaultdict(lambda: [0, set(), collections.Counter()])
for (kind, app, root, cause), ls in roots.items():
    p = "life-of-the-app" if kind == "the app" else "not tried" if kind == "not tried" else shown.sort(cause)
    pieces[p][0] += len(ls); pieces[p][1].add(app); pieces[p][2][f"{app}: {root[-70:]} ({' '.join(cause.split())[:80]})"] += len(ls)
for p, (n, apps, some) in sorted(pieces.items(), key=lambda x: -x[1][0]):
    print(f"\n{n:4} functions, {len(apps):2} apps  {p}")
    for what, k in some.most_common(999 if "--all" in args else 8): print(f"     {k:3}  {what}")
if opt("--json"): Path(opt("--json")).write_text(json.dumps({"run": Path(tag).name, "functions": total, "same": same, "kinds": kinds, "pieces": {p: {"functions": n, "apps": sorted(a)} for p, (n, a, _) in pieces.items()}}, indent=1) + "\n")
