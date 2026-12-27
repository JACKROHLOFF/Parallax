#!/usr/bin/env python3
"""carry.py: which results of bare/ carry over to a real Darling and which don't, from the runs that exist: Darling's own test programs (runtime/evidence/bugs-2026-12-25/all-full.tsv, 25 December, and compat/results-x86_64.tsv, 23 and 24 December) and the
recorded calls (compat/calls/agree, 24 December) against the frozen base of the gate. BLIND=file writes the tests that pass in a real Darling and fail here: a change that breaks one of them can't be seen by the gate."""
import collections, os, pickle, re, sys
from pathlib import Path
EVAL = Path(__file__).resolve().parents[1]; LAB = EVAL.parents[1]; sys.path.insert(0, str(EVAL)); B = Path(os.environ.get("GATE_BASE", os.path.expanduser("~/gate-base"))); m = pickle.loads((B / "measured.pickle").read_bytes()); facts = pickle.loads((B / "facts.pickle").read_bytes())
bare = {}
for (n, age), r in m["tests"].items(): bare.setdefault(os.path.basename(n).rsplit(".", 1)[0], {})[age] = r[-1]
state = {n: "ok" if "ok" in r.values() else "no" if set(r.values()) & {"fails", "ends", "no end"} else None for n, r in bare.items()}
AREA = [("XPC, connections, ports, tasks", r"xpc|nsconnection|port\b|nsport|messageport|task|distributed|notif.*center"), ("files, volumes, links, attributes", r"file|url|fsref|path|bundle|volume|directory|trash"), ("defaults, accounts, locale, dates", r"pref|defaults|locale|date|calendar|timezone|format"), ("threads, queues, run loops", r"thread|queue|runloop|run-loop|dispatch|operation|timer"),
        ("look and measure of controls", r"aqua|look|width|height|size|metric|bezel|slider|button|segment|theme|appearance|tile|frame|draw|image|color|colour|graphics"), ("windows, events, menus", r"window|event|menu|key|mouse|drag|toolbar|panel|sheet|screen|pasteboard"), ("text", r"text|font|glyph|typeset|string|attributed")]
area = lambda n: next((a for a, w in AREA if re.search(w, n, re.I)), "the rest"); blind = {}
for f, day in (("runtime/evidence/bugs-2026-12-25/all-full.tsv", "25 December, 533 tests of Foundation and below"), ("compat/results-x86_64.tsv", "23 and 24 December, an older tree")):
    lab = {}
    for l in open(LAB / f, errors="replace"): a = l.rstrip("\n").split("\t"); lab[re.sub(r"-(x86_64|arm64)$", "", a[0].split("--", 1)[-1])] = a[1]
    c = collections.defaultdict(collections.Counter)
    for n, r in lab.items():
        if r in ("ok", "FAIL") and state.get(n): c[area(n)][state[n], r] += 1; c["ALL"][state[n], r] += 1; blind.update({n: day}) if (state[n], r) == ("no", "ok") else None
    print(f"\nTest programs against a real Darling of {day}\n{'':36}pass here: pass there   fail there | fail here: pass there   fail there")
    for k, x in sorted(c.items(), key=lambda x: (x[0] == "ALL", -sum(x[1].values()))): a, b, d, e = x["ok", "ok"], x["ok", "FAIL"], x["no", "ok"], x["no", "FAIL"]; print(f"{k:36}{a + b:9}: {a:9} ({100 * a / max(a + b, 1):5.1f} %) {b:5} | {d + e:9}: {d:9} ({100 * d / max(d + e, 1):5.1f} %) {e:5}")
if os.environ.get("BLIND"): Path(os.environ["BLIND"]).write_text("# passes in a real Darling (last seen), fails in bare/: a change that breaks it isn't seen by the gate; the lab has to run it\n" + "".join(f"{n}\t{area(n)}\t{d}\n" for n, d in sorted(blind.items())))
for g in ("foundation", "appkit"):
    agree = set()
    for w in (LAB / f"compat/calls/agree/{g}-x86_64.txt").read_text().split("\n", 1)[1].split(): a, _, b = w.partition("-"); agree.update(range(int(a), int(b or a) + 1))
    t, k = facts["calls"][g], m["calls"][g]; one = [n for n in agree if n in k and not t[n][3]]; bad = [n for n in one if not all(k[n])]; by = collections.Counter(t[n][0] for n in bad)
    print(f"\n{g}: of {len(one)} calls that Darling answered like macOS on 24 December {len(bad)} are wrong here ({100 * len(bad) / len(one):.2f} %): " + ", ".join(f"{c} {n}" for c, n in by.most_common(14)))
