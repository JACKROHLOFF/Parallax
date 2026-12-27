#!/usr/bin/env python3
"""merge_saved.py [COMMIT] [--dry]: brings Darling source that another session saved (COMMIT, default FETCH_HEAD) into this lab's src/darling-work.
Two sessions work on one branch and each saves its source as patches. Git can't merge patches of patches; this merges the source they stand for: the files that any of these
patches touches are rebuilt as they were at the common ancestor and as they are in COMMIT, and the difference goes into src/darling-work, file by file, three ways.
Before: `git fetch origin BRANCH`, your own source cut and committed. After: resolve what it names (the markers are in the file), `git merge FETCH_HEAD` (for patches that
conflict take either side: `git checkout --ours`), build, test, `advance.sh cut`, commit the merge. SwiftUI, which has a history of its own, is merged in there."""
import io, lzma, os, re, shutil, subprocess, sys, tarfile
from pathlib import Path

LAB = Path(os.environ["LAB"]); D = Path(__file__).resolve().parent.parent; TOP = LAB / "scratch/merge"; WORK = (LAB / "src/darling-work").resolve()
dry = "--dry" in sys.argv; other = next((a for a in sys.argv[1:] if not a.startswith("--")), "FETCH_HEAD")
git = lambda *a, at=D, **k: subprocess.run(["git", "-C", str(at), *a], check=True, stdout=subprocess.PIPE, **k).stdout
root = Path(git("rev-parse", "--show-toplevel").decode().strip()); inside = D.resolve().relative_to(root.resolve()) if D.resolve().is_relative_to(root.resolve()) else Path("lab")
ancestor = git("merge-base", "HEAD", other).decode().strip(); other = git("rev-parse", other).decode().strip()


def saved(commit, name):
    """The folder unfinished/rebase-* and the SwiftUI bundle of a commit, and the files that its patches touch."""
    to = TOP / name; to.mkdir(parents=True)
    tarfile.open(fileobj=io.BytesIO(git("archive", commit, f"{inside}/unfinished", f"{inside}/stack/bundles", at=root))).extractall(to, filter="data")
    folder = max((to / inside / "unfinished").glob("rebase-*"), key=lambda p: p.name)
    import json
    touched = set()
    for patch, module in json.loads((folder / "patches/modules.json").read_text()).items():
        for path in re.findall(rb"^diff --git a/(\S+) b/", (folder / "patches" / patch).read_bytes(), re.M):
            touched.add(os.path.normpath(f"{module}/{path.decode()}"))
    support = folder / "swiftui-support.patch.xz"
    if support.exists():
        for path in re.findall(rb"^(?:---|\+\+\+) [^/\s]+/(\S+)", lzma.decompress(support.read_bytes()), re.M):
            touched.add(f"src/external/{path.decode()}")
    return folder, touched


shutil.rmtree(TOP, ignore_errors=True)
sides = {name: saved(commit, name) for name, commit in (("ancestor", ancestor), ("theirs", other))}
versions = {folder.name for folder, _ in sides.values()}
if len(versions) > 1:
    sys.exit(f"the two are patches for different Darlings ({', '.join(sorted(versions))}): move the older one first (advance.sh)")
untouched = (LAB / f"scratch/newsrc/darling-source-{versions.pop().removeprefix('rebase-')}").resolve()
every = sorted(sides["ancestor"][1] | sides["theirs"][1])
for name, (folder, _) in sides.items():
    tree = TOP / name / "tree"; tree.mkdir()
    for m in __import__("json").loads((folder / "patches/modules.json").read_text()).values(): (tree / m).mkdir(parents=True, exist_ok=True)
    for f in every:
        if (untouched / f).is_symlink() or (untouched / f).is_file():
            (tree / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy(untouched / f, tree / f, follow_symlinks=False)
    if subprocess.run([sys.executable, str(D / "cloud/apply.py"), str(folder), str(tree)]).returncode: sys.exit(f"the patches of {name} don't fit")

read = lambda p: os.fsencode(os.readlink(p)) if p.is_symlink() else p.read_bytes() if p.is_file() else None
taken, merged, conflicts = [], [], []
for f in every:
    base, theirs, mine = (read(at / f) for at in (TOP / "ancestor/tree", TOP / "theirs/tree", WORK))
    if base == theirs or mine == theirs: continue
    if mine == base:
        taken.append(f)
        if dry: continue
        (WORK / f).unlink(missing_ok=True)
        if theirs is not None:
            (WORK / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy(TOP / "theirs/tree" / f, WORK / f, follow_symlinks=False); os.utime(WORK / f, follow_symlinks=False)
        continue
    if mine is None or theirs is None or b"\0" in (mine + theirs)[:8000]:
        conflicts.append(f + " (deleted on one side, or not text: yours is kept, theirs is in scratch/merge/theirs/tree)"); continue
    parts = [TOP / f"part.{k}" for k in ("mine", "base", "theirs")]
    for p, text in zip(parts, (mine, base or b"", theirs)): p.write_bytes(text)
    r = subprocess.run(["git", "merge-file", "-p", "-L", "this lab", "-L", "ancestor", "-L", "the other session", *map(str, parts)], stdout=subprocess.PIPE)
    (conflicts if r.returncode else merged).append(f)
    if not dry: (WORK / f).write_bytes(r.stdout)

bundle = "stack/bundles/OpenSwiftUI-with-authors.bundle"; new = TOP / "theirs" / inside / bundle
if new.read_bytes() != (TOP / "ancestor" / inside / bundle).read_bytes():
    history = LAB / "upstream-watch/with-authors"; sources = WORK / "src/external/OpenSwiftUI/Sources"
    if not dry:
        subprocess.run(["bash", str(D / "cloud/swsave.sh"), "Before the other session's changes"], check=True)
        git("fetch", "-q", str(new), "with-authors:refs/other/with-authors", "--force", at=history)
        old = git("rev-parse", "HEAD", at=history).decode().strip()
        r = subprocess.run(["git", "-C", str(history), "-c", "user.name=lab", "-c", "user.email=lab@localhost", "merge", "-q", "--no-edit", "refs/other/with-authors"], capture_output=True, text=True)
        if r.returncode: conflicts.append(f"SwiftUI, in {history}: {r.stdout.strip()[:600]}")
        else:
            names = git("diff", "--name-only", old, "HEAD", "--", "Sources", at=history).decode().split("\n")
            for f in filter(None, names):
                to = sources / Path(f).relative_to("Sources"); to.unlink(missing_ok=True)
                if (history / f).is_file(): to.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(history / f, to)
                taken.append(f"src/external/OpenSwiftUI/{f}")
    else: print("SwiftUI was changed there too")
for what, files in (("taken over", taken), ("merged", merged), ("CONFLICT", conflicts)):
    for f in files: print(f"{what}: {f}")
print(f"{len(taken)} files taken over, {len(merged)} merged, {len(conflicts)} conflicts" + (" (nothing written)" if dry else "")); sys.exit(bool(conflicts))
