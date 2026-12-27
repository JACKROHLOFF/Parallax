#!/usr/bin/env python3
"""rank.py FORECAST.json [FINDINGS.json...] > manifest.json: the causes in order, with counts taken anew from macOS's recordings (families/) and from Darling's source (forecast/). REPORT.md is written beside it.

FINDINGS: what the other parts of this research found, a list (or {"findings": list}) of {"id", "title", "area", "status": "measured" or "hypothesis", ...}. They are joined as they are, not judged again.
Order: by the recorded functions that have the cause on their way. That says how much depends on it on macOS, not how much one repair will bring: a function needs every step before it as well."""
import collections, json, subprocess, sys
from pathlib import Path

KEEP = ("id", "area", "title", "status", "numbers", "measured", "apps at most", "user_meets", "place", "proof", "upstream", "repair", "repair_tried", "reproduce", "settle")
HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE / "families")]
import families  # noqa: E402


def main(forecast, *others):
    causes, said, mac = json.loads((HERE / "causes.json").read_text()), json.loads(Path(forecast).read_text()), families.genuine()
    ways = [(a, frozenset(w)) for a, s in mac.items() for w in families.needs(families.sorted_functions(s)).values()]
    explored = len({a for a, _ in ways})
    parts = [(a, p, gaps) for a, v in said.items() for p, _, gaps in v["parts"]]
    for c in causes["ranked"]:
        fams = set(c["families"])
        if fams: hit = [a for a, w in ways if w & fams]; c["counted in"] = f"{len(ways)} functions of {explored} apps, explored on macOS"
        elif "gap" in c: hit = [a for a, p, g in parts if p and c["gap"] in g]; c["counted in"] = f"{sum(bool(p) for _, p, _ in parts)} functions of {len(said)} apps, recorded at the border on macOS"
        else: hit = []; c["counted in"] = "not countable from macOS's recordings: it comes before every function"
        c["functions"], c["apps"] = len(hit), len(set(hit)) or None
        if not hit: c["functions"] = None
    first = [c for c in causes["ranked"] if c["functions"] is None]  # what stops an app stands before all that is in it
    causes["ranked"] = first + sorted((c for c in causes["ranked"] if c["functions"] is not None), key=lambda c: -c["functions"])
    for i, c in enumerate(causes["ranked"], 1): c["rank"] = i
    clear = sum(1 for _, p, g in parts if p and not g)
    total = sum(1 for _, p, _ in parts if p)
    found = []
    for f in others:
        d = json.loads(Path(f).read_text()); d = d if isinstance(d, list) else d.get("findings", [])
        for x in d:
            if "certain" in x: x = {**x, "area": "runtime", "status": x["certain"], "apps at most": x.get("apps")}  # runtime/findings.json: its apps import the call, nobody saw them meet the fault
            found.append({**{k: x[k] for k in KEEP if k in x}, "from": f"{Path(f).parent.name}/{Path(f).name}"})
    there, asked = {x["id"] for x in found}, {i for s in causes["beneath"]["steps"] for i in s["covers"]}
    if others and any(x["area"] == "runtime" for x in found) and asked - there: sys.exit(f"causes.json names findings that aren't there: {sorted(asked - there)}")
    settled = json.loads((HERE / "gates.json").read_text()) if (HERE / "gates.json").exists() else []
    still = sorted((g for g in settled if g["now"] == "open" and g["apps"] > 1), key=lambda g: (-g["apps"], -g["functions_behind"]))
    git = lambda *a: subprocess.run(["git", "-C", str(HERE), *a], capture_output=True, text=True).stdout.strip()
    out = {"schema": 1, "base": git("merge-base", "HEAD", "origin/claude/clever-clarke-vs4j2n"), "recorded apps": len(mac), "explored apps": explored, "functions": len(ways),
           "forecast": {"functions": total, "without a gap in the source": clear, "share": round(100 * clear / max(total, 1), 1)}, **{k: causes[k] for k in ("ranked", "beneath", "not worth it now", "measuring")}, "gates": still, "from the other parts": found}
    (HERE / "manifest.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    L = ["# What stands between Darling and usable Mac apps", "", "Written by `rank.py`; change `causes.json`, not this file. For programs: `manifest.json`.", "",
         f"Counted on macOS's recordings of {len(mac)} apps; {explored} of them were explored function by function ({len(ways)} functions). **No Darling ran for this ranking**: what is said about Darling comes from results that were already in the repository, named each time, or from its source; only the faults beneath every app were measured on a Darling built for that. The blind lists (farm/reference/BLIND) were not opened.", "",
         "## In order", "", "\"Functions\" have the cause on their way on macOS. That is what depends on it, not what one repair brings.", "", "| | Cause | Functions | Apps | In Darling | Why |", "|---|---|---|---|---|---|"]
    L += [f"| {c['rank']} | **{c['title']}** (`{c['id']}`) | {c['functions'] or 'all'} | {c['apps'] or ''} | {c['darling']} | {c['cause']} |" for c in causes["ranked"]]
    L += ["", "Next step for each: `next` in `manifest.json`.", "", "## Beneath every app", "", causes["beneath"]["about"], ""]
    L += [f"{i}. **{s['title']}** (`{s['id']}`, {s['status']}). {s['why']}. *Next:* {s['next']}." for i, s in enumerate(causes["beneath"]["steps"], 1)]
    L += ["", "## What not to do first", "", f"**More names and fewer empty methods.** {clear} of {total} recorded functions ({100 * clear / total:.0f} %) send no Objective-C message that Darling's newest saved source lacks or leaves empty. In three older runs, menu commands without such a gap failed in 30 to 38 % of the cases all the same. What is wrong is what methods do, and what never comes up. Not seen by this: Swift calls, and answers that are wrong.", "", "## Where the measuring misleads", ""]
    L += [f"- **{m['title']}** ({m['status']}). {m['why']}. *Repair:* {m['fix']}." for m in causes["measuring"]]
    if settled:
        n = collections.Counter(g["now"] for g in settled)
        L += ["", "## Single gaps that are still open", "", f"The discovery audit lists {len(settled)} gaps that recorded apps meet, from lists of 24 December. Held against the newest saved source (`settle_gates.py`): {n['open']} are still there, {n['answered']} are answered by now, {n['unknown']} can't be told by reading. Those of more than one app, all to be seen in a run before they count as a cause:", "",
              "| Gap | Apps | Functions after it | In the source |", "|---|---|---|---|"] + [f"| `{g['gate']}` | {g['apps']} | {g['functions_behind']} | {g['why']} |" for g in still]
    if found:
        area = collections.defaultdict(collections.Counter)
        for x in found: area[x["from"].removesuffix(".json")][x.get("status", "?")] += 1
        L += ["", "## All findings of the other parts", "", "In `manifest.json`, `from the other parts`, each with its numbers and repair: " + "; ".join(f"{k} " + ", ".join(f"{v} {s}" for s, v in c.items()) for k, c in area.items()) + "."]
    (HERE / "REPORT.md").write_text("\n".join(L) + "\n")
    print(json.dumps([[c["rank"], c["id"], c["functions"], c["apps"]] for c in causes["ranked"]]))


if __name__ == "__main__": main(*(sys.argv[1:] or sys.exit(__doc__)))
