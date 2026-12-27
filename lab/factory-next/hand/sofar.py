#!/usr/bin/env python3
"""sofar.py RUN BASE: what a test run that is still going has lost and won against an accepted version, from the logs of its sandboxes. RUN is the middle of the logs' names (all-run-RUN-...), BASE a version."""
import glob, os, re, sys
LAB = os.environ.get("LAB", "/srv/lab"); run, base = sys.argv[1:3]; asked, lost, won = 0, [], []
known = {l.split("\t")[0]: l.rstrip("\n").split("\t") for l in open(f"{LAB}/cache/hand/tests-{base}.tsv")}
for f in glob.glob(f"{LAB}/runs/all-run-{run}-*.log"):
    for l in open(f, errors="replace"):
        if not (m := re.match(r"(ok  |FAIL|SKIP) (\S+) \((.*?), ([\d.]+) s\)(.*)", l)): continue
        asked += 1; b = known.get(m[2])
        if b and b[1] == "ok" and m[1] == "FAIL": lost.append(f"{m[2]} ({m[3]}) {m[5][:150]}")
        if b and b[1] == "FAIL" and m[1].strip() == "ok": won.append(m[2].replace("-x86_64", ""))
print(asked, "asked,", len(lost), "failed that passed on", base, "(the run asks them again at the end, also alone):"); print("\n".join("  " + l for l in lost)); print(len(won), "pass that failed:", " ".join(won))
