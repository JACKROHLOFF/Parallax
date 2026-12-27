#!/usr/bin/env python3
"""forward.py [NEW] [--write]: moves our Darling to a newer one of its authors (NEW: a commit of darlinghq/darling, without it their newest) in one go.

What they changed since our base is merged three ways, file by file, into src/darling-work; the same is done to a copy of the untouched source, which becomes the new
scratch/newsrc/darling-source-NEW that recut.py and cycle.py compare with. Darling's main tree and every module that it now points at in another version are followed.
Without --write it only says what would happen and which files both sides changed in the same lines. After --write: settle the files with conflict marks (they are listed, and in
scratch/forward-conflicts.txt), configure and build, test, then cut the patches anew (recut.py). LAB is the lab's folder."""
import json, os, re, shutil, subprocess, sys
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab"))
HERE, CLONES, TREE = Path(__file__).resolve().parent, LAB / "upstream-watch-git", LAB / "src/darling-work"
LEFT_OUT = re.search(r"left_out=\(([^)]*)\)", (HERE / "../../nixos/darling/get-source.sh").resolve().read_text())[1].split()


def git(repo, *a, check=True):
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, check=check).stdout


def clone(url):
    name = url.rstrip("/").split("/")[-1].removesuffix(".git")
    repo = CLONES / name
    if not repo.exists():
        full = url if "://" in url else f"https://github.com/darlinghq/{name}"
        subprocess.run(["git", "clone", "-q", "--bare", "--filter=blob:none", full, str(repo)], check=True)
    return repo


def modules(repo, rev):
    """{path: (commit, address)} of the modules that this version points at"""
    listed = {m[1]: m[0] for m in re.findall(r"\t(\S+)\0?", "")}
    text, urls = git(repo, "show", f"{rev}:.gitmodules", check=False), {}
    for block in text.split("[submodule ")[1:]:
        path, url = re.search(r"path\s*=\s*(\S+)", block), re.search(r"url\s*=\s*(\S+)", block)
        if path and url:
            urls[path[1]] = url[1]
    for line in git(repo, "ls-tree", "-r", rev).splitlines():
        mode, kind, commit, path = line.split(None, 3)
        if kind == "commit":
            listed[path] = (commit, urls.get(path, ""))
    return listed


def merge(repo, old, new, tree, write, *paths):
    git(repo, "diff", "--shortstat", "--no-renames", old, new, "--", *(paths or ["."]))  # fetches what is needed in one go
    r = subprocess.run([sys.executable, str(HERE.parent / "mac-suite/tools/newer_darling.py"), str(repo), old, new, str(tree), *(["--write"] if write else []), *paths], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"{repo.name}: {r.stderr[-800:]}")
    return r.stdout.strip().splitlines()


def lay(module, commit, to):
    """A module that is new to us, with the modules in it"""
    to.mkdir(parents=True, exist_ok=True)
    a = subprocess.Popen(["git", "-C", str(module), "archive", commit], stdout=subprocess.PIPE)
    subprocess.run(["tar", "-x", "-C", str(to)], stdin=a.stdout, check=True)
    for path, (inner, url) in modules(module, commit).items():
        repo = clone(url)
        if subprocess.run(["git", "-C", str(repo), "cat-file", "-e", inner], capture_output=True).returncode:
            subprocess.run(["git", "-C", str(repo), "fetch", "-q", "--filter=blob:none", "origin", inner], check=True)
        lay(repo, inner, to / path)


def follow(repo, old, new, tree, write, place="", said=None):
    said = [] if said is None else said
    for line in merge(repo, old, new, tree, write, *([] if place else [])):
        if not line.startswith("submodule"):
            said.append((place or ".", line))
    before, after = modules(repo, old), modules(repo, new)
    for path, (commit, url) in after.items():
        if path.split("/", 2)[-1] in LEFT_OUT and not place:
            continue
        was = before.get(path)
        if was and was[0] == commit:
            continue
        module = clone(url)
        for c in [commit] + ([was[0]] if was else []):
            if subprocess.run(["git", "-C", str(module), "cat-file", "-e", c], capture_output=True).returncode:
                subprocess.run(["git", "-C", str(module), "fetch", "-q", "--filter=blob:none", "origin", c], check=True)
        if was:
            follow(module, was[0], commit, tree / path, write, f"{place}/{path}".strip("/"), said)
        else:
            said.append((f"{place}/{path}".strip("/"), "a new module"))
            if write and not any((tree / path).glob("*")):
                lay(module, commit, tree / path)
    for path in before.keys() - after.keys():
        said.append((f"{place}/{path}".strip("/"), "a module that is gone now: delete it by hand"))
    return said


def main():
    write = "--write" in sys.argv
    words = [a for a in sys.argv[1:] if a != "--write"]
    repo = clone("darling")
    if not words:  # a named commit is there already, and the packages for upstream stand on refs/watch/main
        subprocess.run(["git", "-C", str(repo), "fetch", "-q", "origin", "+HEAD:refs/watch/main"], check=True)
    new = git(repo, "rev-parse", (words or ["refs/watch/main"])[0]).strip()
    source = max((LAB / "scratch/newsrc").glob("darling-source-*"), key=lambda p: p.lstat().st_mtime)
    old = git(repo, "rev-parse", source.name.removeprefix("darling-source-")).strip()
    print(f"from {old[:10]} ({git(repo, 'log', '-1', '--format=%cd', '--date=format:%d %b %H:%M', old).strip()}) to {new[:10]} ({git(repo, 'log', '-1', '--format=%cd', '--date=format:%d %b %H:%M', new).strip()}), "
          f"{git(repo, 'rev-list', '--count', f'{old}..{new}').strip()} commits")
    if old == new:
        return
    if write:
        fresh = source.parent / f"darling-source-{new[:10]}"
        if not fresh.exists():
            part = Path(f"{fresh}.part")
            shutil.rmtree(part, ignore_errors=True)
            subprocess.run(["cp", "-r", "--no-preserve=mode,ownership", f"{source.resolve()}/.", str(part)], check=True)
            subprocess.run(f"cd {source.resolve()} && find . -type f -perm -u+x -print0 | (cd {part} && xargs -0 chmod +x)", shell=True, check=True)
            odd = [s for s in follow(repo, old, new, part, True) if re.search(r"CHANGED BY US|BOTH|DELETED BY US|CONFLICT|conflict", s[1]) and "to settle" not in s[1]]
            if odd:
                raise SystemExit(f"the untouched source isn't the one of {old[:10]}: {odd[:5]}")
            for d in sorted((d for d, inside, files in os.walk(part) if not inside and not files), key=len, reverse=True):
                if not (source.resolve() / os.path.relpath(d, part)).is_dir() or any((source.resolve() / os.path.relpath(d, part)).iterdir()):
                    os.rmdir(d)  # emptied by the move
            part.rename(fresh)
    said = follow(repo, old, new, TREE, write)
    open_ones = [f"{place}/{line}" for place, line in said if re.match(r"(CHANGED|BOTH|DELETED|CONFLICT|conflict)", line)]
    for place, line in said:
        print(f"  {place}: {line}")
    (LAB / "scratch/forward-conflicts.txt").write_text("\n".join(open_ones) + "\n")
    print(f"{len(open_ones)} files to settle" + ("" if write else "; nothing was written"))


if __name__ == "__main__":
    main()
