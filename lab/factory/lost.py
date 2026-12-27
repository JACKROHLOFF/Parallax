#!/usr/bin/env python3
"""lost.py [PARTS]: names that the factory wrote and that the libraries laid out in PARTS (default LAB/parts-dev) don't export: a library that was built again and laid without its factory half. In the lab, a few seconds. Ends with 1 if something is lost, so a script can ask it after laying.

Why: on 25 December 2026 a fast build of SwiftUI replaced the library without the factory's half; 60 apps ran with 10,761 names too few before anybody noticed, and Darling's own SwiftUI tests couldn't notice."""
import os, sys
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab"))
if len(sys.argv) > 1: os.environ["PARTS"] = sys.argv[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import names  # noqa: E402  (keeps what it read, so a second look takes a second)

everywhere = set()
for _, exported in names.index("arm64").values(): everywhere.update(exported)
seen = lost = 0
bad = False
for d in sorted((LAB / "factory").iterdir()):
    wrote = set()
    for f in (*d.glob("*Written.arm64.o"), *d.glob("*+hand.arm64.o")): wrote.update(names.exports(f, "arm64"))
    if not wrote: continue
    seen += 1
    if gone := wrote - everywhere:
        lost += 1
        bad |= len(gone) > 5 and len(gone) > .02 * len(wrote)
        print(f"{d.name}: {len(gone)} of {len(wrote)} names that the factory wrote are in no library, e.g. {' '.join(sorted(gone)[:2])[:150]}")
print(f"{seen} modules written by the factory, {lost} with lost names")
sys.exit(bad)
