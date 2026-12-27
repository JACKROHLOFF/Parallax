#!/usr/bin/env python3
"""keep.py NAME [FOLDER...]: saves what was changed in Darling's source since the last time as one patch with its tests, factory/source/NN-NAME.patch, and remembers the new state. In the lab.

    keep.py state                  the last state that is saved in this repository (unfinished/ and factory/source on top of it) as a source tree: scratch/kept
    keep.py NAME [FOLDER...]       what differs from it, in these folders of the source only (default: all), as the next patch; then "state" is one further
    keep.py differs                only the names of the files that differ

The patches apply in the order of their numbers on the source that unfinished/ gives (cloud/apply.py). Above each stands what it does and what proves it: written by hand, kept when the patch is made anew."""
import os, re, shutil, subprocess, sys
from pathlib import Path

LAB, D = Path(os.environ.get("LAB", "/srv/lab")), Path(__file__).resolve().parents[1]
WORK, KEPT, PLACE = (LAB / "src/darling-work").resolve(), LAB / "scratch/kept", D / "factory/source"
sys.dont_write_bytecode = True


def state():
    """The saved source, made anew only when what it is made of has changed"""
    folder = max((D / "unfinished").glob("rebase-*"), key=lambda p: (p / "patches/modules.json").stat().st_mtime)
    of = subprocess.run("cat $(find . -type f | sort) | sha256sum", shell=True, cwd=folder / "patches", capture_output=True, text=True).stdout + "".join(p.name + str(p.stat().st_size) for p in sorted(PLACE.glob("*.patch")))
    if (KEPT / ".of").exists() and (KEPT / ".of").read_text() == of: return
    base = (LAB / f"scratch/newsrc/darling-source-{folder.name.removeprefix('rebase-')}").resolve()
    shutil.rmtree(KEPT, ignore_errors=True)
    subprocess.run(["cp", "-r", "--reflink=auto", "--no-preserve=mode,ownership", f"{base}/.", str(KEPT)], check=True)
    if subprocess.run([sys.executable, str(D / "cloud/apply.py"), str(folder), str(KEPT)], stdout=subprocess.DEVNULL).returncode: sys.exit(f"the patches in {folder} don't apply")
    for p in sorted(PLACE.glob("*.patch")):
        r = subprocess.run(["patch", "-p1", "-s", "-f", "-i", str(p)], cwd=KEPT, capture_output=True, text=True)
        if r.returncode: sys.exit(f"{p.name} doesn't apply any more: {r.stdout[-600:]}")
    (KEPT / ".of").write_text(of)


def differs(folders):
    """The files that are not the same, without what only this computer needs (paths in the first line of a script), and SwiftUI's source, which has a history of its own"""
    out = []
    for f in folders or ["."]:
        if (KEPT / f).exists() != (WORK / f).exists(): out.append(f); continue  # named itself, and only one of the two has it: diff would only complain
        said = subprocess.run(["diff", "-rq", "--no-dereference", *(x for n in (".git", "__pycache__", "*.orig", "*.rej", "*.theirs", ".of", "OpenSwiftUI") for x in ("-x", n)), str(KEPT / f), str(WORK / f)], capture_output=True, text=True, errors="replace").stdout
        for l in said.splitlines():
            if m := re.match(r"Files '?(.+?)'? and '?(.+?)'? differ$", l):
                a, b = Path(m[1]), Path(m[2])
                x, y = a.read_bytes(), b.read_bytes()
                if x[:2] == y[:2] == b"#!" and x.split(b"\n", 1)[1:] == y.split(b"\n", 1)[1:]: continue
                out.append(str(b.resolve().relative_to(WORK)))
            elif m := re.match(r"Only in '?(.+?)'?: '?(.+?)'?$", l):
                p = Path(m[1]) / m[2]
                root = WORK if p.is_relative_to(WORK) else KEPT
                out += [str(q.relative_to(root)) for q in ([p] if not p.is_dir() else p.rglob("*")) if not q.is_dir()]
    return sorted(set(out))


def main(what="", *folders):
    if not what: sys.exit(__doc__)
    PLACE.mkdir(exist_ok=True)
    state()
    if what == "state": return
    files = differs(folders)
    if what == "differs": print(*files, sep="\n"); return
    if not files: sys.exit("nothing has changed")
    old = next(iter(sorted(PLACE.glob(f"[0-9][0-9]-{what}.patch"))), None)
    if old: sys.exit(f"{old.name} is there already: another name, or take it away first")
    n = 1 + max([int(p.name[:2]) for p in PLACE.glob("[0-9][0-9]-*.patch")], default=0)
    out = []
    for f in files:
        a, b = KEPT / f, WORK / f
        r = subprocess.run(["diff", "-u", "--label", f"a/{f}" if a.exists() else "/dev/null", "--label", f"b/{f}" if b.exists() else "/dev/null", str(a) if a.exists() else "/dev/null", str(b) if b.exists() else "/dev/null"], capture_output=True)
        if b"Binary files" in r.stdout[:40]: print("left out, not a text:", f); continue
        out.append(r.stdout)
    to = PLACE / f"{n:02}-{what}.patch"
    to.write_bytes(b"\n" + b"".join(out))
    state()
    left = differs(folders)
    print(f"{to.name}: {len(out)} files, {to.stat().st_size // 1024} KB" + (f"; still different: {left[:5]}" if left else "; applied to the saved source it gives the lab's"))


if __name__ == "__main__": main(*sys.argv[1:])
