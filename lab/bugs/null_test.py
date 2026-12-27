#!/usr/bin/env python3
"""null_test.py [TAG...] [--dev DARLING_DEV]: for which reason does farm/functions.py call a function "the same"?

The opponent of the benchmark. Needs LAB (farm/results/TAG/*.json) for runs; without a TAG only the parts about macOS's recordings. Seconds, nothing is run. Three questions:
  chance   macOS's function f is held against what ANOTHER function of the same app did, on macOS itself. A yardstick that says "same" there can't tell that function from its neighbour: Darling could do the wrong thing and count.
  empty    f is held against a Darling that does nothing. Must be 0.
  thin     by what a "same" is carried: how many facts, of which kinds; functions with one weak fact (something was ticked, a number of rows) say little.
  seen     what macOS's function did besides, that the yardstick notes but doesn't count (settings, undo, title, size, menus that go on and off)
With a TAG: the same for the functions that count as the same in that run, and those where Darling did much more than macOS."""
import collections, os, sys
from pathlib import Path
sys.dont_write_bytecode = True
args = sys.argv[1:]
dev = Path(args[args.index("--dev") + 1]) if "--dev" in args else Path(__file__).resolve().parent.parent
os.environ.setdefault("LAB", "/nonexistent")
tags = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--dev")]
sys.path[:0] = [str(dev / "farm")]
import functions as F, against
mac = against.genuine()  # leaves the blind lists shut

def judge(want, got):
    if not want: return "quiet"
    if any(x[0] == "window" and x not in want and x[1] == "an alert" for x in got): return "complains"
    part, lost = F.share(want, got)
    return "same" if part >= 0.8 and not any(k in F.ESSENTIAL for k, _ in lost) else "not"

usable = {}
for app, r in mac.items():
    titles, some = F.panels(r), []
    for f in F.functions(r):
        if f.get("held") or f.get("ended") is not None or F.inside(f, titles) or "_handleSegmentedControlClick" in F.name_of(f): continue
        want, more = F.facts(f)
        if want: some.append((F.name_of(f), f.get("how"), want, more))
    if some: usable[app] = some
total = sum(map(len, usable.values()))
print(f"macOS: {len(usable)} apps, {total} functions that do something, outside the system's panels")
print(f"empty: {sum(judge(w, set()) == 'same' for s in usable.values() for _, _, w, _ in s)} of {total} would count with a Darling that does nothing")

twins, pairs, hits = collections.Counter(), 0, 0; easy = {}
for app, some in usable.items():
    for i, (n, how, want, _) in enumerate(some):
        others = [judge(want, g) == "same" for j, (_, _, g, _) in enumerate(some) if j != i]
        if not others: continue
        pairs += len(others); hits += sum(others); easy[app, n, i] = sum(others) / len(others)
print(f"chance: {hits} of {pairs} pairs of different functions of one app count as the same ({100 * hits / pairs:.1f} %); per function on average {100 * sum(easy.values()) / len(easy):.1f} %; {sum(v > 0 for v in easy.values())} of {len(easy)} functions have at least one such neighbour, {sum(v >= .2 for v in easy.values())} have a fifth or more of the app")
sig = collections.defaultdict(list)
for app, some in usable.items():
    for i, (n, how, want, _) in enumerate(some):
        if easy.get((app, n, i), 0) >= .1: sig[" + ".join(sorted({k for k, _ in want}))].append((app, n, want))
print("   what functions with many such neighbours do:")
for k, s in sorted(sig.items(), key=lambda x: -len(x[1]))[:10]: print(f"   {len(s):4}  {k:30} e.g. {s[0][0]}: {s[0][1][:70]} -> {sorted(s[0][2])[:2]}")
kinds = collections.Counter(" + ".join(sorted({k for k, _ in w})) if len(w) < 3 else "three facts or more" for s in usable.values() for _, _, w, _ in s)
print("thin: what a function's facts are when it has one or two:"); [print(f"   {n:4}  {k}") for k, n in kinds.most_common(12)]
noted = collections.Counter(k for s in usable.values() for _, _, _, m in s for k in {x[0] for x in m})
turns = [m for s in usable.values() for _, _, w, m in s if {k for k, _ in w} <= {"value", "mark"}]
print(f"only the control itself turns: {len(turns)}; for {sum('setting' in {k for k, _ in m} for m in turns)} of these macOS also saved a setting, which isn't counted")
left = collections.Counter(k for a, r in mac.items() for f in F.functions(r) if not f.get("held") and not F.inside(f, F.panels(r)) and not F.facts(f)[0] for k in {x[0] for x in F.facts(f)[1]} & {"setting", "undo", "title"})
print("thrown out as quiet although macOS did something:", ", ".join(f"{k} {n}" for k, n in left.items()))
print("seen but not counted, functions with it:", ", ".join(f"{k} {n}" for k, n in noted.most_common(12)))

for tag in tags:
    _, lines, looked = F.table(tag, ()); does = [(a, l) for a, s in lines.items() for l in s if not l.get("panel") and l["verdict"] != "quiet on macOS"]
    same = [(a, l) for a, l in does if l["verdict"] == "same"]
    if not does: print(f"\n== {tag}: nothing was explored in it"); continue
    ours = {a: {f["name"]: F.facts(f) for f in F.functions(r)} for a, r in looked.items()}
    theirs = {a: {F.name_of(f): F.facts(f) for f in F.functions(mac[a])} for a in looked}
    eye = [x for x in same if x[1]["how"] == "eye"]; loose = [x for x in eye if not any(k == "shows" for k, _ in x[1]["mac"]) and not any(k == "outside" for k, _ in x[1]["mac"])]
    lucky, much, missed = [], [], collections.Counter()
    for a, l in same:
        if l["how"] == "eye": continue
        want = set(l["mac"]); rest = [g for n, (g, _) in ours[a].items() if n != l.get("ours") and g]
        if rest and (c := sum(judge(want, g) == "same" for g in rest) / len(rest)) >= .1: lucky.append((a, l, c))
        extra = [g for g in l["here"] if tuple(g) not in want and not any(F.like(tuple(g), w) for w in want)]
        if len(extra) >= max(3, len(want)): much.append((a, l, extra))
        for k in {x[0] for x in theirs[a].get(l["name"], (0, ()))[1]} - {x[0] for x in ours[a].get(l.get("ours"), (0, ()))[1]}: missed[k] += 1
    print(f"\n== {tag}: {len(same)} of {len(does)} the same. Of these {len(eye)} by eye, {len(loose)} of them because anything at all changed")
    print(f"   {len(lucky)} would also count against a tenth or more of the app's other functions here: " + "; ".join(f"{a}: {l['name'][:50]}" for a, l, _ in lucky[:6]))
    print(f"   {len(much)} where Darling did much besides what macOS did:"); [print(f"      {a}: {l['name'][:80]}: macOS {l['mac'][:2]}, besides here {e[:3]}"[:330]) for a, l, e in much[:10]]
    print("   noted on macOS, not here, and not counted against it: " + (", ".join(f"{k} {n}" for k, n in missed.most_common()) or "nothing"))
