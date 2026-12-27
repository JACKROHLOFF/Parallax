#!/usr/bin/env python3
"""behind.py TAG [APP...]: what is wrong behind the steps that Darling couldn't take, from one run of the farm with BEHIND=1.

functions.py counts such functions as "behind another" and can't say more. Here their steps' own actions were sent by hand, so each one can be held against macOS like any other: what stands below is what would be found wrong only
after the first fault is repaired and the farm has run once more. Nothing here counts as working. LAB, SHOW and REFERENCE as for functions.py."""
import collections, copy, os, sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2] / "farm")]
sys.dont_write_bytecode = True
import functions as fn


def explored(seen): return (seen.get("use") or {}).get("explored") or {}


def beyond(there, here):
    """The lines of functions.compare for all that lies behind a step that was sent by hand; the step itself too, since what it does is known now"""
    some = explored(here).get("behind") or {}; steps = [f["name"] for f in some.get("functions") or [] if " / " not in f["name"]]
    if not steps: return []
    mac, ours = copy.deepcopy(there), copy.deepcopy(here); mac["use"].pop("eye", None)
    explored(mac)["functions"] = [f for f in fn.functions(there) if f["name"].split(" / ")[0] in steps]
    explored(ours)["functions"] = [{**f, **({"did": [d for d in f["did"] if not (d[0] == "outside" and str(d[1]).startswith("by hand"))]} if "did" in f else {})} for f in some["functions"]]
    explored(ours)["end"] = some.get("end") or "held"; explored(ours)["menus"] = []
    return [l for l in fn.compare(mac, ours) if l["verdict"] != "quiet on macOS"]


def main(tag, *apps):
    mac, _, looked = fn.table(tag, apps); lines = {a: beyond(mac[a], here) for a, here in looked.items()}; lines = {a: some for a, some in lines.items() if some}
    total = sum(map(len, lines.values())); count = collections.Counter(l["verdict"] for some in lines.values() for l in some)
    print(f"{tag}: {total} functions of {len(lines)} apps at or behind steps that can't be taken here; with the step's action sent by hand {count['same']} do as on macOS: only the step itself is wrong there. " + ", ".join(f"{n} {v}" for v, n in count.most_common() if v != "same"))
    causes = collections.defaultdict(lambda: collections.defaultdict(list))
    for a, some in lines.items():
        for l in some:
            if l.get("cause"): causes[l["cause"]][a].append(l)
    for cause, where in sorted(causes.items(), key=lambda x: (-len(x[1]), -sum(map(len, x[1].values())), x[0]))[:fn.SHOW]:
        a, some = next(iter(where.items())); print(f"{len(where):4} apps {sum(map(len, where.values())):5} functions  {cause}\n{'':22}{', '.join(where)[:120]}; {a}: {some[0]['name'][:110]}")


if __name__ == "__main__": main(*(sys.argv[1:] or sys.exit(__doc__)))
