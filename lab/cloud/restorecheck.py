#!/usr/bin/env python3
"""restorecheck.py [FOLDER]: would a fresh machine get exactly the source that is in src/darling-work? Takes the untouched Darling, puts the saved patches (unfinished/rebase-*)
and the SwiftUI out of its saved bundle in, as new.sh does, and compares every file. Run it after advance.sh cut and before every push. Ends with 1 if anything is missing.
Not compared: the first lines of scripts and paths into /nix/store (each machine writes its own), and what only builds write (recut.py's list)."""
import importlib.util, os, re, shutil, subprocess, sys
from pathlib import Path
LAB = Path(os.environ["LAB"]); D = Path(__file__).resolve().parent.parent
folder = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else max((D / "unfinished").glob("rebase-*"), key=lambda p: (p / "patches/modules.json").stat().st_mtime)
rev = folder.name.removeprefix("rebase-"); base = (LAB / f"scratch/newsrc/darling-source-{rev}").resolve(); work = (LAB / "src/darling-work").resolve(); tree = LAB / "scratch/restore"
clean = lambda b: re.sub(rb"/nix/store/[^/\s\"']+(/bin)?/?", b"", re.sub(rb"\A#!.*\n", b"", b))
JUNK = re.compile(r"src/external/bootstrap_cmds/.*|src/external/swift/libswift\w+\.dylib|.*\.(orig|rej|pyc)|.*/__pycache__/.*|(.*/)?\.git(/.*)?")

shutil.rmtree(tree, ignore_errors=True); subprocess.run(["cp", "-r", "--no-preserve=mode,ownership", f"{base}/.", str(tree)], check=True)
bad = subprocess.run([sys.executable, str(D / "cloud/apply.py"), str(folder), str(tree)]).returncode
bundle = D / "stack/bundles/OpenSwiftUI-with-authors.bundle"; git = LAB / "upstream-watch/with-authors"; sources = "src/external/OpenSwiftUI/Sources"
subprocess.run(["git", "-C", str(git), "fetch", "-q", str(bundle), "with-authors:refs/saved/with-authors"], check=True) if subprocess.run(["git", "-C", str(git), "update-ref", "-d", "refs/saved/with-authors"]).returncode == 0 else sys.exit("git?")
shutil.rmtree(tree / sources)
tar = subprocess.Popen(["git", "-C", str(git), "archive", "refs/saved/with-authors", "Sources"], stdout=subprocess.PIPE)
subprocess.run(["tar", "x", "-C", str(tree / "src/external/OpenSwiftUI")], stdin=tar.stdout, check=True)

names = lambda top: {str(Path(at, f).relative_to(top)) for at, _, files in os.walk(top) for f in files}
a, b = names(tree), names(work); wrong = []
for f in sorted(a | b):
    if JUNK.fullmatch(f): continue
    x, y = tree / f, work / f
    if f not in a: wrong.append(("not saved", f)); continue
    if f not in b: wrong.append(("saved, but not in src/darling-work", f)); continue
    if x.is_symlink() or y.is_symlink():
        if clean(os.fsencode(os.path.realpath(x) if not x.is_symlink() else os.readlink(x))) != clean(os.fsencode(os.path.realpath(y) if not y.is_symlink() else os.readlink(y))): wrong.append(("another link", f))
    elif x.stat().st_size != y.stat().st_size or x.read_bytes() != y.read_bytes():
        if clean(x.read_bytes()) != clean(y.read_bytes()): wrong.append(("different", f))
for what, f in wrong: print(f"{what}: {f}")
print(f"{len(a)} files; {len(wrong)} differ from src/darling-work" + ("" if wrong or bad else ": a fresh machine gets the same source")); sys.exit(bool(wrong or bad))
