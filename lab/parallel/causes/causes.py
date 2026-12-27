#!/usr/bin/env python3
"""causes.py foundation|appkit: finds the causes that wrong answers share, by trying. Every site that a wrong call passes (trace.py) is switched, one at a time: a condition held true or false, a statement left out, a comparison moved by one,
a rounding taken away, another constant, macOS's own value put in where a value is returned or stored; then rules: guards at the start of the asked method, values at its end, what an object starts with. The switch that makes the most recorded answers macOS's, and none wrong that was right, is the nearest thing to the cause.
CZ/GROUP.switches.tsv: healed, lost, methods, classes, site, how, argument, kind, file, class, method, text, healed calls, lost calls.   FILES=word,word only sites in files with one of these words.
It sees only the part of macOS's answers that is released for work (lab.py)."""
import sys
from search import *

if __name__ == "__main__":
    g = sys.argv[1]; S = Search(g); words = os.environ.get("FILES", "").split(",") if os.environ.get("FILES") else None; angelic = is_angelic(S)
    S.evaluate(switches(S, words), angelic); S.evaluate(rules(S), lambda *x: False, name="rules"); rows = []
    for (s, h, a), ns in S.healed.items():
        kind, file, cls, method, *_, text = S.table[s]; l = S.lost[s, h, a]
        rows.append((len(ns), len(l), len({S.C[n].method for n in ns}), len({S.C[n].cls for n in ns}), s, h, a, kind, file, cls, method, text[:120], " ".join(map(str, sorted(ns))), " ".join(map(str, sorted(l)[:30]))))
    rows.sort(key=lambda r: (r[1] - r[0], r[4]))
    with open(CZ / f"{g}.switches.tsv", "w") as f: f.writelines("\t".join(map(str, r)) + "\n" for r in rows)
    S.say(f"{S.lab.count} trials; {len(rows)} switches heal something; {len(set().union(*S.healed.values()))} of {len(S.wrong)} wrong answers are healed by at least one, {len(set().union(*[v for k, v in S.healed.items() if k[2] != '*' and not S.lost[k]]))} by one that is a rule and loses nothing")
