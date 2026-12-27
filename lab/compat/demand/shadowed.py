#!/usr/bin/env python3
"""shadowed.py PARTS: hollow functions that hide a working one. PARTS: a folder in LAB/exp/parts.

The factory writes a shell ("Stub called: NAME") for every function that macOS's library exports and Darling's library of the same name doesn't. If another library of Darling's has the real one, the tests link that one
and pass, while applications link the framework, as on macOS, and get the shell. Found with nw_path_monitor_create: Network.framework had the shell, libnetwork the function that five tests prove, and every Qt
application believed that there is no network monitor. Writes LAB/scratch/shadowed.json: {library: {function: [libraries that have the real one]}}."""
import collections, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab")); T = LAB / "swift-compiler/usr/bin"; parts = LAB / "exp/parts" / sys.argv[1] / "libexec/darling"; base = Path(os.path.realpath(LAB / "builds/all95-lab/darling")) / "opt/libexec/darling"
files = {}
for root in (base, parts):
    for d in ("usr/lib", "System/Library/Frameworks", "System/Library/PrivateFrameworks", "System/iOSSupport/System/Library"):
        for dp, _, fs in os.walk(root / d):
            for f in fs:
                p = Path(dp, f)
                if p.is_symlink() or p.stat().st_size < 4096: continue
                with p.open("rb") as h:
                    if h.read(4) in (b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe"): files[str(p.relative_to(root))] = p


def look(item):
    r, p = item; shells = {m.decode() for m in re.findall(rb"Stub called: ([A-Za-z_0-9]+)\0", p.read_bytes())}
    out = subprocess.run([T / "llvm-nm", "-gU", "-arch", "x86_64", p], capture_output=True, text=True, errors="replace").stdout
    return r, shells, {f[-1][1:] for l in out.split("\n") if len(f := l.split()) >= 3 and f[-2] in "TSD"}


real, shells = collections.defaultdict(list), {}
with ThreadPoolExecutor(3) as pool:
    for r, s, exported in pool.map(look, files.items()):
        shells[r] = s & exported
        for n in exported - s: real[n].append(r)
found = {r: {n: real[n] for n in sorted(s) if n in real} for r, s in shells.items()}; found = {r: f for r, f in found.items() if f}
(LAB / "scratch/shadowed.json").write_text(json.dumps(found, indent=1))
print(f"{len(files)} libraries, {sum(map(len, shells.values()))} hollow functions, {sum(map(len, found.values()))} of them hide a real one, in {len(found)} libraries")
for r, f in sorted(found.items(), key=lambda x: -len(x[1]))[:40]:
    by = collections.Counter(Path(l).name for ls in f.values() for l in ls[:1]); print(f"{len(f):4} {Path(r).name:28} {', '.join(f'{k} {v}' for k, v in by.most_common(3)):50} {' '.join(list(f)[:4])[:110]}")
