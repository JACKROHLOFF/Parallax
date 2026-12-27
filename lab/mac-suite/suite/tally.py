"""tally.py PAIRS-LOG: how often each step passed on A and on B, with every reason for not passing."""
import collections, json, statistics, sys
from pathlib import Path
runs = {"A": [], "B": []}
for line in Path(sys.argv[1]).read_text().splitlines():
    side, name, *_ = line.split()
    runs[side].append(json.loads((Path(sys.argv[1]).parent / name / "run.json").read_text()))
print(f"A {runs['A'][0]['source']['commit'][:8]} x{len(runs['A'])}, B {runs['B'][0]['source']['commit'][:8]} x{len(runs['B'])}")
if len({r["suite"] for s in runs.values() for r in s}) > 1:
    print("NOT A FAIR COMPARISON: the test suite changed between runs")
table, why, order = collections.defaultdict(lambda: {"A": [], "B": []}), collections.defaultdict(collections.Counter), []
for side, many in runs.items():
    for r in many:
        for c in r["cases"]:
            for s in c.get("steps", []) or [{"step": "(case)", "state": c["state"], "why": c.get("why", "")}]:
                k = (c["id"], s["step"]); table[k][side].append(s["state"]); order += [k] if k not in order else []
                if s["state"] not in ("PASS", "NOT RUN"):
                    why[k][side + ": " + s["why"][:110]] += 1
for k in order:
    a, b = (f"{t.count('PASS')}/{len(t)}" for t in table[k].values())
    mark = "" if table[k]["A"].count("PASS") * len(table[k]["B"]) == table[k]["B"].count("PASS") * len(table[k]["A"]) else (" WORSE in B" if table[k]["A"].count("PASS") / max(1, len(table[k]["A"])) > table[k]["B"].count("PASS") / max(1, len(table[k]["B"])) else " better in B")
    if mark or why[k]:
        print(f"{k[0]:16} {k[1]:46} A {a} B {b}{mark}")
        for reason, n in why[k].most_common(3):
            print(f"{'':19}{n}x {reason}")
print(f"{sum(1 for k in order if not why[k])} other steps passed every time on both")
