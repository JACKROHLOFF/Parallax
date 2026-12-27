#!/usr/bin/env python3
"""adopt.py BEFORE [AFTER]: takes what another session saved into src/darling-work, three ways: BEFORE is the lab that our source was at, AFTER (default: this one) the newer one.
Both sources are made from their patches and SwiftUI bundles; only files in which they differ are touched, so the next build does only that. A file that we changed as well is merged
(git merge-file); what can't be merged is left alone, listed, and its newer version put beside it as FILE.theirs. Ends with 1 if there is any.
On a Mac:  git fetch; git archive OURS lab | tar x -C SHARE/before   (OURS: the commit that our source was last the same as), merge, sync, then this."""
import os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
LAB = Path(os.environ["LAB"]); D = Path(__file__).resolve().parent.parent
work = (LAB / "src/darling-work").resolve(); sources = "src/external/OpenSwiftUI/Sources"

def tree(dev, name):
    folder = max((dev / "unfinished").glob("rebase-*"), key=lambda p: (p / "patches/modules.json").stat().st_mtime)
    base = (LAB / f"scratch/newsrc/darling-source-{folder.name.removeprefix('rebase-')}").resolve(); to = LAB / "scratch" / name
    shutil.rmtree(to, ignore_errors=True); subprocess.run(["cp", "-r", "--reflink=auto", "--no-preserve=mode,ownership", f"{base}/.", str(to)], check=True)
    if subprocess.run([sys.executable, str(D / "cloud/apply.py"), str(folder), str(to)], stdout=subprocess.DEVNULL).returncode: sys.exit(f"the patches in {folder} don't apply")
    git = LAB / "upstream-watch/with-authors"; ref = f"refs/saved/{name}"
    subprocess.run(["git", "-C", str(git), "update-ref", "-d", ref]); subprocess.run(["git", "-C", str(git), "fetch", "-q", str(dev / "stack/bundles/OpenSwiftUI-with-authors.bundle"), f"with-authors:{ref}"], check=True)
    shutil.rmtree(to / sources); tar = subprocess.Popen(["git", "-C", str(git), "archive", ref, "Sources"], stdout=subprocess.PIPE)
    subprocess.run(["tar", "x", "-C", str(to / "src/external/OpenSwiftUI")], stdin=tar.stdout, check=True)
    return to

files = lambda top: {str(Path(at, f).relative_to(top)) for at, _, fs in os.walk(top) for f in fs}
read = lambda p: (b"link " + os.readlink(p).encode() if p.is_symlink() else p.read_bytes()) if p.is_symlink() or p.is_file() else None

def main():
    with ThreadPoolExecutor(2) as pool: old, new = pool.map(lambda a: tree(*a), [(Path(sys.argv[1]).resolve(), "adopt-before"), (Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else D, "adopt-after")])
    taken, merged, left = [], [], []
    for f in sorted(files(old) | files(new)):
        a, b = read(old / f), read(new / f)
        if a == b or ".git/" in f: continue
        at = work / f; mine = read(at)
        if mine == b or None not in (mine, b) and mine[:2] == b[:2] == b"#!" and mine.split(b"\n", 1)[1:] == b.split(b"\n", 1)[1:]: continue  # each machine writes its own paths into the first lines of scripts
        if mine == a:
            if b is None: at.unlink()
            else: at.parent.mkdir(parents=True, exist_ok=True); at.unlink(missing_ok=True); shutil.copy(new / f, at, follow_symlinks=False); os.utime(at, follow_symlinks=False)
            taken.append(f); continue
        if None not in (a, b, mine) and not (at.is_symlink() or b"\0" in a[:4096]):
            r = subprocess.run(["git", "merge-file", "-p", "-q", str(at), str(old / f), str(new / f)], capture_output=True)
            if r.returncode == 0: at.write_bytes(r.stdout); merged.append(f); continue
        if b is not None: Path(f"{at}.theirs").write_bytes(b)
        left.append(f)
    for f in taken: print("taken ", f)
    for f in merged: print("merged", f)
    for f in left: print("SETTLE", f)
    # our copy of SwiftUI's history goes on from theirs, if nothing of ours is in it yet
    git = LAB / "upstream-watch/with-authors"; ff = subprocess.run(["git", "-C", str(git), "merge", "--ff-only", "-q", "refs/saved/adopt-after"], capture_output=True, text=True)
    print("SwiftUI's history:", "at theirs" if ff.returncode == 0 else f"ours has changes of its own, merge refs/saved/adopt-after by hand ({ff.stderr.strip()[:200]})")
    print(f"{len(taken)} taken, {len(merged)} merged, {len(left)} to settle"); return bool(left)
sys.exit(main())
