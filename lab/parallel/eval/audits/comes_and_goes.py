#!/usr/bin/env python3
"""comes_and_goes.py [--times 24] NAME...: each test program many times on the frozen base: alone, with the computer busy, held to one processor, and on a shaken heap; what it said when it failed. Without a name: every test whose base runs differ, and those that lanes called unsteady."""
import argparse, collections, os, re, subprocess, sys, types
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); import gate
KNOWN = ["nsconnection-protocol-checker-root", "nsconnection-struct-arguments", "coregraphics-gstate-lifetime", "filemanager-directory-urls-memory", "quartzcore-display-link-will-fire-handler"]
p = argparse.ArgumentParser(); p.add_argument("names", nargs="*"); p.add_argument("--times", type=int, default=24); p.add_argument("--say", type=int, default=2); a = p.parse_args()
base = gate.Base(os.path.expanduser("~/gate-base")); o = types.SimpleNamespace(); run = gate.enter(base, o); os.environ.update(TREE=base.tree, WORK=base.work); gate.programs(base.work, ("foundation",)); place, slots = gate.Place(base, run), gate.Slot(base.at); tests = gate.Tests(base, place, slots); every = tests.names()
names = [n for n in every if any(x in n for x in a.names)] if a.names else sorted({n for (n, _), r in base.measured["tests"].items() if len(set(r)) > 1} | {n for n in every if any(k in n for k in KNOWN)})
gate.prepare_tests(tests, names); [tests.one(n, "today") for n in names]   # compiled once
real = gate.Place.command


def way(how):
    def command(self, view, program, *arguments):
        c, d = real(self, view, program, *arguments)
        if how == "one processor": c = ["taskset", "-c", "0", *c]
        if how == "shaken": k = c.index("sh", 5); c = c[:k + 1] + ["env", f"LD_PRELOAD={gate.shaker()}", "SHAKE=64"] + c[k + 1:]
        return c, d
    gate.Place.command = command


for n in names:
    print(f"\n{n}  base: {' '.join('/'.join(base.measured['tests'].get((n, x), ('-',))) for x in ('today', '2018'))}")
    for how in ("alone", "busy", "one processor", "shaken"):
        way(how); idle = [subprocess.Popen(["sh", "-c", "while :; do :; done"]) for _ in range(12 if how == "busy" else 0)]
        with ThreadPoolExecutor(1 if how == "alone" else 4) as pool: got = list(pool.map(lambda _: tests.one(n, "today"), range(a.times)))
        [x.kill() for x in idle]; c = collections.Counter(r for r, _ in got); said = collections.Counter(re.sub(r"\d{4}-\d\d-\d\d \S+|0x[0-9a-f]+|\[\d+:\w+\]", "", s).strip()[:230] for r, s in got if r != "ok"); print(f"   {how:14}", dict(c), *(f"\n       {k} x {s!r}" for s, k in said.most_common(a.say)), flush=True)
gate.leave(run)
