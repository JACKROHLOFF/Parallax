"""patches_apply.py [MODULE...]: do our patches apply to the pinned Darling, one after another in the order of darling-upstream.json, as the package build applies them?
Without a name: every part that a patch has. Uses the clones in stack/ (setup.py makes them); a copy of only the files that the patches touch is made and removed again."""
import json, os, re, shutil, subprocess, sys
from pathlib import Path
LAB = Path(os.environ["LAB"]); REPO = LAB / "src/work/desktop-config"; pins = json.loads((REPO / "nixos/darling-upstream.json").read_text()); SUPER = LAB / "upstream-watch/darling"
run = lambda *a, **k: subprocess.run(a, capture_output=True, text=True, **k)
modules = {}
for p in pins["patches"]: modules.setdefault(p["module"], []).append(p["file"])
bad = 0
for m, files in modules.items():
    if sys.argv[1:] and not any(m.endswith(w) for w in sys.argv[1:]): continue
    clone = LAB / "stack" / ("darling" if m == "." else Path(m).name)
    base = pins["rev"] if m == "." else run("git", "-C", str(SUPER), "ls-tree", pins["rev"], m).stdout.split()[2]
    texts = [(f, (REPO / "nixos/darling/patches" / f).read_text()) for f in files]
    touched = sorted({n for _, t in texts for n in re.findall(r"^--- a/(.+?)(?:\t.*)?$", t, re.M)})
    to = LAB / "scratch" / f"apply-{Path(m).name or 'darling'}"; shutil.rmtree(to, ignore_errors=True); to.mkdir()
    for n in touched:
        where, at, name = clone, base, n
        if (inner := re.match(r"deps/([^/]+)/(.+)", n)) and (link := run("git", "-C", str(clone), "ls-tree", base, f"deps/{inner[1]}").stdout.split())[1:2] == ["commit"]:
            where, at, name = LAB / "stack" / inner[1], link[2], inner[2]  # a part of its own inside this one
        got = subprocess.run(["git", "-C", str(where), "show", f"{at}:{name}"], capture_output=True) if where.exists() else None
        # a part without a clone: the lab's source from before the newest patches, which is the untouched one if none of the older ones is for this part
        old = LAB / "src/darling-patched" / m / n
        if got is None and old.exists(): (to / n).parent.mkdir(parents=True, exist_ok=True); shutil.copy(old, to / n)
        if got and got.returncode == 0: (to / n).parent.mkdir(parents=True, exist_ok=True); (to / n).write_bytes(got.stdout)
    failed = []
    for f, _ in texts:
        r = run("patch", "-p1", "--no-backup-if-mismatch", "-s", "-i", str(REPO / "nixos/darling/patches" / f), cwd=to)
        if r.returncode: failed.append(f"{f}: {r.stdout.strip()[:300]}")
    # what the patches make must be what the lab builds
    differs = [n for n in touched if (to / n).exists() and (LAB / "src/darling-work" / m / n).exists() and (to / n).read_bytes() != (LAB / "src/darling-work" / m / n).read_bytes()]
    print(f"{'ok  ' if not failed else 'FAIL'} {m}: {len(files)} patches, {len(touched)} files{'' if clone.exists() else " (no clone: against the lab's own copy)"}" + (f"; not as in the lab: {', '.join(differs[:12])}{' ...' if len(differs) > 12 else ''}" if differs else ""))
    for line in failed: print("     " + line)
    bad += bool(failed); shutil.rmtree(to)
sys.exit(bad != 0)
