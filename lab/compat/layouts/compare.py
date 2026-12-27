#!/usr/bin/env python3
"""compare.py [MACOS] [HERE]: where Swift types are laid out differently in Darling (macos.tsv and here.tsv of this folder, from layout.swift).

Frozen types first: an app has their layout compiled into itself, so a difference there makes it read and write the wrong bytes.
A type that isn't frozen is only told by its size and may differ: apps ask the library for it at run time."""
import sys
from pathlib import Path

FOLDER = Path(__file__).resolve().parent


def read(path):
    out = {}
    for line in Path(path).read_text().splitlines():
        name, *rest = line.split("\t")
        out[name] = rest
    return out


def main():
    mac = read(sys.argv[1] if len(sys.argv) > 1 else FOLDER / "macos.tsv")
    here = read(sys.argv[2] if len(sys.argv) > 2 else FOLDER / "here.tsv")
    same, frozen, other, unknown, lacks = 0, [], [], [], []
    for name, ours in here.items():
        theirs = mac.get(name)
        if theirs and len(theirs) != len(ours): theirs, ours = theirs[:4], ours[:4]  # one of them is from before the unused patterns were told
        if theirs is None or theirs[0] == "none":
            unknown.append(name)
        elif theirs == ours:
            same += 1
        elif ours[0] == "none":
            if name.startswith("="): lacks.append(name[1:])
        elif name.startswith("="):
            kind = "SIZE  " if theirs[:3] != ours[:3] else "OFFSET" if [f.split("@")[-1] for f in theirs[3].split()] != [f.split("@")[-1] for f in ours[3].split()] else "names "
            frozen.append((kind, name, theirs, ours))
        else:
            other.append(name)
    print(f"{same} types are laid out as on macOS; {len(frozen)} frozen ones are not; {len(other)} others have another size (harmless); macOS makes none of {len(unknown)} names; {len(lacks)} frozen ones are missing here")
    for kind, name, theirs, ours in sorted(frozen, key=lambda x: "SOn".index(x[0][0])):
        print(f"{kind} {name[1:]}\n    macOS {' '.join(theirs)}\n    here  {' '.join(ours)}")
    print("missing here:", " ".join(sorted(lacks)))


if __name__ == "__main__":
    main()
