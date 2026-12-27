#!/usr/bin/env python3
"""planted.py: real damage in the running Darling, to see how much of it the judge notices, and how often it blames a Darling that nobody touched.

    planted.py damage VERSION N [SEED]   N methods drawn by lot from those that apps use there; each does nothing at all for a while (swap.m, "nothing"; no build needed) in up to 6 of the apps that use it. trial.settle judges it as it would
                                         a repair. Then all these apps run until there are TRUTH runs a side, and what was right in 9 of 10 runs without and in at most 1 of 10 with it was really lost: was it named?
    planted.py calm VERSION              the runs that are there of one Darling against each other, as if one half were a repair: every loss that is named is a false alarm
    planted.py report VERSION            what has come out so far

A method that does nothing any more and costs no app anything is no damage that people have; it is counted apart. Everything is kept in LAB/loop/planted/VERSION.tsv, so that the numbers grow with every night."""
import collections, hashlib, json, os, random, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE)]; sys.dont_write_bytecode = True
import evidence, foreman, trial

TRUTH = int(os.environ.get("TRUTH", "8")); AT = foreman.LAB / "loop/planted"
NEVER = ("alloc", "allocWithZone:", "init", "dealloc", "retain", "release", "autorelease", "class", "self", "isKindOfClass:", "respondsToSelector:", "load", "initialize", ".cxx_destruct")  # nothing at all lives without these: no repair breaks them unnoticed


class Swapped(trial.Bench):
    """The base as it is, and the same with one method emptied"""
    def __init__(self, plan): self.plan = plan
    def run(self, wanted, first): foreman.wait([((v, apps, n), {"first": 7}) if v != "bad" else ((self.base, apps, n), {"first": 7, "swap": self.plan}) for v, apps, n in wanted])
    def sides(self, v, apps):
        tags = foreman.tags(self.base) if v != "bad" else [f"{self.base}+{self.plan.name}-{i}" for i in range(1, 65)]
        return [some for t in tags if (foreman.RESULTS / t).exists() and (some := {a: evidence.facts(t, a) for a in apps if foreman.done(t, a)})]
    def say(self, *a): pass


def lot(version, seed):
    """The methods of the system that at least two apps use, in an order that nobody chose"""
    by = collections.defaultdict(set)
    for a in sorted({f.name.split(".used.xz")[0] for t in foreman.tags(version) if (foreman.RESULTS / t).exists() for f in (foreman.RESULTS / t).glob("*.used.xz")}):
        for m in trial.used(version, a) or (): by[m].add(a)
    good = [m for m, apps in by.items() if len(apps) > 1 and " " in m and m.split(" ", 1)[1] not in NEVER and not m[1:].startswith(("_TtC", "Witness"))]
    return sorted(good, key=lambda m: hashlib.sha256(f"{seed} {m}".encode()).hexdigest()), by


def damage(version, n, seed="1"):
    AT.mkdir(parents=True, exist_ok=True); order, by = lot(version, seed); done = {l.split("\t")[0] for l in (AT / f"{version}.tsv").read_text().split("\n")} if (AT / f"{version}.tsv").exists() else set()
    for m in [m for m in order if m not in done][:n]:
        sign, cls, sel = m[0], *m[1:].split(" ", 1); plan = AT / ("bad-" + hashlib.sha256(m.encode()).hexdigest()[:8]); plan.write_text(f"nothing\t{sign}[{cls} {sel}]\n"); b = Swapped(plan); b.base = version; began = time.time()
        apps = sorted(by[m], key=lambda a: hashlib.sha256(f"{seed} {m} {a}".encode()).hexdigest())[:6]; c = trial.settle("bad", version, apps, first=7, bench=b); named = {*c["worse"], *(x for x in c["open"] if c["doubt"][x] >= evidence.STAYS)}; word = evidence.whole(c)[0]; runs = c["rounds"][-1]["runs"]
        b.run([(version, apps, TRUTH), ("bad", apps, TRUTH)], 7); left, right = b.sides(version, apps), b.sides("bad", apps); lost = set()
        for a in apps:
            x, y = [r[a]["facts"] for r in left if a in r and "facts" in r[a] and "not measured" not in r[a]], [r[a]["facts"] for r in right if a in r and "facts" in r[a] and "not measured" not in r[a]]
            for f in {f for r in x for f in r}:
                if x and y and sum(r.get(f) == "same" for r in x) >= .9 * len(x) and sum(r.get(f) == "same" for r in y) <= .1 * len(y): lost.add((a, f))
        line = [m, word, str(runs), str(len(apps)), str(len(lost)), str(len(lost & named)), str(len({a for a, _ in lost})), str(len({a for a, _ in lost & named})), f"{time.time() - began:.0f}"]
        with (AT / f"{version}.tsv").open("a") as f: f.write("\t".join(line) + "\n")
        print("\t".join(line), flush=True)


def report(version):
    some = [l.split("\t") for l in (AT / f"{version}.tsv").read_text().splitlines()]; hurt = [l for l in some if int(l[4])]; calm = [l for l in some if not int(l[4])]
    print(f"{len(some)} methods emptied by lot. {len(hurt)} of them really cost an app something; the judge called {sum(l[1] == 'harmful' for l in hurt)} of these harmful, {sum(l[1] == 'open' for l in hurt)} open and {sum(l[1] == 'harmless' for l in hurt)} harmless (missed).")
    print(f"Of the {sum(int(l[4]) for l in hurt)} functions really lost it named {sum(int(l[5]) for l in hurt)}. In {len(calm)} methods nothing was lost for good: {dict(collections.Counter(l[1] for l in calm))}")


def calm(version):
    """Every way to take three runs for a repair and the rest for the base"""
    import itertools
    tags = [t for t in foreman.tags(version) if (foreman.RESULTS / t).exists()]; runs = {t: evidence.sample(t) for t in tags}; got = collections.Counter(); who = collections.Counter(); ways = list(itertools.combinations(tags, 3)); random.Random(1).shuffle(ways)
    for some in ways[:60]:
        c = evidence.compare([runs[t] for t in tags if t not in some], [runs[t] for t in some]); got[evidence.whole(c)[0]] += 1; who.update(c["worse"] + [x for x in c["open"] if c["doubt"][x] >= evidence.STAYS])
    print(f"{len(tags)} runs of {version}, three of them taken for a repair, {min(60, len(ways))} times: {dict(got)}"); [print(f"  {n} times  {a}: {f[:140]}") for (a, f), n in who.most_common(20)]


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["damage"] and len(a) in (3, 4): damage(a[1], int(a[2]), *a[3:])
    elif a[:1] == ["calm"] and len(a) == 2: calm(a[1])
    elif a[:1] == ["report"] and len(a) == 2: report(a[1])
    else: sys.exit(__doc__)
