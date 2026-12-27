#!/usr/bin/env python3
"""blind.py: how many unfamiliar apps are left, and which apps of the blind lists aren't unfamiliar? It reads names of files only and opens no recording.

    blind.py DARLING_DEV [--json OUT]     an app of a blind list is spoilt when it is also in an open list or the 78, in an open recording, or in the survey of what apps need (compat/demand), because repairs were chosen by those"""
import argparse, json, tarfile
from pathlib import Path


def names(pack):
    with tarfile.open(pack) as t: return {Path(m.name).stem for m in t if m.name.endswith(".json")}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("dev", type=Path); p.add_argument("--json", type=Path); a = p.parse_args(); farm = a.dev / "farm"
    blind = [int(n) for n in (farm / "reference/BLIND").read_text().split("#")[0].split()]; lists = {int(f.stem.split("-")[1]): f.read_text().split() for f in farm.glob("unseen-*.txt")}
    first = {}; [first.setdefault(app, n) for n in blind for app in lists[n]]
    known = {"in an open list": {x for n in lists if n not in blind for x in lists[n]} | set((farm / "bench-78.txt").read_text().split()), "in an open recording": set(), "in the survey": set()}
    for f in (farm / "reference").glob("*.tar.xz"):
        if f.name.removesuffix(".tar.xz") not in {f"unseen-{n}" for n in blind}: known["in an open recording"] |= names(f)
    for f in (a.dev / "compat/demand").glob("needs-*.tar.xz"): known["in the survey"] |= names(f)
    spoilt = {app: [k for k, v in known.items() if app in v] for app in first if any(app in v for v in known.values())}; recorded = {n for n in blind if (farm / f"reference/unseen-{n}.tar.xz").exists()}
    out = {"blind apps": len(first), "spoilt": len(spoilt), "by": {k: len(v & set(first)) for k, v in known.items()}, "unfamiliar": len(first) - len(spoilt),
           "lists": {n: {"apps": len(lists[n]), "unfamiliar": sum(app not in spoilt and first[app] == n for app in lists[n]), "recorded on macOS": n in recorded} for n in blind}, "spoilt apps": dict(sorted(spoilt.items()))}
    print(json.dumps({k: v for k, v in out.items() if k != "spoilt apps"}, indent=1))
    if a.json: a.json.write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__": main()
