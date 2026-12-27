#!/usr/bin/env python3
"""why.py APP.app NAME FUNCTION: which of macOS's answers does the app need so that this function does here what it does on macOS? By experiment, in the fast lab: the app gets them all, then halves of them, until none can be left out.
The questions, their numbers and the plans are Agent 1's (factory-next/intelligence/experiment.py, seam/teach.h); here a run costs seconds, so the whole search of a function takes minutes. JOBS runs side by side (4). TAG: the full run that shows the way to the function."""
import collections, concurrent.futures, json, os, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parents[2]; sys.path[:0] = [str(HERE), str(DEV / "seam"), str(DEV / "farm"), str(DEV / "factory-next/intelligence")]
import border, experiment, functions, pen

IN = "/private/var/tmp/witness/"


class Case:
    def __init__(self, app, name, function, tag="bare-1"):
        self.name, self.function = name, function; self.mac = pen.reference(name); self.full = json.loads(Path(os.environ["LAB"], "farm/results", tag, name + ".json").read_text()); self.laid = pen.lay(Path(app).resolve(), pen.rides("seam"))
        self.lessons, table = experiment.lessons(experiment.recordings()[name]); self.asks = {n: (part, what, values, answers) for n, part, what, values, answers in table}
        lines = functions.compare(self.mac, self.full); self.line = next(l for l in lines if l["name"] == function or functions.name_of({"name": function}) == l["name"]); ours = self.line.get("ours") or function
        self.only = border.way_to(self.full, next((f["name"] for f in self.full["use"]["explored"]["functions"] if functions.name_of(f) == functions.name_of({"name": ours})), None)); self.runs = 0; self.seen = {}

    def run(self, some=None, force=True):
        """One run with these answers given: {(part, number)}, "all" or None. Returns (the function's line of functions.py, what differed: {(part, number)}, exceptions hidden)"""
        key = some if isinstance(some, (str, type(None))) else frozenset(some)
        if key in self.seen: return self.seen[key]
        by = collections.defaultdict(list)
        if isinstance(some, str): plan = "\1+\1\n*\1+\1\n"
        else:
            for part, n in some or (): by[part].append(n)
            plan = "".join(f"{part}\1-\1{' '.join(map(str, sorted(ns)))}\n" for part, ns in by.items())
        self.runs += 1; road = [f["name"] for f in self.mac["use"]["explored"]["functions"]]
        said, tree, logs, code = pen.explore(self.laid, road=road, only=self.only, still=12, limit=60, again=1, keep=["seam.txt"], give={"lessons.txt": self.lessons, "plan.txt": plan}, env={"SEAM": IN + "seam.txt", "SEAM_MOST": "20", "SEAM_TEACH": IN + "lessons.txt", "SEAM_PLAN": IN + "plan.txt"})
        here = {"use": {"explored": said, "tree": tree or {}}, "log": "\n".join(logs)}; line = next((l for l in functions.compare(self.mac, here) if l["name"] == self.line["name"]), {"verdict": "not reached"})
        differ, part, hidden = {}, "", 0
        for l in said.get("kept", {}).get("seam.txt", "").split("\n"):
            q = l.split("\t")
            if q[0] == "R": part = ""
            elif q[0] == "P" and len(q) > 2: part = experiment.short_part(q[2])
            elif q[0] == "n" and len(q) > 3: differ[part, int(q[2])] = differ.get((part, int(q[2])), 0) + 1
            elif q[0] == "x": hidden += 1
        self.seen[key] = line, differ, hidden; return self.seen[key]

    def share(self, line):
        """How much of what macOS shows comes here, 0 to 1"""
        return 1.0 if line["verdict"] in functions.GOOD else functions.share(set(map(tuple, line["mac"])), set(map(tuple, line["here"])))[0] if line.get("mac") else 0.0


def halves(case, some, good, jobs):
    """Zeller's ddmin, side by side: the smallest part of `some` that still makes the function good"""
    some, n = sorted(some), 2
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        while len(some) > 1:
            size = max(1, len(some) // n); parts = [some[i:i + size] for i in range(0, len(some), size)]; tries = parts + ([[x for x in some if x not in set(p)] for p in parts] if n > 2 else []); hit = None
            for t, r in zip(tries, pool.map(case.run, tries)):
                if good(r) and hit is None: hit = t
            print(f"  {len(some)} answers in {len(parts)} parts: {'down to ' + str(len(hit)) if hit else 'none alone'} ({case.runs} runs)", flush=True)
            if hit: n = 2 if len(hit) <= size else max(n - 1, 2); some = hit
            elif size == 1: break
            else: n = min(len(some), n * 2)
    return some


if __name__ == "__main__":
    began = time.monotonic(); case = Case(sys.argv[1], sys.argv[2], sys.argv[3], os.environ.get("TAG", "bare-1")); jobs = int(os.environ.get("JOBS", "4"))
    plain, differ, _ = case.run(None); print(f"without: {plain['verdict']} ({plain.get('cause')}); {len(differ)} questions answered otherwise than on macOS")
    given, _, hidden = case.run("all"); print(f"with all of macOS's answers: {given['verdict']} ({given.get('cause')}), {hidden} exceptions hidden; missing: {given.get('lost')}")
    if given["verdict"] in functions.GOOD and plain["verdict"] not in functions.GOOD:
        least = halves(case, list(differ), lambda r: r[0]["verdict"] in functions.GOOD, jobs)
    else:  # all at once does harm or not enough: each alone, then the best together
        base = case.share(plain); got = []
        with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
            for d, r in zip(differ, pool.map(lambda d: case.run([d]), differ)): got.append((case.share(r[0]) - base, d, r[0]["verdict"]))
        got.sort(key=lambda g: -g[0]); print(f"each alone, against {base:.2f}: {sum(g[0] > 0.005 for g in got)} help, {sum(g[0] < -0.005 for g in got)} harm"); least = []; best = base
        for gain, d, v in got[:8] + [g for g in got[-6:] if g[0] < 0]: print(f"  {gain:+.2f} {v:12} in '{d[0][-50:] or 'the start'}': {case.asks[d[1]][1]} ({case.asks[d[1]][2][:90]}) -> {case.asks[d[1]][3][:120]}")
        for gain, d, v in got:
            if gain <= 0.005: break
            now = case.share(case.run(least + [d])[0])
            if now > best + 0.005: best = now; least.append(d)
        print(f"together: {best:.2f}")
    print(f"the answers that matter, after {case.runs} runs and {time.monotonic() - began:.0f} s:")
    for part, n in least: print(f"  in '{part or 'the start'}': {case.asks[n][1]} ({case.asks[n][2][:150]}) -> {case.asks[n][3][:200]}")
