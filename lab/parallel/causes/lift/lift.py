#!/usr/bin/env python3
"""lift.py: which repair would lift the most apps to their next level (lab/SCALE.md)? An app is lifted only when nothing else holds it, so a cause counts by the apps in which it is the last obstacle, not by the apps in which it occurs.

  lift.py farm RESULT.txt...      real apps in a real Darling: the functions that don't do what they do on macOS (farm/functions.py), with the symptom that each fails by. The rung is level 4, "it answers".
  lift.py player FOLDER           recorded apps on Darling's code (player/play.py wrote FOLDER/APP.json): wrong answers and callbacks that never came. The rung is "plays its recording as on macOS", light test: no level by itself.
  lift.py compare OLD NEW         two player folders: what a set of repairs changed for each app, and whether the ranking of OLD had foretold it

Printed for each cause: touches (apps in which it occurs), alone (apps that it would lift by itself), share (each app counts 1 divided by the obstacles it has). Then a sequence that lifts apps soonest, against the order by touches."""
import collections, json, re, sys
from pathlib import Path


def farm(files):
    """app -> its symptoms. Only the symptoms that functions.py lists (at least 40 a run, by apps); an app with others too has '...' as one more obstacle, so that it is never called free by mistake."""
    out = {}
    for f in files:
        L = open(f).read().split("\n"); run = Path(f).stem; per = collections.defaultdict(set)
        for i, l in enumerate(L):
            if m := re.match(r"\s*(\d+) apps\s+(\d+) functions\s+(.*)", l):
                name = re.sub(r"\(.*?\)$", "", m[3]).strip(); name = re.sub(r"no such menu item: .*", "a menu item isn't there", re.sub(r"not there: (\w+ \w+).*", r"not there: \1", re.sub(r"is off: .*", "a menu item is off", name)))
                for a in L[i + 1].strip().split(";")[0].split(", "): per[a].add(name)
        for a, s in per.items(): out[f"{a}@{run}"] = s
    return out


FALLOUT = re.compile(r"^(length|count|copy|mutableCopy|description|hash|isEqual.*|class|init.*|alloc.*|retain|release|autorelease|objectAtIndex.*|objectForKey.*|valueForKey.*|substring.*|characterAtIndex:|allKeys|allValues|lastObject|firstObject|string|path|UTF8String|self|superclass)$")


def player(folder):
    """app -> its obstacles. Answers that only hand on what an earlier wrong answer brought (the length of a string that was wrong before) aren't obstacles of their own when something stands before them."""
    out = {}
    for f in sorted(Path(folder).glob("*.json")):
        d = json.loads(f.read_text())
        if d["asked"] < 200: continue
        s = {f"not called: {x[2]} in [{public(x[3], x)} {x[4]}]" for x in d["missing"]}; w = [f"wrong: {x[2][0]}[{x[1]} {x[2][1:]}]" for x in d["wrong"] if not FALLOUT.match(x[2][1:])]
        out[d["app"]] = s | set(w) | ({f"wrong: {x[2][0]}[{x[1]} {x[2][1:]}]" for x in d["wrong"]} if not w and not s else set())
    return out


def public(cls, x): return cls if re.match(r"^(NS|CA|UI|WK|AV|CI|MTK|SK|SCN|PDF|_NS)", cls) else "the app's class"


def table(apps, show=25):
    touch, alone, share = collections.defaultdict(set), collections.defaultdict(set), collections.Counter()
    for a, s in apps.items():
        for c in s:
            touch[c].add(a); share[c] += 1 / len(s)
            if len(s) == 1: alone[c].add(a)
    free = [a for a, s in apps.items() if not s]; print(f"{len(apps)} apps, {len(free)} free of obstacles, {sum(len(s) == 1 for s in apps.values())} with one, {sum(len(s) == 2 for s in apps.values())} with two, {sum(len(s) > 10 for s in apps.values())} with more than ten; {len(touch)} causes")
    print("touches  alone  share"); order = sorted(touch, key=lambda c: (-len(alone[c]), -share[c]))
    for c in order[:show]: print(f"{len(touch[c]):7}  {len(alone[c]):5}  {share[c]:5.1f}  {c[:110]}" + (f"   ({', '.join(sorted(alone[c])[:4])})" if alone[c] else ""))
    return touch, alone, share


def sequence(apps, steps=60):
    """Greedy: next the cause (or the pair, where that lifts more for each repair) after which the most apps are free; between equals the one that brings most apps nearer."""
    left = {a: set(s) for a, s in apps.items() if s}; done, curve = [], []; freed = 0
    while left and len(done) < steps:
        by = collections.Counter(); near = collections.Counter()
        for a, s in left.items():
            if len(s) <= 3: by[frozenset(s)] += 1
            for c in s: near[c] += 2.0 ** -len(s)
        best = None
        for k in by:
            n = sum(v for s, v in by.items() if s <= k); score = (n / len(k), sum(near[c] for c in k))
            if best is None or score > best[0]: best = score, k
        k = best[1] if best else {max(near, key=near.get)}
        for c in sorted(k): done.append(c)
        for a in [a for a, s in left.items() if s <= set(done)]: del left[a]; freed += 1
        for a in left: left[a] -= set(k)
        curve.append((len(done), freed))
    return done, curve


def by_order(apps, order): return [sum(1 for s in apps.values() if s and s <= set(order[:k])) for k in range(len(order) + 1)]


if __name__ == "__main__":
    how, *files = sys.argv[1:]
    if how == "compare":
        old, new = player(files[0]), player(files[1]); both = old.keys() & new.keys(); gone, came = collections.Counter(), collections.Counter()
        for a in both:
            for c in old[a] - new[a]: gone[c] += 1
            for c in new[a] - old[a]: came[c] += 1
        fixed = {c for c in gone if gone[c] >= .8 * sum(c in old[a] for a in both)}; foretold = {a for a in both if old[a] and old[a] <= fixed}; really = {a for a in both if old[a] and not new[a]}
        print(f"{len(both)} apps; obstacles for an app on average: {sum(len(old[a]) for a in both) / len(both):.1f} before, {sum(len(new[a]) for a in both) / len(both):.1f} after; {len(fixed)} causes gone, {len(came)} new")
        print(f"free: {sum(not old[a] for a in both)} before, {sum(not new[a] for a in both)} after; foretold by the causes that went: {len(foretold)} lifted, really {len(really)}, both {len(foretold & really)}")
        for c, n in gone.most_common(25): print(f"  gone in {n:3} of {sum(c in old[a] for a in both):3}  {c}")
        for c, n in came.most_common(12): print(f"  new in {n:3}  {c}")
        sys.exit()
    apps = farm(files) if how == "farm" else player(files[0]); touch, alone, share = table(apps); done, curve = sequence(apps); print("\nsequence that lifts soonest:"); freed = 0
    for (k, n), prev in zip(curve[:25], [(0, 0)] + curve):
        if n > prev[1] or k <= 5: print(f"  {k:3} repairs, {n:3} apps free: " + " + ".join(done[prev[0]:k])[:200])
    a, b = by_order(apps, sorted(touch, key=lambda c: -len(touch[c]))[:60]), by_order(apps, done); print("\nrepairs      " + "".join(f"{k:5}" for k in (5, 10, 20, 40, 60)) + "\nby touches   " + "".join(f"{a[min(k, len(a) - 1)]:5}" for k in (5, 10, 20, 40, 60)) + "\nby lift      " + "".join(f"{b[min(k, len(b) - 1)]:5}" for k in (5, 10, 20, 40, 60)))
