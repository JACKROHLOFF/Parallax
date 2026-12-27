#!/usr/bin/env python3
"""watch.py CLONES [OURS...] [--since REV]: what Darling's authors do in the files that we changed too.

CLONES   a folder for bare-bones clones of Darling and its submodules (made when missing, only the history is fetched).
OURS     patch files over Darling's whole source tree (unfinished work); the patches in nixos/darling-upstream.json are always looked at.
--since  Darling's commit that our source stands on (default: sourceRev in nixos/darling-upstream.json).

Reads only what is public, with git: the main branch, and every open pull request (refs/pull/N/merge exists while one is open and fits). Prints, for each repository:
merged commits since then that touch a file of ours, then open pull requests that do. A shared file is a hint, not proof: read the change before taking or dropping anything.
Run it before a larger piece of work and at every move to a newer Darling."""
import argparse, json, re, subprocess, sys
from collections import defaultdict
from pathlib import Path

here = Path(__file__).resolve().parent
options = argparse.ArgumentParser(); options.add_argument("clones", type=Path); options.add_argument("ours", type=Path, nargs="*"); options.add_argument("--since")
options.add_argument("--only", help="only repositories whose path in Darling matches this"); options = options.parse_args()
nixos = here / "../../../nixos"; manifest = json.loads((nixos / "darling-upstream.json").read_text()); since = options.since or manifest["sourceRev"]
def paths(patch): return set(re.findall(r"^diff --git a/.+? b/(.+)$", patch.read_text(errors="replace"), re.M))
ours = {(p["module"].strip("./") + "/" + f).lstrip("/") for p in manifest["patches"] for f in paths(nixos / "darling/patches" / p["file"])}
for patch in options.ours: ours |= paths(patch)
HOST = "https://github.com/darlinghq/"


def git(folder, *words, check=True, limit=300):
    done = subprocess.run(["git", "-C", str(folder), *words], capture_output=True, text=True, errors="replace", timeout=limit)
    if check and done.returncode:
        raise RuntimeError(f"git {' '.join(words[:3])} in {folder.name}: {done.stderr.strip()[-300:]}")
    return done.stdout


def clone(name):
    folder = options.clones / name
    if not folder.exists():
        subprocess.run(["git", "clone", "-q", "--bare", "--filter=blob:none", HOST + name, str(folder)], check=True, timeout=900)
    git(folder, "fetch", "-q", "--no-tags", "--prune", "origin", "+HEAD:refs/watch/main", "+refs/pull/*/merge:refs/watch/pull/*", check=False, limit=900)
    return folder


def look(where, name, old, new=None):
    """where: the folder in Darling's tree ('' for Darling itself); old, new: the pins"""
    mine = {p[len(where) + 1 if where else 0:] for p in ours if not where or p.startswith(where + "/")}
    if where == "":
        mine = {p for p in mine if not any(p.startswith(s + "/") for s in modules)}
    if not mine or options.only and not re.search(options.only, where or "darling"):
        return
    folder = clone(name); new = new or git(folder, "rev-parse", "refs/watch/main").strip()
    print(f"\n## {where or 'darling'} ({name}): {len(mine)} files of ours; pin {old[:10]} -> {new[:10]}")
    if git(folder, "cat-file", "-t", old, check=False).strip() != "commit":
        print("   our pin isn't in its history"); return
    commits = git(folder, "log", "--no-merges", "--name-only", "--format=%x00%h %cs %s", f"{old}..refs/watch/main").split("\0")[1:]
    touched = defaultdict(list)
    for entry in commits:
        head, *files = [l for l in entry.splitlines() if l]
        for f in set(files) & mine: touched[head].append(f)
    print(f"   merged since: {len(commits)} commits, {len(touched)} in files of ours")
    for head, files in touched.items(): print("   +", head[:110], "|", ", ".join(sorted(files)[:4]) + (f" and {len(files) - 4} more" if len(files) > 4 else ""))
    pulls = git(folder, "for-each-ref", "--format=%(refname:lstrip=3) %(objectname)", "refs/watch/pull").split("\n")
    rows = []
    for line in filter(None, pulls):
        number, commit = line.split()
        files = set(git(folder, "diff", "--name-only", commit + "^1", commit, check=False).split("\n")) & mine
        if files: rows.append((int(number), git(folder, "log", "-1", "--format=%cs %s", commit + "^2", check=False).strip(), sorted(files)))
    print(f"   open pull requests: {len([p for p in pulls if p])}, {len(rows)} in files of ours")
    for number, title, files in sorted(rows): print(f"   ? #{number} {title[:100]} | {', '.join(files[:4])}" + (f" and {len(files) - 4} more" if len(files) > 4 else ""))
    sys.stdout.flush()


main = clone("darling")
urls = dict(re.findall(r'path = (\S+)\s+url = \.\./(\S+?)(?:\.git)?\s', git(main, "show", "refs/watch/main:.gitmodules")))
def pins(rev): return {l.split("\t")[1]: l.split()[2] for l in git(main, "ls-tree", "-r", rev).splitlines() if l.startswith("160000")}
before, after = pins(since), pins("refs/watch/main"); modules = set(after)
print(f"Darling {since[:10]} -> {git(main, 'log', '-1', '--format=%h of %ci', 'refs/watch/main').strip()}")
look("", "darling", since)
for where, name in sorted(urls.items()):
    if where in before: look(where, name, before[where], after.get(where))
