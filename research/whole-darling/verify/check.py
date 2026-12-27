"""Do the recorded runs still give the numbers that the pages name? Ends with 1 if not."""

import csv
import sys
from collections import Counter
from pathlib import Path

EVIDENCE = Path(__file__).resolve().parent.parent / "evidence/darling"
wrong = 0


def rows(name):
    with open(EVIDENCE / name, newline="") as file:
        return list(csv.DictReader(file, delimiter="\t"))


def check(what, is_, should):
    global wrong
    wrong += is_ != should
    print(f"{'ok   ' if is_ == should else 'WRONG'} {what}: {is_}" + ("" if is_ == should else f", the pages say {should}"))


runs = Counter((row["variant"], row["number"], row["arch"], row["exit"] == "0") for row in rows("results.tsv"))
for number, arches in {"1": ("x86_64", "i386"), "3": ("x86_64", "i386"), "4": ("x86_64",), "5": ("x86_64",), "7": ("x86_64",), "9": ("x86_64",)}.items():
    for arch in arches:
        sides = [(runs[side, number, arch, True], runs[side, number, arch, False]) for side in ("without", f"with-{number}", "with-all")]
        check(f"number {number}, {arch}: (passed, failed) without, with it, with all", sides, [(0, 5), (5, 0), (5, 0)])
check("number 2, i386, passed without, with it, with all", [runs[side, "2", "i386", True] for side in ("without", "with-2", "with-all")], [0, 0, 0])

exits = Counter((row["program"], row["variant"], row["exit"]) for row in rows("repeats.tsv"))
check("number 2, x86_64, 40 repeats: crashes with it, with all", [exits["thread-exit-resources", side, "139"] for side in ("with-2", "with-all")], [3, 5])
sides = ("without", "with-1", "with-2", "with-3", "with-all")
check("fork-stress, 60 repeats: failures " + ", ".join(sides), [60 - exits["fork-stress", side, "0"] for side in sides], [10, 12, 9, 7, 10])

ends = {}
for row in rows("regression.tsv"):
    ends.setdefault(row["test"], {}).setdefault(row["variant"], []).append(row["exit"])
check("Darling's kernel tests that ran", len(ends), 147)
check("tests that didn't end the same way in every run", sorted(name for name, by in ends.items() if by["without"] != by["with-all"]), ["first-wait-during-fork", "fork-stress", "posix-spawn-binpref"])
sys.exit(bool(wrong))
