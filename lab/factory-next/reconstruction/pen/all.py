#!/usr/bin/env python3
"""all.py TAG FOLDER [APP...]: pen.py explore for many apps side by side (JOBS, 4), results as LAB/farm/results/TAG/APP.json for farm/functions.py. FOLDER holds APP/Some.app (tools/fetch.py)."""
import concurrent.futures, json, os, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE)]
import pen

if __name__ == "__main__":
    tag, folder, names = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]; names = names or sorted(p.name for p in folder.iterdir()); to = Path(os.environ["LAB"], "farm/results", tag); to.mkdir(parents=True, exist_ok=True); began = time.monotonic(); ready = {}; rides = pen.rides()
    for n in names:  # one after the other: they compile libraries of Darling's that others need too
        try: ready[n] = pen.lay(next((folder / n).glob("*.app")).resolve(), rides)
        except (StopIteration, RuntimeError) as e: print(f"{n:24} not laid: {str(e).strip().splitlines()[-1][:200] if str(e) else 'no app'}", flush=True)
    print(f"{len(ready)} apps laid after {time.monotonic() - began:.0f} s", flush=True)
    def one(n):
        try: return n, pen.look(ready[n]["app"], to / f"{n}.json", n)
        except Exception as e: return n, repr(e)
    with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("JOBS", "4"))) as pool:
        for n, d in pool.map(one, ready):
            if isinstance(d, str): print(f"{n:24} {d[:200]}", flush=True); continue
            e = d["use"]["explored"]; print(f"{n:24} {d['seconds']:5.0f} s  windows {len(d['windows'])}  functions {len(e['functions']):3}  starts {e['starts']}  code {d['code']}  {e.get('end')}  ended by {[x[-70:] for x in e['ended by']]}", flush=True)
    print(f"all after {time.monotonic() - began:.0f} s")
