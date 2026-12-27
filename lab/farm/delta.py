#!/usr/bin/env python3
"""delta.py: did Darling get better, or did the number only move? Reads the results of "farm.py run" and scores them as functions.py does.

    delta.py TAG                        one run: the share of functions that do the same, and how far that says anything about apps outside the run
    delta.py OLD NEW                    on the apps of both runs: what NEW gained and lost, function by function, and the interval of the difference
    delta.py OLD NEW --flaky A B        without the functions that came out differently in A and B, two runs of the same Darling: they say nothing about a change
    delta.py A B --noise                A and B are the same Darling: how often a function comes out differently by itself

The interval is 95 %, by drawing the apps again and again with repeats (functions of one app stand and fall together, so the app is what was sampled, not the function)."""
import collections, random, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
sys.dont_write_bytecode = True
import functions

DRAWS = 4000


def scored(tag):
    """(app, function, which of that name) -> does it do the same. Without the system's panels and what does nothing on macOS, as functions.py counts."""
    _, lines, _ = functions.table(tag, ())
    out = {}
    for app, some in lines.items():
        seen = collections.Counter()
        for l in some:
            if l.get("panel") or l["verdict"] == "quiet on macOS":
                continue
            seen[l["name"]] += 1
            out[app, l["name"], seen[l["name"]]] = l["verdict"] == "same"
    return out


def by_app(keys, *values):
    """app -> [functions, sum of the first values, sum of the second...]"""
    out = collections.defaultdict(lambda: [0] * (1 + len(values)))
    for k in keys:
        row = out[k[0]]
        row[0] += 1
        for i, v in enumerate(values, 1):
            row[i] += v.get(k, False)
    return list(out.values())


def interval(rows, measure):
    r = random.Random(1)
    drawn = sorted(measure(r.choices(rows, k=len(rows))) for _ in range(DRAWS))
    return drawn[int(DRAWS * 0.025)], drawn[int(DRAWS * 0.975)]


share = lambda rows: 100 * sum(x[1] for x in rows) / max(sum(x[0] for x in rows), 1)
change = lambda rows: 100 * sum(x[2] - x[1] for x in rows) / max(sum(x[0] for x in rows), 1)


def one(tag):
    s = scored(tag)
    rows = by_app(s, s)
    low, high = interval(rows, share)
    biggest = sum(sorted((x[0] for x in rows), reverse=True)[:5])
    print(f"{tag}: {sum(s.values())} of {len(s)} functions in {len(rows)} apps do the same: {share(rows):.1f} % (95 % interval {low:.1f} to {high:.1f}). "
          f"The average app: {sum(100 * x[1] / x[0] for x in rows) / max(len(rows), 1):.1f} %. The five largest apps hold {100 * biggest / max(len(s), 1):.0f} % of the functions.")


def two(old, new, leave=()):
    a, b = scored(old), scored(new)
    apps = {k[0] for k in a} & {k[0] for k in b}
    keys = sorted({k for k in (*a, *b) if k[0] in apps and k not in leave})
    rows = by_app(keys, a, b)
    gained, lost = [k for k in keys if b.get(k) and not a.get(k)], [k for k in keys if a.get(k) and not b.get(k)]
    low, high = interval(rows, change)
    print(f"{old} -> {new}, {len(apps)} apps in both, {len(keys)} functions" + (f" ({len(leave)} flaky left out)" if leave else "") + f": {change(rows):+.1f} points (95 % interval {low:+.1f} to {high:+.1f}); "
          f"{len(gained)} gained, {len(lost)} lost")
    for word, some in (("gained", gained), ("LOST", lost)):
        per = collections.Counter(k[0] for k in some)
        for app, n in per.most_common(25):
            print(f"  {word:6} {n:3} in {app:28} e.g. {next(k[1] for k in some if k[0] == app)[:100]}")


def differing(a, b):
    x, y = scored(a), scored(b)
    apps = {k[0] for k in x} & {k[0] for k in y}
    keys = {k for k in (*x, *y) if k[0] in apps}
    return {k for k in keys if x.get(k, False) != y.get(k, False)}, keys, apps


def main(args):
    if "--noise" in args:
        a, b = [x for x in args if x != "--noise"]
        odd, keys, apps = differing(a, b)
        per = collections.Counter(k[0] for k in odd)
        print(f"{a} and {b}, the same Darling, {len(apps)} apps: {len(odd)} of {len(keys)} functions came out differently ({100 * len(odd) / max(len(keys), 1):.1f} %), in {len(per)} apps")
        print("  " + ", ".join(f"{app} {n}" for app, n in per.most_common(20)))
        return
    leave = set()
    if "--flaky" in args:
        i = args.index("--flaky")
        leave = differing(args[i + 1], args[i + 2])[0]
        del args[i:i + 3]
    if len(args) == 1:
        one(args[0])
    elif len(args) == 2:
        two(*args, leave)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
