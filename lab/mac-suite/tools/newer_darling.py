#!/usr/bin/env python3
"""newer_darling.py REPO OLD NEW TREE [--write] [PATH...]: take what Darling's authors changed from OLD to NEW (commits of the clone REPO) into TREE,
a source tree that holds our own changes on top of OLD. Every file is merged three ways; without --write it only reports.
For a submodule, REPO is a clone of it and TREE its folder. PATH limits it to these folders; a leading ':!' leaves one out.
Files where both changed the same lines are written with conflict marks and listed; the end is a line with the counts."""
import os, stat, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path

args = [a for a in sys.argv[1:] if a != "--write"]
write = "--write" in sys.argv
repo, old, new, tree, paths = args[0], args[1], args[2], Path(args[3]), args[4:]


def git(*a):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, check=True).stdout


count = Counter()
moved = {}  # new place: old place, of files that they moved; what we changed in the old place is carried to the new one
for line in git("diff", "--name-status", "-M50%", "-l4000", "--diff-filter=R", old, new, "--", *(paths or ["."])).decode().splitlines():
    _, was, now = line.split("\t")
    moved[now] = was
for line in git("diff", "--raw", "--no-renames", "--no-abbrev", "-z", old, new, "--", *(paths or ["."])).split(b"\0:"):
    head, name = line.strip(b"\0").lstrip(b":").split(b"\0", 1)
    _, mode, before, after, what = head.decode().split(" ")
    name = name.decode()
    file = tree / name
    if mode == "160000" or before != "0" * 40 and git("cat-file", "-t", before).strip() == b"commit":
        print("submodule", name, after[:12])
        continue
    there = os.path.lexists(file)
    if what == "D":
        same = there and not file.is_symlink() and file.read_bytes() == git("cat-file", "blob", before)
        count["deleted"] += 1
        if name in moved.values():
            continue  # below, with its new place
        if there and not same and not file.is_symlink():
            print("CHANGED BY US, DELETED BY THEM", name)
            count["to settle"] += 1
        elif there and write:
            file.unlink()
        continue
    theirs = git("cat-file", "blob", after)
    if name in moved and not there and (tree / moved[name]).is_file() and not (tree / moved[name]).is_symlink():
        file, before = tree / moved[name], git("rev-parse", f"{old}:{moved[name]}").decode().strip()
        there, name = True, f"{name} (was {moved[name]})"
        count["moved"] += 1
    if mode == "120000" or not there or file.is_symlink():
        if there and before == "0" * 40 and (os.readlink(file).encode() if file.is_symlink() else file.read_bytes()) != theirs:
            print("BOTH ADDED", name)
            count["to settle"] += 1
            continue
        if not there and before != "0" * 40:
            print("DELETED BY US, CHANGED BY THEM", name)
            count["to settle"] += 1
            continue
        count["new"] += 1
        result = theirs
    else:
        ours = file.read_bytes()
        base = b"" if before == "0" * 40 else git("cat-file", "blob", before)
        if ours == theirs and file == tree / name:
            count["there already"] += 1
            continue
        if ours == base:
            count["taken"] += 1
            result = theirs
        else:
            with tempfile.TemporaryDirectory() as d:
                for n, data in ("ours", ours), ("base", base), ("theirs", theirs):
                    (Path(d) / n).write_bytes(data)
                r = subprocess.run(["git", "merge-file", "-p", "--diff3", "ours", "base", "theirs"], cwd=d, capture_output=True)
            if r.returncode > 127:
                print("NOT TEXT, BOTH CHANGED", name)
                count["to settle"] += 1
                continue
            result = r.stdout
            count["merged"] += 1
            if r.returncode:
                print("CONFLICT", r.returncode, name)
                count["to settle"] += 1
    if write:
        if name.endswith(")") and " (was " in name:
            was_there, file = file, tree / name.split(" (was ")[0]
            file.parent.mkdir(parents=True, exist_ok=True)
            os.replace(was_there, file)
        file.parent.mkdir(parents=True, exist_ok=True)
        if there:
            was = None if file.is_symlink() else stat.S_IMODE(file.stat().st_mode)
            file.unlink()
        if mode == "120000":
            os.symlink(result.decode(), file)
        else:
            file.write_bytes(result)
            file.chmod(0o755 if mode == "100755" else (was if there and was else 0o644))
print(", ".join(f"{k} {v}" for k, v in sorted(count.items())))
