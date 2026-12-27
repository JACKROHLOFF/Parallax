#!/usr/bin/env python3
"""reconcile.py NAME=TREE... [--written FOLDER]: probes.py on several source trees; writes source-state.json {bug: {name: there|changed|no place}}, which index.py reads.
The names used here: read (the older base on which the bugs were read or run), integrated (parallel/tools/combined-tree.sh), parallel (the same with parallel/merge.sh and the four fix lanes), next (combined-tree.sh with UP=newest upstream)."""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
import probes
def main(args):
    written = Path(args[args.index("--written") + 1]).resolve() if "--written" in args else None
    trees = dict(a.split("=", 1) for a in args if "=" in a); out = {}
    for name, tree in trees.items():
        probes.cache.clear()
        for slug, (state, _) in probes.run(Path(tree).resolve(), written).items(): out.setdefault(slug, {})[name] = state
    (probes.HERE / "source-state.json").write_text(json.dumps({"trees": list(trees), "bugs": out}, indent=1, sort_keys=True) + "\n")
    for name in trees: print(name, {s: sum(b[name] == s for b in out.values()) for s in ("there", "changed", "no place")})
if __name__ == "__main__": main(sys.argv[1:])
