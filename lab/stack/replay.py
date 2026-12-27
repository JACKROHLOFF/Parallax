#!/usr/bin/env python3
"""replay.py MODULE NEWBASE: put branch `maclab` on NEWBASE as branch `next`, one patch at a time; print what became of each."""
import subprocess, sys
from pathlib import Path
BR = sys.argv[3] if len(sys.argv) > 3 else "next"
SRC = sys.argv[4] if len(sys.argv) > 4 else "maclab"
d = Path(__file__).resolve().parent / sys.argv[1]; new = sys.argv[2]
def git(*a): return subprocess.run(["git", "-C", str(d), "-c", "core.editor=true", *a], capture_output=True, text=True)
old = git("merge-base", SRC, new).stdout.strip()
git("checkout", "-q", "-B", BR, new)
counts = {}
for c in git("rev-list", "--reverse", f"{old}..{SRC}").stdout.split():
    name = git("log", "-1", "--format=%s", c).stdout.strip()
    r = git("cherry-pick", "--allow-empty", c)
    if r.returncode == 0:
        same = not git("diff", "HEAD~1", "HEAD", "--stat").stdout.strip()
        state = "ALREADY UPSTREAM" if same else "ok"
    else:
        files = git("diff", "--name-only", "--diff-filter=U").stdout.split()
        gone = [l for l in r.stdout.splitlines() if "deleted" in l]
        state = "EMPTY" if not files and not gone else "CONFLICT " + " ".join(files)
        git("cherry-pick", "--abort"); git("cherry-pick", "--quit"); git("reset", "-q", "--hard")
    counts[state.split()[0]] = counts.get(state.split()[0], 0) + 1
    if state != "ok": print(f"  {name}: {state}")
print(sys.argv[1], old[:8], "->", new[:8], counts)
