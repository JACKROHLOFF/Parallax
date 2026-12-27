#!/usr/bin/env python3
"""lacking.py NAMES PARTS: which of the names in NAMES (a name per line, "# FRAMEWORK" above each group) no library of PARTS exports. In the lab; a few seconds. Says for each group in which file the names were looked for."""
import os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab"))
root = Path(sys.argv[2]) / "libexec/darling"
files = [f for d in ("usr/lib/swift", "System/Library/Frameworks", "usr/lib") for f in (root / d).rglob("*") if f.is_file() and not f.is_symlink() and (f.suffix == ".dylib" or f.name == f.parents[2].name.removesuffix(".framework"))]


def names(f):
    said = subprocess.run([LAB / "swift-compiler/usr/bin/llvm-nm", "-gU", "--arch=arm64", f], capture_output=True, text=True, errors="replace").stdout
    return f, {l.split()[-1] for l in said.splitlines() if l.strip()}


with ThreadPoolExecutor(8) as pool:
    where = {}
    for f, found in pool.map(names, files):
        for n in found:
            where.setdefault(n, f)
group, missing = "", {}
for line in open(sys.argv[1]):
    if line.startswith("#"):
        group = line[1:].strip(); missing[group] = [0, 0, {}, []]; continue
    if not line.strip(): continue
    n = line.split()[0]; g = missing[group]; g[0] += 1
    if n in where: g[2][where[n].name] = g[2].get(where[n].name, 0) + 1
    else: g[3].append(n)
for g, (all_, _, here, gone) in missing.items():
    print(f"{g}: {all_} asked, {all_ - len(gone)} there {here}, {len(gone)} missing")
    if gone:
        said = subprocess.run([LAB / "swift-compiler/usr/bin/swift-demangle"], input="\n".join(re.sub("^_", "", n) if n.startswith("_$") else n for n in gone), capture_output=True, text=True).stdout
        print("  " + "\n  ".join(said.splitlines()))
