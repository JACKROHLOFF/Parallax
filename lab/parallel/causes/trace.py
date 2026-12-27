#!/usr/bin/env python3
"""trace.py foundation|appkit: which sites each recorded call passes. CZ/GROUP.reach.npz: for each call the sorted numbers of its sites (one long list, with where each call's begins)."""
import os, shutil, sys, time
import numpy as np
from lab import *

if __name__ == "__main__":
    g = sys.argv[1]; lab = Lab(g).baseline(); d = FAST / f"trace-{g}"; shutil.rmtree(d, ignore_errors=True); d.mkdir(); t0 = time.time()
    ids = sorted(n for n in lab.steady if lab.cases[n].mac is not None); lab.play([(0, 0, "-", n) for n in ids], trace=str(d), limit=4)
    lists = [np.unique(np.fromfile(d / str(n), dtype=np.uint32)) if (d / str(n)).exists() else np.zeros(0, np.uint32) for n in ids]
    lists = [x[x > 0] for x in lists]; at = np.concatenate([[0], np.cumsum([len(x) for x in lists])]); np.savez(CZ / f"{g}.reach.npz", ids=np.array(ids), at=at, sites=np.concatenate(lists)); shutil.rmtree(d)
    print(f"{g}: {len(lab.right)} right, {len(lab.wrong)} wrong of {len(ids)} steady calls; {len(np.unique(np.concatenate(lists)))} sites passed, {at[-1] / len(ids):.0f} a call, {time.time() - t0:.0f} s")
