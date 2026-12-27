#!/usr/bin/env python3
"""verdict.py SCRATCH OLD NEW: judge.sh's last step. Reads what the runs of two builds left in SCRATCH and prints as Markdown what is better and what is worse.
A test counts as changed only if every run of the one passes and no run of the other does; what is not so clear is listed apart, without a claim."""
import json, re, sys
from pathlib import Path

folder, old, new = Path(sys.argv[1]), sys.argv[2], sys.argv[3]


def runs(name):
    """test: the results of its runs, first the whole one, then the repeated ones"""
    out = {}
    for group in "tmo":
        for tag in (f"{group}{name}", f"{group}{name}.1", f"{group}{name}.2"):
            f = folder / f"all-{tag}.tsv"
            for line in f.read_text(errors="replace").splitlines() if f.exists() else ():
                test, *got = line.split("\t")
                out.setdefault(test, []).append(got)
    return out


def tests():
    a, b = runs(old), runs(new)
    passes = lambda r: [x[0] == "ok" for x in r]
    both = [t for t in a if t in b]
    print(f"Darling's own tests: {len(both)} ran on both. {sum(a[t][0][0] == 'ok' for t in both)} passed before, {sum(b[t][0][0] == 'ok' for t in both)} pass now.\n")
    better = [t for t in both if not any(passes(a[t])) and all(passes(b[t]))]
    worse = [t for t in both if all(passes(a[t])) and not any(passes(b[t]))]
    unclear = [t for t in both if a[t][0][0] != b[t][0][0] and t not in better and t not in worse]
    fresh = [t for t in b if t not in a]
    words = lambda r: re.sub(r"\s+", " ", (r[-1] + ["", "", "", ""])[3])[:160].replace("|", "/")
    for title, some, side in ((f"Worse: {len(worse)}", worse, b), (f"Better: {len(better)}", better, a), (f"Now and then, on one side or both: {len(unclear)}", unclear, None), (f"Only there now: {len(fresh)}, {sum(b[t][0][0] == 'ok' for t in fresh)} pass", [t for t in fresh if b[t][0][0] != "ok"], b)):
        print(f"## {title}\n")
        for t in some:
            print(f"- `{t}`" + (f": {words(side[t])}" if side else f" ({''.join('.F'[not x] for x in passes(a[t]))} then {''.join('.F'[not x] for x in passes(b[t]))})"))
        print()
    return worse


def border():
    said = [folder / f"kernel-{n}.json" for n in (old, new)]
    if not all(f.exists() for f in said):
        return []
    a, b = ((lambda d: d if "wrong" in d else d["result"])(json.loads(f.read_text()))["wrong"] for f in said)
    print(f"## The border to the system: {len(a)} wrong answers before, {len(b)} now\n")
    for name in sorted(b.keys() - a.keys()):
        print(f"- new: `{name}` {b[name][:160]}")
    print()
    return sorted(b.keys() - a.keys())


def stress():
    said = [folder / f"stress-{n}.txt" for n in (old, new)]
    if not all(f.exists() for f in said):
        return []
    a, b = (dict(re.findall(r"^(\S+) +(\d+ of \d+) failed", f.read_text(), re.M)) for f in said)
    fails = lambda r, n: not r.get(n, "0").startswith("0")
    print(f"## Under stress: {sum(fails(a, n) for n in a)} of {len(a)} programs failed before, {sum(fails(b, n) for n in b)} now\n")
    for name in b:
        if fails(a, name) or fails(b, name):
            print(f"- `{name}`: {a.get(name, 'not asked')}, now {b[name]}")
    print()
    return [n for n in b if fails(b, n) and not fails(a, n)]


print(f"# {new}, compared with {old}\n")
bad = tests() + border() + stress()
print(f"**{len(bad)} things are worse.**" if bad else "**Nothing is worse.**")
sys.exit(1 if bad else 0)
