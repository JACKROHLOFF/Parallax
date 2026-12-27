#!/usr/bin/env python3
"""panel_tests.py: the recorded panel tests as they were first made (panels/tests) and as fix-panels corrected them, three times each on the frozen base; how many steps each judges, and what is said when one fails."""
import collections, os, re, sys, types
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); import gate
PAR = Path(__file__).resolve().parents[2]; base = gate.Base(os.path.expanduser("~/gate-base")); o = types.SimpleNamespace(); run = gate.enter(base, o); os.environ.update(TREE=base.tree, WORK=base.work); gate.programs(base.work, ("foundation",)); tests = gate.Tests(base, gate.Place(base, run), gate.Slot(base.at))
pairs = [(v, str(PAR / d / f)) for f in sorted(x.name for x in (PAR / "panels/tests").glob("appkit-panel-*.m")) for v, d in (("first", "panels/tests"), ("corrected", "fix-panels/tests")) if (PAR / d / f).exists()]
gate.prepare_tests(tests, [p for _, p in pairs]); jobs = [(p, a) for _, p in pairs for a in ("today", "2018")]; runs = [tests.many(jobs) for _ in range(3)]
for v, p in pairs:
    text = open(p).read(); asked = len(re.findall(r'^\s*\{".*(?:YES|NO), \{', text, re.M)), len(re.findall(r'^\s*\{".*YES, \{', text, re.M)); words = len(re.findall(r'"(?:value|on|title|choice|shown|front|gone)[^"]*"', text))
    print(f"{Path(p).stem:44} {v:9} steps {asked[0]:3}, judged {asked[1]:3}, expectations {words:3}   today {'/'.join(r[p, 'today'][0] for r in runs)}   2018 {'/'.join(r[p, '2018'][0] for r in runs)}")
    if (r := runs[0][p, "today"])[0] != "ok": print("       ", r[1][:300])
gate.leave(run)
