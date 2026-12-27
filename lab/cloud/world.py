#!/usr/bin/env python3
"""world.py pure COMMIT TO     the untouched source of Darling at COMMIT (a commit or "newest"), made in a minute from the untouched source that we start from and the clones.
                             If TO is there already (with TO.commit), it is moved from its commit to COMMIT; copies that share files with it stay as they are
world.py forward WORLD COMMIT   moves an existing world on: its untouched source to COMMIT, and what changed into its other one (then: package.py lay)
world.py mirror FROM TO     makes the source folder TO the same as FROM. A file with the same content keeps its age, so that a build folder made for TO builds only what really differs.
What only a build writes stays (Swift's finished libraries). world.sh calls both. LAB is the lab's folder."""
import concurrent.futures, os, re, shutil, stat, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import forward  # noqa: E402

BUILT = re.compile(r"src/external/swift/libswift\w+\.dylib|src/external/bootstrap_cmds/.*|.*/__pycache__/.*")
ODD = re.compile(r"CHANGED BY US|BOTH|DELETED BY US|CONFLICT|conflict")


def pure(commit, to):
    repo = forward.clone("darling")
    subprocess.run(["git", "-C", str(repo), "fetch", "-q", "origin", "+HEAD:refs/watch/main"], check=True)
    new = forward.git(repo, "rev-parse", "refs/watch/main" if commit == "newest" else commit).strip()
    known = Path(f"{to}.commit")
    if to.is_dir() and known.is_file():
        old = forward.git(repo, "rev-parse", known.read_text().strip()).strip()
        return moved(repo, old, new, to)
    source = max((forward.LAB / "scratch/newsrc").glob("darling-source-*"), key=lambda p: p.lstat().st_mtime)
    old = forward.git(repo, "rev-parse", source.name.removeprefix("darling-source-")).strip()
    subprocess.run(["cp", "-r", "--no-preserve=mode,ownership", f"{source.resolve()}/.", str(to)], check=True)
    subprocess.run(f"cd {source.resolve()} && find . -type f -perm -u+x -print0 | (cd {to} && xargs -0 chmod +x)", shell=True, check=True)
    moved(repo, old, new, to)


def moved(repo, old, new, to):
    said = forward.follow(repo, old, new, to, True)
    odd = [s for s in said if ODD.search(s[1]) and "to settle" not in s[1]]
    if odd:
        raise SystemExit(f"the untouched source isn't the one of {old[:10]}: {odd[:5]}")
    for place, line in said:
        if line == "a new module" or "gone now" in line:
            print(f"  {place}: {line}")
    Path(f"{to}.commit").write_text(new + "\n")
    print(f"{new[:10]} of {forward.git(repo, 'log', '-1', '--format=%cd', '--date=format:%d %b %H:%M', new).strip()}, {forward.git(repo, 'rev-list', '--count', f'{old}..{new}').strip()} commits after {old[:10]}")


def inodes(root):
    found = {}
    for folder, inside, files in os.walk(root):
        for name in files + [d for d in inside if os.path.islink(os.path.join(folder, d))]:
            path = os.path.join(folder, name)
            found[os.path.relpath(path, root)] = os.lstat(path).st_ino
    return found


def forward_world(world, commit, before=None):
    """moves WORLD/pure to COMMIT and brings what changed into WORLD/src; the files of packages come with the next package.py lay"""
    untouched, src = world / "pure", world / "src"
    was = inodes(before or untouched)
    if not before:
        pure(commit, untouched)
    now, count = inodes(untouched), 0
    for f in sorted(now.keys() | was.keys()):
        if was.get(f) == now.get(f):
            continue
        a, b = untouched / f, src / f
        if f in now and b.is_file() and not a.is_symlink() and same(a, b):
            continue
        if b.is_symlink() or b.is_file():
            b.unlink()
        if f in now:
            b.parent.mkdir(parents=True, exist_ok=True)
            os.symlink(os.readlink(a), b) if a.is_symlink() else shutil.copyfile(a, b)
            if not a.is_symlink():
                b.chmod(0o755 if a.stat().st_mode & stat.S_IXUSR else 0o644)
        count += 1
    print(f"{count} files brought into {src}")


def listing(root):
    found = {}
    for folder, inside, files in os.walk(root):
        for name in files + [d for d in inside if os.path.islink(os.path.join(folder, d))]:
            path = os.path.join(folder, name)
            found[os.path.relpath(path, root)] = os.readlink(path) if os.path.islink(path) else None
    return found


def same(a, b):
    if os.path.getsize(a) != os.path.getsize(b) or (os.stat(a).st_mode ^ os.stat(b).st_mode) & stat.S_IXUSR:
        return False
    with open(a, "rb") as x, open(b, "rb") as y:
        while True:
            one, two = x.read(1 << 20), y.read(1 << 20)
            if one != two:
                return False
            if not one:
                return True


def mirror(source, to):
    wanted, there = listing(source), listing(to)
    more = [f for f in there.keys() - wanted.keys() if not BUILT.fullmatch(f)]
    for f in more:
        os.unlink(os.path.join(to, f))

    def one(f):
        a, b = os.path.join(source, f), os.path.join(to, f)
        if f in there and wanted[f] == there[f] and (wanted[f] is not None or same(a, b)):
            return 0
        if os.path.islink(b) or os.path.isfile(b):
            os.unlink(b)
        elif os.path.isdir(b):
            shutil.rmtree(b)
        os.makedirs(os.path.dirname(b), exist_ok=True)
        if wanted[f] is not None:
            os.symlink(wanted[f], b)
        else:
            shutil.copyfile(a, b)
            os.chmod(b, 0o755 if os.stat(a).st_mode & stat.S_IXUSR else 0o644)
        return 1

    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        changed = sum(pool.map(one, sorted(wanted), chunksize=200))
    for folder, inside, files in os.walk(to, topdown=False):
        if not os.listdir(folder) and not os.path.isdir(os.path.join(source, os.path.relpath(folder, to))):
            os.rmdir(folder)
    print(f"{len(wanted)} files, {changed} written, {len(more)} taken out")


if __name__ == "__main__":
    {"pure": lambda: pure(sys.argv[2], Path(sys.argv[3])),
     "forward": lambda: forward_world(Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]) if len(sys.argv) > 4 else None),
     "mirror": lambda: mirror(sys.argv[2], sys.argv[3])}[sys.argv[1]]()
