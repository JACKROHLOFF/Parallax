#!/usr/bin/env python3
"""compare.py MAC.json OTHER.json: check by check, what passes on macOS and not on the other. A check that fails on macOS is the test's own fault and is named apart. Ends with 1 if something differs."""
import json, sys
a, b = (json.load(open(f))["tests"] for f in sys.argv[1:3]); worse = 0
for t in sorted(a):
    if t not in b: print(f"{t}: not run on the other"); continue
    for c, v in a[t]["checks"].items():
        o = b[t]["checks"].get(c, "never reached")
        if v != "ok": print(f"TEST {t}: {c}: fails on macOS itself: {v}")
        elif o != "ok": worse += 1; print(f"DIFFERS {t}: {c}: {o}")
    if a[t]["state"] == "skipped": print(f"{t}: skipped on macOS")
print(f"{worse} checks differ"); sys.exit(worse > 0)
