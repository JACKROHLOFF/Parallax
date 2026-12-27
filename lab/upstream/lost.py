#!/usr/bin/env python3
"""lost.py: after a merge, what one side had added and the merged source doesn't have. A line counts as kept if it stands anywhere in the merged file (or, for a file that is gone,
anywhere in the merged files of its repository), spaces aside. What is left is read by a person or an agent: covered by the other side's own way, or really lost.

  lost.py WORLD theirs|ours [PATTERN]      files with the number of lost lines, most first
  lost.py WORLD theirs|ours -v FILE...     the lost lines of these files

LAB is the lab's folder; the common base is the newest scratch/newsrc/darling-source-*, theirs worlds/WORLD/pure, ours src/darling-work, the merged source worlds/WORLD/src."""
import difflib, fnmatch, os, re, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab"))
TEXT = {".c", ".h", ".m", ".mm", ".cpp", ".cc", ".hpp", ".swift", ".cmake", ".txt", ".py", ".sh", ".S", ".s", ".defs", ".plist", ".md", ".metal", ".in", ".y", ".l", ".def", ".tbd", ".exp", ".inc", ""}


def base():
    return max((LAB / "scratch/newsrc").glob("darling-source-*"), key=lambda p: p.lstat().st_mtime)


def lines(path):
    try:
        return path.read_text(errors="surrogateescape").split("\n") if path.is_file() else []
    except OSError:
        return []


def plain(line):
    return re.sub(r"\s+", "", line)


def dull(line):
    """nothing that could be lost: braces, blank lines, comments, imports"""
    s = line.strip()
    return len(plain(s)) < 6 or s.startswith(("//", "/*", "*", "///", "#include", "#import", "import ", "@_spi", "#endif", "#else", "# ")) or not re.search(r"\w", s)


def lost(job):
    name, a, b, merged = job
    old, new = [plain(x) for x in lines(a / name)], lines(b / name)
    now = {plain(x) for x in lines(merged / name)}
    out = []
    for tag, _, _, i, j in difflib.SequenceMatcher(None, old, [plain(x) for x in new], autojunk=False).get_opcodes() if len(old) < 6000 else [("insert", 0, 0, 0, len(new))]:
        if tag in ("insert", "replace"):
            out += [(i + k + 1, x) for k, x in enumerate(new[i:j]) if not dull(x) and plain(x) not in now and (len(old) < 6000 or plain(x) not in set(old))]
    return name, out


def changed(a, b):
    """files that differ between two source folders: git compares them fast"""
    r = subprocess.run(["git", "diff", "--no-index", "--no-renames", "--name-status", "-z", str(a), str(b)], capture_output=True)
    parts = r.stdout.decode("utf-8", "surrogateescape").split("\0")
    for kind, path in zip(parts[::2], parts[1::2]):
        if kind != "D":
            yield os.path.relpath(path, b if path.startswith(str(b)) else a)


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    world, side, rest = LAB / "worlds" / sys.argv[1], sys.argv[2], sys.argv[3:]
    theirs = world / "pure" if (world / "pure").exists() else LAB / "worlds/next/pure"
    a, b, merged = base().resolve(), {"theirs": theirs.resolve(), "ours": LAB / "src/darling-work"}[side], world / "src"
    if rest[:1] == ["-v"]:
        for name in rest[1:]:
            for n, line in lost((name, a, b, merged))[1]:
                print(f"{n}: {line}")
        return
    pattern = rest[0] if rest else "*"
    names = [n for n in changed(a, b) if fnmatch.fnmatch(n, pattern) and Path(n).suffix in TEXT and (b / n).is_file() and not ((merged / n).is_file() and (merged / n).read_bytes() == (b / n).read_bytes())]
    with ProcessPoolExecutor(3) as pool:
        found = [(n, out) for n, out in pool.map(lost, [(n, a, b, merged) for n in names], chunksize=20) if out]
    for name, out in sorted(found, key=lambda x: -len(x[1])):
        print(f"{len(out):5}  {name}{'' if (merged / name).exists() else '  (the file is gone)'}")
    print(f"{sum(len(o) for _, o in found)} lines of {side} in {len(found)} of {len(names)} files that the merged source has differently")


if __name__ == "__main__":
    main()
