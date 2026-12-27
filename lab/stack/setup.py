#!/usr/bin/env python3
"""setup.py [MODULE...]: one repository for each part of Darling that we change, with each of our patches as one commit
on branch `maclab` (at the pinned commit), ready to be replayed onto upstream's newest."""
import json, subprocess, sys
from pathlib import Path
LAB = Path(__file__).resolve().parent.parent
REPO = LAB / "src/work/desktop-config"
pins = json.loads((REPO / "nixos/darling-upstream.json").read_text())
SUPER = LAB / "upstream-watch/darling"
def git(d, *a, ok=False, inp=None):
    r = subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True, input=inp)
    if r.returncode and not ok: sys.exit(f"{d}: git {' '.join(a)}\n{r.stdout[-1500:]}{r.stderr[-1500:]}")
    return r.stdout.strip() if not ok else r
modules = {}
for p in pins["patches"]: modules.setdefault(p["module"], []).append(p)
want = sys.argv[1:] or list(modules)
mods = git(SUPER, "show", f"{pins['rev']}:.gitmodules")
urls = {}
for block in mods.split("[submodule ")[1:]:
    f = dict(l.strip().split(" = ") for l in block.splitlines()[1:] if " = " in l)
    urls[f["path"]] = f["url"].replace("../", "https://github.com/darlinghq/")
for m in want:
    name = "darling" if m == "." else Path(m).name
    d = LAB / "stack" / name
    base = git(SUPER, "rev-parse", pins["rev"]) if m == "." else git(SUPER, "ls-tree", pins["rev"], m).split()[2]
    if not d.exists():
        url = "https://github.com/darlinghq/darling" if m == "." else urls[m]
        subprocess.run(["git", "clone", "-q", "--no-checkout", "--filter=blob:none", url, str(d)], check=True)
        git(d, "config", "user.name", "lab"); git(d, "config", "user.email", "lab@localhost"); git(d, "config", "merge.conflictstyle", "diff3")
    if git(d, "rev-parse", "-q", "--verify", "maclab", ok=True).returncode == 0: print(name, "exists"); continue
    git(d, "checkout", "-q", "-b", "maclab", base)
    for p in modules[m]:
        f = REPO / "nixos/darling/patches" / p["file"]
        r = git(d, "apply", "--index", "--whitespace=nowarn", str(f), ok=True)
        if r.returncode: print(name, p["file"], "DOES NOT APPLY", r.stderr[:300]); continue
        git(d, "commit", "-q", "--allow-empty", "-m", f"{p['file'].removesuffix('.patch')}\n\n{p['why']}")
    print(name, base[:8], len(modules[m]), "patches")
