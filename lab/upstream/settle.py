#!/usr/bin/env python3
"""settle.py FILE                        shows the places with conflict marks, numbered from 1, and what each side is called there
settle.py FILE SIDE|both N...          takes one side at these places (both: the first, then the second); without N at all of them
settle.py FILE again SIDE              for a file of a world that forward.py merged: merges it once more from scratch, and takes SIDE wherever both changed the same lines
SIDE is a name that the marks give. After forward.py: "ours" (this repository's Darling) and "theirs" (its authors' newest). In a package's branch the authors' side comes first
("HEAD" or "ours" to git) and our change second; there "first" and "second" say it plainly. "first" and "second" work everywhere."""
import os, re, subprocess, sys
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab"))
PLACE = re.compile(r"^<<<<<<<([^\n]*)\n(.*?)(?:^\|\|\|\|\|\|\|[^\n]*\n(.*?))?^=======\n(.*?)^>>>>>>>([^\n]*)\n", re.S | re.M)


def again(file, side):
    """worlds/NAME/src/F from our source, the source both started from, and theirs"""
    world, inside = re.fullmatch(r"(.*/worlds/[^/]+)/src/(.+)", str(file.resolve())).groups()
    base = max((LAB / "scratch/newsrc").glob("darling-source-*"), key=lambda p: p.lstat().st_mtime)
    r = subprocess.run(["git", "merge-file", "-p", {"ours": "--ours", "theirs": "--theirs", "both": "--union", "marks": "--diff3"}[side], "-L", "ours", "-L", "base", "-L", "theirs",
                        LAB / "src/darling-work" / inside, base / inside, Path(world) / "pure" / inside], capture_output=True)
    if r.returncode > 127:
        raise SystemExit(r.stderr.decode())
    file.write_bytes(r.stdout)
    print(f"{file.name}: merged again, {side} where both changed the same lines")


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    file = Path(sys.argv[1])
    if sys.argv[2:3] == ["again"]:
        return again(file, sys.argv[3])
    text = file.read_text("utf-8", "surrogateescape")
    if len(sys.argv) == 2:
        for i, m in enumerate(PLACE.finditer(text), 1):
            line = text.count("\n", 0, m.start()) + 1
            print(f"=== {i}, line {line}\n--- first ={m[1]}\n{m[2]}--- second ={m[5]}\n{m[4]}")
        return
    side, numbers = sys.argv[2], {int(n) for n in sys.argv[3:]}
    count = [0, 0]

    def one(m):
        count[0] += 1
        if numbers and count[0] not in numbers:
            return m[0]
        count[1] += 1
        sides = {"first": m[2], "second": m[4], "both": m[2] + m[4], m[5].strip(): m[4], m[1].strip(): m[2]}
        if side not in sides:
            raise SystemExit(f"no side is called {side} here: {m[1].strip()}, {m[5].strip()}")
        return sides[side]

    text = PLACE.sub(one, text)
    file.write_text(text, "utf-8", "surrogateescape")
    print(f"{file.name}: {count[1]} of {count[0]} places settled")


if __name__ == "__main__":
    main()
