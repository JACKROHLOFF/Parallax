"""How often does the fast lab give the same answer as a complete Darling? Counts the recordings beside it.

GROUP.lab.N.tsv.xz and GROUP.darling.N.tsv.xz: the number of a call and its answer, asked twice (N) on each side."""

import lzma
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Each side has its folders and its user somewhere else. Where they are is no answer of a method.
PLACES = [
    (re.compile(r"/srv/lab/same/work/(calls/)?root|/Volumes/SystemRoot"), ""),
    (re.compile(r"/Users/\w+"), "~"),
    (re.compile(r"[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}"), "UUID"),
]


def answers(path: Path) -> dict[str, str]:
    text = lzma.open(path).read().decode("utf-8", "replace")
    for pattern, word in PLACES:
        text = pattern.sub(word, text)
    return dict(line.split("\t", 1) for line in text.splitlines() if "\t" in line)


def count(group: str, folder: Path = HERE) -> tuple[int, int, int]:
    """The same, asked, and left out because the answer changes by itself on one side"""
    lab, darling = ([answers(folder / f"{group}.{side}.{n}.tsv.xz") for n in (1, 2)] for side in ("lab", "darling"))
    steady = [n for n in lab[0] if lab[0][n] == lab[1].get(n) and darling[0].get(n) == darling[1].get(n)]
    return sum(lab[0][n] == darling[0].get(n) for n in steady), len(steady), len(lab[0]) - len(steady)


if __name__ == "__main__":
    for group in sys.argv[1:] or ("foundation", "appkit"):
        same, asked, left = count(group)
        print(f"{group}: {same:,} of {asked:,} answers are the same ({100 * same / asked:.1f} %). {left} change by themselves and were left out")
