#!/usr/bin/env python3
"""validate.py FORECAST.json TAG...: is the forecast worth anything? Holds it against runs of Darling that exist: menu commands that did something on macOS and were tried in Darling too.
If gaps on the way of a command mattered, commands with one would fail more often than those without. Prints both shares; LAB as for farm.py. The runs may be older than the source that was read."""
import collections, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE.parent / "families"), str(HERE.parent.parent / "farm")]
import farm, families  # noqa: E402


def main(forecast, *tags):
    said, mac = json.loads(Path(forecast).read_text()), families.genuine()
    bare = lambda n: re.sub(r"^menu ", "", n)
    for tag in tags:
        table, gaps, apps = collections.defaultdict(collections.Counter), collections.Counter(), set()
        for path in sorted((Path(os.environ.get("LAB", "/srv/lab")) / "farm/results" / tag).glob("*.json")):
            app = path.stem
            if app not in said or app not in mac: continue
            here = (json.loads(path.read_text()).get("use") or {}).get("commands") or {}
            there = (mac[app].get("use") or {}).get("commands") or {}
            some = {bare(p): g for p, _, g in said[app]["parts"] if p.startswith("menu ") and " / " not in p}
            for name, did in there.get("did", {}).items():
                if name not in some or name not in here.get("did", {}) and name not in here.get("silent", []) and name != here.get("ended by"): continue
                ok = name in here.get("did", {})
                apps.add(app); table["with a gap" if some[name] else "without"]["answers" if ok else "fails"] += 1
                for g in some[name]: gaps[g, ok] += 1
        print(f"{tag}: {len(apps)} apps with commands on both sides")
        for k, c in table.items(): print(f"  {k:11} {c['fails']:3} of {c['fails'] + c['answers']:3} fail ({100 * c['fails'] / max(1, c['fails'] + c['answers']):.0f} %)")
        for (g, ok), n in gaps.most_common(12): print(f"     {n:3} {'answers' if ok else 'fails':8} {g}")


if __name__ == "__main__": main(*(sys.argv[1:] if len(sys.argv) > 2 else sys.exit(__doc__)))
