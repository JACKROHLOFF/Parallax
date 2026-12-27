#!/usr/bin/env python3
"""controls.py APP: can a replayed task wrongly say yes? Things are broken in Darling on purpose, one at a time; each must cost the step that needs it. And the task with other input than on macOS, which no recorded answer can supply."""
import os, sys  # noqa
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import task  # noqa: E402
NEEDS = {"insert": "typing arrives", "click": "a click puts the caret there", "write": "Cmd+S puts it into the file", "menukeys": "Cmd+S puts it into the file", "layout": "the text is drawn", "undo": "Cmd+Z takes the word back", "open": "its window is there"}
app = sys.argv[1]; nibs = os.environ.get("NIBS", "/tmp/mdnib"); task.build(); whole = task.run(app, nibs=nibs)["steps"]; bad = 0
if len(whole) < 5 or any(s[1] != "yes" for s in whole): print("without anything broken:", whole)

with ThreadPoolExecutor(2) as pool: outs = list(pool.map(lambda b: task.run(app, broken=b, nibs=nibs), [*NEEDS]))
for b, o in zip(NEEDS, outs):
    said = {s[0]: s[1] for s in o["steps"]}; ok = said.get(NEEDS[b]) == "no"; bad += not ok; print(f"{'seen  ' if ok else 'MISSED'} {b}: no to " + "; ".join(k for k, v in said.items() if v == "no"))
o = task.run(app, word="Grüße 7€", text="# Heading\n\nÄnderung für heute: 3 × 4 = 12.\n\nzweiter Absatz\n", nibs=nibs); no = [s for s in o["steps"] if s[1] != "yes"]; print("other input:", f"all {len(whole)} steps yes" if not no and len(o["steps"]) == len(whole) else no or "no steps at all"); sys.exit(bad)
