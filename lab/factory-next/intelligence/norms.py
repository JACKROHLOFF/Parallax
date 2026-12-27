#!/usr/bin/env python3
"""norms.py: what is usual on genuine macOS? For each method of the system: in how many apps it was asked, and how often it answered nothing (nil, 0, NO), over all open recordings.
Not a rule and not a promise: only how surprising an answer is, for an app that nobody has recorded.

  norms.py make             norms.json.xz from farm/reference/seam-* (lists in BLIND are never opened)
  norms.py ask 'CLASS SELECTOR'"""
import collections, json, lzma, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parent.parent; sys.path[:0] = [str(HERE), str(DEV / "seam")]; sys.dont_write_bytecode = True
import seam

FILE = HERE / "norms.json.xz"


def zero(back): return back.split("\t")[0] in ("nil", "0", "NO", "0.0")


def one(path):
    """{"class selector": [answers that were nothing, answers]} of one app, each question (with its values) once"""
    r = seam.Record(path); seen = {}
    for c in r.calls:
        if c.kind != "m" or not c.back or c.back[0] in ("void", "?") or c.values == ["no such method"]: continue
        who = c.who.replace("super ", ""); plus = "+" if who.startswith("+") else ""
        seen[plus + r.public(who.lstrip("+")) + " " + c.name, tuple(c.values), c.place] = zero(c.back[0])
    n = collections.defaultdict(lambda: [0, 0])
    for (k, _, _), z in seen.items(): n[k][0] += z; n[k][1] += 1
    return dict(n)


def make():
    import experiment
    there = experiment.recordings(); by = collections.defaultdict(dict)
    with ProcessPoolExecutor(3) as pool:
        for app, n in zip(there, pool.map(one, there.values(), chunksize=4)):
            for k, v in n.items(): by[k][app] = v
    some = {k: v for k, v in by.items() if len(v) >= 2}; FILE.write_bytes(lzma.compress(json.dumps(some, separators=(",", ":")).encode()))
    print(f"{len(there)} apps, {len(by)} methods, {len(some)} of them asked by two apps or more; {FILE.stat().st_size / 1e6:.1f} MB")


class Norms:
    def __init__(self, without=()):
        self.by, self.without = json.loads(lzma.decompress(FILE.read_bytes())), set(without)

    def nothing(self, key):
        """(the share of apps' answers that are nothing, how many apps) with a little doubt mixed in; None if nobody else ever asked"""
        apps = {a: v for a, v in self.by.get(key, {}).items() if a not in self.without}
        if not apps: return None
        return (sum(z / n for z, n in apps.values()) + 0.5) / (len(apps) + 1), len(apps)


if __name__ == "__main__":
    if sys.argv[1:] == ["make"]: make()
    elif len(sys.argv) == 3 and sys.argv[1] == "ask": print(Norms().nothing(sys.argv[2]))
    else: sys.exit(__doc__)
