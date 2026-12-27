#!/usr/bin/env python3
"""settle_gates.py GATES.json INDEX.json TREE OUT.json: which of the discovery audit's open gates (discovery-audit/out/gates.json, made from lists of 24 December) are still open in Darling's newest saved source? Seconds.

GATES.json   discovery-audit/out/gates.json     INDEX.json, TREE   from forecast/source_index.py and forecast/get_tree.sh
Verdicts:  open       the source still lacks the method, leaves it empty or only says that it was called; for a callback: nothing in the source names it outside headers
           answered   the class, or a private class under it that the objects are really of, has a method that does something; for a callback: the source names it (perhaps in another place or of another class: whether it is sent at the right time isn't known)
           unknown    a setting that is kept: only inert.py or a run can tell whether anybody looks at it; or the web engine, whose source isn't in the tree"""
import collections, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE / "forecast")]
import forecast  # noqa: E402


def main(gates, index, tree, out):
    index, words = forecast.load(index), collections.defaultdict(set)
    for root in (Path(tree) / "tree/src", Path(tree) / "written"):
        for p in root.rglob("*"):
            if p.suffix not in (".m", ".mm") or re.search(r"/(?:tests?|dev-stubs|examples)/", str(p)): continue
            for w in set(re.findall(r"\w+(?=\s*:)|@selector\([\w:\s]+\)|(?<=[\w\])])\s+\w+(?=\s*\])", p.read_text(errors="replace"))): words[w.strip() + ("]" if w[0].isspace() else "")].add(p.name)
    rows = []
    for g in json.loads(Path(gates).read_text())["gates"]:
        name, m = g["gate"], re.match(r"([-+])\[(\w+) ([\w:]+)\]$", g["gate"])
        found, why = "unknown", ""
        if m and m[2].startswith("WK"): why = "the web engine's source isn't in the tree"
        elif m and g.get("kind") == "inert": why = "a setting that is kept"
        elif m:
            got = forecast.verdict(m[1], tuple(forecast.family(m[2], index)) or (m[2],), m[3], index)
            if got: found, why = ("answered" if got[0] == "real" else "unknown" if got[0] == "kept" else "open"), f"{got[0]} {got[2]}".strip()
            else: why = "not judged"
        elif g["sort"] == "callback" and " " in name:
            owner, sel = name.split(" ", 1)
            if owner.startswith("WK"): why = "the web engine's source isn't in the tree"
            else:
                first = sel.split(":")
                files = set.intersection(*(words.get(w, set()) for w in first if w)) if ":" in sel else words.get(sel + "]", set()) | words.get(f"@selector({sel})", set())
                found, why = ("answered", "named in " + ", ".join(sorted(files)[:3])) if files else ("open", "no source file names it")
        rows.append({"gate": name, "kind": g.get("kind"), "state before": g.get("state"), "apps": g.get("app_count") or len(g["apps"]), "functions_behind": g.get("functions_behind", 0), "now": found, "why": why})
    Path(out).write_text(json.dumps(rows, indent=1) + "\n")
    print(len(rows), "gates:", dict(collections.Counter((r["state before"], r["now"]) for r in rows)))
    for r in rows:
        if r["now"] == "open": print(f"{r['apps']:4} apps {r['functions_behind']:5} behind  {r['gate']}  ({r['why'][:90]})")


if __name__ == "__main__": main(*(sys.argv[1:] if len(sys.argv) == 5 else sys.exit(__doc__)))
