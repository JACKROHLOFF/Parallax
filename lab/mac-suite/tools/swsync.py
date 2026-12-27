#!/usr/bin/env python3
"""Copies SwiftUI's sources from the checkout with the authors' history into the build's tree: only files whose text changed, so that a build does no more than it must."""
import os, shutil
from pathlib import Path
L = Path(os.environ["LAB"]); a = L / "upstream-watch/with-authors/Sources"; b = L / "src/darling-work/src/external/OpenSwiftUI/Sources"
if not any(a.rglob("*.swift")): raise SystemExit(f"no Swift sources in {a}: nothing done")
want = {p.relative_to(a) for p in a.rglob("*") if p.is_file()}; have = {p.relative_to(b) for p in b.rglob("*") if p.is_file()}
new = [p for p in sorted(want) if p not in have or (a / p).read_bytes() != (b / p).read_bytes()]; gone = sorted(have - want)
for p in new: (b / p).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(a / p, b / p)
for p in gone: (b / p).unlink()
print(f"{len(new)} copied, {len(gone)} removed", *gone[:10], sep="\n  ")
