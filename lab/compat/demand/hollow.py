#!/usr/bin/env python3
"""hollow.py PARTS: which empty functions the most real applications ask for. An empty function lets a program start and then tells it nothing: no crash points at it. This is the list to work off from the top.

Two kinds: shells of the factory ("Stub called: NAME") and functions in Darling's own sources that only say so (STUB(), "NAME unimplemented"), as far as the text names the function. Demand: the imports of the known
applications (LAB/scratch/needs), without the sealed ones. Writes LAB/scratch/hollow.json."""
import collections, glob, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab")); T = LAB / "swift-compiler/usr/bin"; parts = LAB / "exp/parts" / sys.argv[1] / "libexec/darling"; base = Path(os.path.realpath(LAB / "builds/all95-lab/darling")) / "opt/libexec/darling"
files = {}
for root in (base, parts):
    for d in ("usr/lib", "System/Library/Frameworks", "System/Library/PrivateFrameworks"):
        for dp, _, fs in os.walk(root / d):
            for f in fs:
                p = Path(dp, f)
                if p.is_symlink() or p.stat().st_size < 4096: continue
                with p.open("rb") as h:
                    if h.read(4) in (b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe"): files[str(p.relative_to(root))] = p


def look(item):
    r, p = item; b = p.read_bytes(); out = subprocess.run([T / "llvm-nm", "-gU", "-arch", "x86_64", p], capture_output=True, text=True, errors="replace").stdout
    return r, {m.decode() for m in re.findall(rb"Stub called: ([A-Za-z_0-9]+)\0", b)}, {f[-1][1:] for l in out.split("\n") if len(f := l.split()) >= 3 and f[-2] == "T"}


hollow, real = {}, set()
with ThreadPoolExecutor(3) as pool:
    for r, s, e in pool.map(look, files.items()):
        real |= e - s
        for n in s & e: hollow.setdefault(n, r)
sealed = set(json.loads(Path("/srv/work/intel/lab/factory-next/reconstruction/loop/unseen.json").read_text())["sealed"]); want = collections.defaultdict(set); apps = set()
for f in glob.glob(str(LAB / "scratch/needs/**/*.json"), recursive=True):
    a = Path(f).stem
    if a in sealed: continue
    try: d = json.load(open(f))
    except Exception: continue
    if not isinstance(d, dict): continue
    apps.add(a)
    for ns in (d.get("hard") or {}).values():
        for n in ns: want[n].add(a)
row = sorted(((len(want["_" + n]), n, r) for n, r in hollow.items() if "_" + n in want and n not in real), reverse=True)
(LAB / "scratch/hollow.json").write_text(json.dumps([{"function": n, "library": r, "apps": sorted(want["_" + n])} for _, n, r in row], indent=1))
print(f"{len(hollow)} hollow functions; {len(row)} are asked for by {len(set().union(*[want['_' + n] for _, n, _ in row]) if row else ())} of {len(apps)} known applications")
by = collections.defaultdict(set)
for c, n, r in row: by[Path(r).name] |= want["_" + n]
print("by library:", ", ".join(f"{k} {len(v)}" for k, v in sorted(by.items(), key=lambda x: -len(x[1]))[:16]))
for c, n, r in row[:45]: print(f"{c:5} {n:58} {Path(r).name:26} {' '.join(sorted(want['_' + n])[:4])}")
