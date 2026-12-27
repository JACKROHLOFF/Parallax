#!/usr/bin/env python3
"""ruler.py [TAG...] [--dev DARLING_DEV]: how alike is macOS to itself, by the measures that are to speak for the levels of SCALE.md? Reads recordings (blind lists stay shut); for TAG also LAB/farm/results. Seconds, nothing is run.

1. The apps that were recorded twice on macOS in the same version: farm/experience.py, one recording held against the other. What misses here can't be asked of Darling.
2. For each TAG: the same measures, and in which order the properties come: how many apps have the higher one without the lower one.
The tree of a run lies in use.tree and was looked for beside it, so "content" was 0 for every run: read here from both places."""
import collections, json, os, sys, tarfile
from pathlib import Path
sys.dont_write_bytecode = True
args = sys.argv[1:]; dev = Path(args[args.index("--dev") + 1]) if "--dev" in args else Path(__file__).resolve().parent.parent
tags = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--dev")]
os.environ.setdefault("LAB", "/nonexistent"); sys.path[:0] = [str(dev / "farm")]
import against, experience as X, functions as F
HERE = dev / "farm"
blind = {f"unseen-{n}" for n in {"4", "8", "12", *(HERE / "reference/BLIND").read_text().split("#")[0].split()}}
tree = lambda r: r if r.get("tree") else {**r, "tree": (r.get("use") or {}).get("tree")}
contents = X.contents
X.contents = lambda r: type(contents(r))({k: n for k, n in contents(r).items() if k != ("button", "Button")})  # the three buttons of the title bar, which the recorder names so on macOS only
all_ = collections.defaultdict(list)
for p in sorted((HERE / "reference").glob("*.tar.xz")):
    n = p.name.removesuffix(".tar.xz")
    if n in blind or "seam" in n: continue
    with tarfile.open(p) as t:
        for m in t:
            if m.name.endswith(".json"):
                try: r = json.loads(t.extractfile(m).read().decode())
                except ValueError: continue
                if isinstance(r, dict) and r.get("app") and not r.get("trouble"): all_[r["app"], r.get("version")].append((n, r))
def show(title, rows):
    out = []
    for m in ("opens", "stays", "size", "content", "painted", "quits"):
        v = [r[m] for r in rows.values() if m in r]
        if v: out.append(f"{m} {100 * sum(v) / len(v):.0f} % of {len(v)}")
    s = sorted(r["starts"] for r in rows.values() if "starts" in r)
    if s: out.append(f"starts {s[len(s) // 2]:.2f}x (from {s[len(s) // 20]:.2f} to {s[-1 - len(s) // 20]:.2f} for 9 in 10)")
    print(f"{title}: " + "; ".join(out))
twice = {a: X.held(tree(v[0][1]), tree(v[-1][1])) for (a, _), v in all_.items() if len(v) > 1}
show(f"macOS against macOS, {len(twice)} apps recorded twice in the same version", twice)
for m in ("opens", "size", "painted", "quits"): print(f"   not the same on macOS itself, {m}: " + ", ".join(a for a, r in twice.items() if r.get(m) is False))
print("   content below nine tenths: " + ", ".join(f"{a} {r['content']:.2f}" for a, r in twice.items() if r.get("content", 1) < .9))
mac = against.genuine()
for tag in tags:
    rows, does = {}, {}
    for p in sorted((X.farm.FARM / "results" / tag).glob("*.json")):
        r = json.loads(p.read_text())
        if p.stem not in mac or p.stem == "run" or X.farm.grade(r)[0] == "none": continue
        rows[p.stem] = X.held(tree(mac[p.stem]), tree(r))
        l = [x for x in F.compare(mac[p.stem], r) if x["verdict"] != "quiet on macOS" and not x.get("panel")] if F.functions(r) else []
        if l: does[p.stem] = sum(x["verdict"] == "same" for x in l) / len(l)
    show(f"\n{tag}, {len(rows)} apps", rows)
    looks = lambda r: r.get("size") and r.get("content", 1) >= .9 and r.get("painted", True)
    o = [a for a, r in rows.items() if r.get("opens")]
    print(f"   open: {len(o)}; of these look right by all three measures: {[a for a in o if looks(rows[a])]}")
    print(f"   content right in nine tenths, size wrong: {[a for a in o if rows[a].get('content', 0) >= .9 and rows[a].get('size') is False]}")
    print(f"   size right, less than half of the content: {[a for a in o if rows[a].get('content', 1) < .5 and rows[a].get('size')]}")
    print("   functions the same, and the look: " + "; ".join(f"{a} {100 * s:.0f} % {({k: round(v, 2) for k, v in rows[a].items()})}" for a, s in does.items()))
