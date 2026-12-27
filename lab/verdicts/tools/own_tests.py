#!/usr/bin/env python3
"""own_tests.py build TREE BIN [WORD...]        Darling's own test programs of TREE (foundation, corefoundation and what WORD names below src/external or tests/src) compiled once, for all candidates
own_tests.py run BIN OUT.tsv [TIMES]            each program in the Darling of PREFIX and RT_LAY, TIMES times (default 1): name, code of each run, last words
own_tests.py diff BEFORE.tsv AFTER.tsv          what changed; a program whose runs don't agree with each other is called unsteady and never counts as a verdict"""
import os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
guest = Path(__file__).resolve().parents[2] / "runtime/guest.sh"
def rows(p): return {l.split("\t")[0]: l.rstrip("\n").split("\t") for l in open(p, encoding="utf-8")}
def build(tree, out, *words):
    tree, out = Path(tree), Path(out); out.mkdir(parents=True, exist_ok=True); jobs = []
    for place in words or ["foundation", "corefoundation"]:
        for f in sorted((tree / "src/external" / place / "tests").glob("*.[mc]")): jobs.append((f, out / f"{place}--{f.stem}"))
    def one(j):
        if j[1].exists() and j[1].stat().st_mtime > j[0].stat().st_mtime: return True
        r = subprocess.run(["bash", guest, "build", *map(str, j)], env={**os.environ, "RECIPE": "1", "SRC": str(tree)}, capture_output=True, text=True, errors="replace")
        if r.returncode: print("doesn't build:", j[1].name, " | ".join(l for l in r.stderr.splitlines() if "error" in l)[:160])
        return not r.returncode
    with ThreadPoolExecutor(4) as pool: done = list(pool.map(one, jobs))
    print(sum(done), "of", len(done), "programs")
def run(bins, out, times=1):
    env = {**os.environ, "TIME": os.environ.get("TIME", "40")}
    def one(f):
        codes, said = [], ""
        for _ in range(int(times)):
            with tempfile.TemporaryFile() as o:  # no pipe: what a test leaves running would hold it open for ever
                r = subprocess.run(["bash", guest, "run", str(f)], env=env, stdin=subprocess.DEVNULL, stdout=o, stderr=subprocess.STDOUT); o.seek(0); text = o.read(200000)
            codes.append(str(r.returncode)); lines = [l for l in text.decode("utf-8", "replace").replace("\t", " ").splitlines() if l.strip()]; bad = [l for l in lines if "FAIL" in l]; said = " | ".join((bad or lines)[-3:])[:300]
        return f.name, ",".join(codes), said
    with ThreadPoolExecutor(int(os.environ.get("PARTS", "4"))) as pool: got = sorted(pool.map(one, [f for f in sorted(Path(bins).iterdir()) if os.access(f, os.X_OK) and "." not in f.name]))
    with open(out, "w", encoding="utf-8") as o: o.writelines("\t".join(g) + "\n" for g in got)
    from collections import Counter
    print(out, dict(Counter("unsteady" if len(set(g[1].split(","))) > 1 else {"0": "pass", "77": "skip", "124": "no end"}.get(g[1].split(",")[0], "fail") for g in got)))
def diff(a, b):
    a, b = rows(a), rows(b); word = lambda c: "unsteady" if len(set(c.split(","))) > 1 else {"0": "pass", "77": "skip"}.get(c.split(",")[0], "fail"); n = 0
    for k in sorted(a.keys() | b.keys()):
        x, y = (word(t[k][1]) if k in t else "absent" for t in (a, b))
        if x != y: n += 1; print(f"{x:8} -> {y:8} {k}  {(b.get(k) or a[k])[2][:200]}")
    print(n, "differ of", len(a.keys() | b.keys()))
{"build": build, "run": run, "diff": diff}[sys.argv[1]](*sys.argv[2:])
