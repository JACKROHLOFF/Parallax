#!/usr/bin/env python3
"""reach.py RESEARCH: how much of what people do on macOS has each piece of architecture.json on its way; writes reach.json.
RESEARCH: folder lab/research of claude/compat-research (its families/ sorts the recorded functions; blind lists stay closed).
'on the way': functions with the piece on their way (they overlap: a tab in a settings window stands in two pieces).
'first': the same, each function counted once, for the first piece on its way from the app's start. These don't overlap and may be added up.
'only': functions that wait for this piece and no other one here."""
import collections, json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
def main(research):
    sys.path[:0] = [str(Path(research) / "families")]
    import families as F
    pieces = [p for p in json.loads((HERE / "architecture.json").read_text())["pieces"] if p["families"]]
    def kinds(step, fam):
        k = {fam}
        if re.search(r"\[(menuAction:|itemSelected:|sendSelection)\]", step): k.add("SCENE")
        if fam.startswith("in the ") or fam in ("colour panel", "font panel", "print panel", "spelling panel", "printing"): k.add("PANEL")
        return k
    onway, first, only, apps = collections.Counter(), collections.Counter(), collections.Counter(), collections.defaultdict(set)
    total = 0; explored = set()
    for app, seen in F.genuine().items():
        some = F.sorted_functions(seen); fams = {n: k for n, k, _ in some}
        for name in fams:
            total += 1; explored.add(app); steps, way = name.split(" / "), []
            for i in range(1, len(steps) + 1):
                w = " / ".join(steps[:i]); leaf = F.fn.leaf(steps[i - 1])
                k = kinds(steps[i - 1], fams.get(w) or F.family(w, "menu" if leaf["kind"] == "menu" else "click", {}))
                for p in pieces:
                    if k & set(p["families"]) and p["id"] not in way: way.append(p["id"])
            for p in way: onway[p] += 1; apps[p].add(app)
            if way: first[way[0]] += 1
            else: first["none of these"] += 1
            if len(way) == 1: only[way[0]] += 1
    out = {"functions": total, "apps": len(explored), "pieces": {p["id"]: {"on the way": onway[p["id"]], "apps": len(apps[p["id"]]), "first": first[p["id"]], "only": only[p["id"]]} for p in pieces}, "none of these": first["none of these"]}
    (HERE / "reach.json").write_text(json.dumps(out, indent=1) + "\n"); print(json.dumps(out, indent=1))
if __name__ == "__main__": main(sys.argv[1])
