#!/usr/bin/env python3
"""used.py TAG [APP...]: what the apps of a run of farm.py really used, by who wrote it and how sure it is. The recorder (suite/touched.c) rode along and wrote down every Objective-C method that an app sent.

Without APP: how much of Darling the apps use; the methods that the factory knows to be unfinished, by the number of apps that sent them (what to write next, by use and not by names in a file); and for each app that
doesn't work, which of them hardly any working app used: the first things to look at. With APP: all of that app's.
Kinds as in factory/objc/write.py: open (nobody knows yet what it should do), unseen (macOS wasn't asked), constant (macOS always gave the same), silent (macOS showed no effect), declared (only what the header says)."""
import collections, json, lzma, os, re, sys
from pathlib import Path

LAB, HERE = Path(os.environ.get("LAB", "/srv/lab")), Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
sys.dont_write_bytecode = True
WEAK = ("open", "unseen", "partly", "constant", "silent", "declared")


def kinds():
    """{"-Class selector": (kind, why, framework)} of all that the factory wrote and isn't sure of; the methods it is sure of are "real" """
    out = {}
    for f in sorted((LAB / "factory/objc").glob("*/report.json")):
        for c, some in json.loads(f.read_text()).get("methods", {}).items():
            for m, (kind, why) in some.items(): out[f"{m[0]}{c.split('+')[0]} {m[1:]}"] = kind, why, f.parent.name
    return out


def ours():
    """All methods whose code comes from the factory, as the finished libraries have them (made by blame.py's list; laid down once a day)"""
    keep = LAB / "scratch/ours-methods.json"
    return set(json.loads(keep.read_text())) if keep.exists() else set()


def main(tag, *apps):
    import farm
    results = LAB / "farm/results" / tag
    used = {f.name.removesuffix(".used.xz"): set(lzma.decompress(f.read_bytes()).decode("utf-8", "replace").split("\n")) for f in sorted(results.glob("*.used.xz"))}
    state = {t: farm.grade(json.loads((results / f"{t}.json").read_text())) for t in used}
    word = lambda t: state[t][0] if isinstance(state[t], (tuple, list)) else str(state[t])
    how, wrote = kinds(), ours()
    count = collections.Counter(m for u in used.values() for m in u)
    good = {t for t in used if word(t) in ("works", "partly", "bypassed", "runs")}
    fine = collections.Counter(m for t in good for m in used[t])
    if apps:
        for t in apps:
            some = sorted(((fine[m] - (t in good), m) for m in used[t] if m in how), key=lambda x: x)
            print(f"{t} ({word(t)}): {len(used[t])} methods, {len(used[t] & wrote)} written by the factory, {len(some)} of them not sure")
            for n, m in some: print(f"  {how[m][0]:9} {m}   {how[m][2]}; {n} working apps use it; {how[m][1][:90]}")
        return
    sizes = sorted(map(len, used.values()))
    print(f"{len(used)} apps recorded: {sizes[len(sizes) // 2]} methods in the middle case, {sizes[-1]} at most; {len(count)} different ones")
    mine = {m for m in count if m in wrote}
    print(f"written by the factory: {len(mine)} of them, used by {sum(1 for u in used.values() if u & wrote)} apps; not sure: " + ", ".join(f"{v} {k}" for k, v in collections.Counter(how[m][0] for m in count if m in how).most_common()))
    print("\nnot finished, by the number of apps that sent it:")
    for m, n in sorted(((m, n) for m, n in count.items() if m in how and how[m][0] in ("open", "unseen", "partly")), key=lambda x: (-x[1], x[0]))[:60]: print(f"{n:5} {how[m][0]:7} {m}   {how[m][2]}: {how[m][1][:110]}")
    print("\nalways the same answer, or none, by the number of apps that sent it:")
    for m, n in sorted(((m, n) for m, n in count.items() if m in how and how[m][0] in ("constant", "silent", "declared")), key=lambda x: (-x[1], x[0]))[:40]: print(f"{n:5} {how[m][0]:8} {m}   {how[m][2]}")
    print("\nfor each app that doesn't show a window: what it used and hardly any working app did")
    for t in sorted(used):
        if t in good: continue
        some = sorted((fine[m], m) for m in used[t] if m in how)
        print(f"  {t} ({word(t)}, {len(used[t])} methods): " + ("; ".join(f"{m} ({how[m][0]}, {n})" for n, m in some[:6]) or "nothing that the factory is unsure of"))


if __name__ == "__main__": main(*(sys.argv[1:] or sys.exit(__doc__)))
