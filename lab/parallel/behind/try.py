#!/usr/bin/env python3
"""try.py: the explorer goes on behind a step that can't be taken, tried on a small app in bare/ (no Darling, no Mac). First the whole app is explored, which gives the road; then with its three ways in broken: explore finds
nothing behind them, `behind` finds all of it. In env.sh's setting; WITNESS_O=witness.o compiled with the patch (check.sh does it)."""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path


def run(program, broken, road=None, then=False):
    folder = Path(tempfile.mkdtemp(prefix="behind-")); env = {**os.environ, "WITNESS": str(folder), "HOME": "/Users/bare", "SECONDS": "40", "RIDE": os.environ["WITNESS_O"], **({"BROKEN": "1"} if broken else {})}
    job = subprocess.Popen([sys.executable, str(Path(os.environ["B"]) / "app.py"), program], env=env, stdout=open(folder / "out", "w"), stderr=subprocess.STDOUT); n = 0

    def ask(what, seconds=10):
        nonlocal n; n += 1; (folder / f"{n}.new").write_text(what); (folder / f"{n}.new").rename(folder / f"{n}.ask"); end = time.monotonic() + seconds
        while time.monotonic() < end and job.poll() is None:
            if (folder / f"{n}.json").exists(): time.sleep(0.02); return json.loads((folder / f"{n}.json").read_text())
            time.sleep(0.05)

    def lines(file, seconds=30):
        end = time.monotonic() + seconds
        while time.monotonic() < end and job.poll() is None:
            if (folder / file).exists() and '{"end":' in (folder / file).read_text()[-300:]: break
            time.sleep(0.1)
        return [json.loads(l) for l in (folder / file).read_text().splitlines()] if (folder / file).exists() else []
    time.sleep(1.2); (folder / "e.json").write_text(json.dumps({"most": 60, "seconds": 20, **({"road": road} if road else {})})); ask("explore e.json"); out = lines("explored.jsonl"); more = []
    if then: ask("behind e.json"); more = lines("behind.jsonl")
    job.kill(); job.wait(); return out, more, (folder / "out").read_text()


did = lambda some: {l["name"]: [" ".join(map(str, d)) if isinstance(d, list) else d for d in l["did"]] for l in some if "did" in l}
program = sys.argv[1]; whole, _, said = run(program, False); road = [l["name"] for l in whole if "did" in l]
assert road, said[-2000:]
here, more, said = run(program, True, road, True); a, b, c = did(whole), did(here), did(more); lost = [n for n in a if n not in b and a[n]]
print(f"whole: {len(a)} functions; broken: {len(b)}; {len(lost)} that do something can't be reached; behind found {sum(n in c for n in lost)} of them"); wrong = 0
for n in lost:
    same = n in c and [x for x in c[n] if "by hand" not in x] == a[n]; wrong += not same; print(f"  {'the same' if same else 'other' if n in c else 'not there'}  {n}\n      {a[n]}\n      {c.get(n)}"[:900])
if os.environ.get("OUT"):  # as the farm would write it, for behind.py: REFERENCE=OUT/mac LAB=OUT/lab behind.py t
    for at, functions, behind in (("mac", whole, None), ("lab/farm/results/t", here, more)):
        folder = Path(os.environ["OUT"]) / at; folder.mkdir(parents=True, exist_ok=True); only = lambda some: [l for l in some if "did" in l]
        (folder / "fruit.json").write_text(json.dumps({"use": {"tree": {"windows": []}, "explored": {"functions": only(functions), "end": "all", "menus": next((l["menus"] for l in functions if "menus" in l), []), **({"behind": {"functions": only(behind), "end": "all"}} if behind else {})}}, "log": ""}))
sys.exit(wrong > 0)
