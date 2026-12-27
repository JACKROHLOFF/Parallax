#!/usr/bin/env python3
"""unlock.py TAG [MOST]: which few repairs would make the most apps whole at once?

An app works when nothing in it is broken any more, so the most frequent fault isn't the one to repair first: the best set of repairs is the one that covers ALL that is broken in as many apps as possible. This takes what every
app of a run does otherwise than on a genuine macOS (against.py) and what stopped it (farm.py), sorts it into causes, and looks for the best sets of 1, 2, 3... causes. SEEN=1: only what takes something away from the user counts
(no window, a command, a document, typing, a missing text or control), not sizes and places. SHOW=n: so many apps with what still stands in their way."""
import collections, itertools, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
sys.dont_write_bytecode = True
import against, farm

LAB = Path(os.environ.get("LAB", "/srv/lab"))
LOOKS = re.compile(r"another (height|width|place)|a window has another size|rows differs|on differs|a window that macOS doesn't show|menu items are off")


def causes(there, here):
    """{cause: [details]} of one app"""
    out = collections.defaultdict(list)
    state, why = farm.judge(here)
    if state not in farm.SHOWS: out[f"{state}: " + re.sub(r"0x[0-9a-f]+|\d{3,}", "N", why)[:110]].append(why)
    for cause, detail in against.one(there, here):
        if cause == "no window at all" and state not in farm.SHOWS: continue
        out[cause].append(detail)
    return out


def best(apps, most):
    """[(causes, apps that have no others)] for 1, 2, ... causes: exact for small sets, then the best that adds to the last one"""
    apps = {a: frozenset(c) for a, c in apps.items()}
    every = collections.Counter(c for s in apps.values() for c in s)
    whole = lambda some: sum(1 for s in apps.values() if s <= some)
    out, now = [], frozenset()
    for n in range(1, most + 1):
        pool = [c for c, _ in every.most_common(40)]
        if n <= 3: now = max((frozenset(x) for x in itertools.combinations(pool, n)), key=lambda x: (whole(x), sum(every[c] for c in x)))
        else:  # what opens one more app with the fewest further causes
            left = [s - now for s in apps.values() if not s <= now]
            if not left: break
            step = max({*left, *(frozenset([c]) for c in pool if c not in now)}, key=lambda x: ((whole(now | x) - whole(now)) / len(x), sum(every[c] for c in x)))
            now = now | step
        out.append((now, whole(now)))
        if whole(now) == len(apps): break
    return out


def main(tag, most="12"):
    mac, apps, details = against.genuine(), {}, {}
    for path in sorted((LAB / "farm/results" / tag).glob("*.json")):
        here = json.loads(path.read_text())
        if here.get("trouble") and "log" not in here or path.stem not in mac: continue
        some = causes(mac[path.stem], here)
        if os.environ.get("SEEN"): some = {c: d for c, d in some.items() if not LOOKS.search(c)}
        apps[path.stem], details[path.stem] = set(some), some
    sizes = sorted(len(c) for c in apps.values())
    print(f"{tag}: {len(apps)} apps on both sides; {sum(not c for c in apps.values())} have no known difference; {sizes[len(sizes) // 2]} causes in the middle case, {sizes[-1]} at most; {len(set().union(*apps.values()))} different causes")
    before = frozenset()
    for some, n in best(apps, int(most)):
        print(f"{n:4} apps whole with {len(some):2} repairs: + " + "; ".join(sorted(some - before)))
        before = some
    print("\nnearest to whole:")
    for a in sorted(apps, key=lambda a: (len(apps[a]), a))[:int(os.environ.get("SHOW") or 25)]:
        print(f"  {a} ({len(apps[a])}): " + "; ".join(f"{c} [{str(d[0])[:70]}]" for c, d in details[a].items()))


if __name__ == "__main__": main(*(sys.argv[1:] or sys.exit(__doc__)))
