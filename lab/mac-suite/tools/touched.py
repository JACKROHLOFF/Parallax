#!/usr/bin/env python3
"""Which tests use which methods? From a run of all of Darling's own tests with the recorder riding along (suite/touched.c; TOUCHED=TAG alltests.py run TAG).

touched.py index TAG           turns the recordings of that run (cache/touched/TAG) into one index, scratch/touched.xz: the one that everything here uses until the next one is made
touched.py tests METHOD...     the tests that use one of these methods ("-NSCell stringValue"), or of those in a file (@FILE): the only ones that a change to them can break or mend. For LIST= of alltests.py
touched.py users METHOD...     how many tests use each

A method counts as used by a test when the runtime looked it up for it, so that a class that only asks whether it is there counts too. Not seen: C functions, constants, and what a test does after it has failed."""
import collections, json, lzma, os, sys
from pathlib import Path
LAB = Path(os.environ.get("LAB", "/srv/lab"))
INDEX = LAB / "scratch/touched.xz"


def read(f): return set(lzma.decompress(f.read_bytes()).decode("utf-8", "replace").split("\n")) - {""}


class Index:
    """tests: their names, users: {method: the numbers of the tests that use it}, passed: the numbers of those that passed in that run"""
    def __init__(self, f=INDEX):
        x = json.loads(lzma.decompress(f.read_bytes())) if f.exists() else {"tests": [], "passed": [], "users": {}}
        self.tests, self.passed, self.users = x["tests"], set(x["passed"]), x["users"]
    def of(self, methods): return sorted({self.tests[n] for m in methods for n in self.users.get(m, ())})
    def passing(self, method): return sum(n in self.passed for n in self.users.get(method, ()))


def index(tag):
    result = dict(l.split("\t")[:2] for l in (LAB / f"scratch/all-{tag}.tsv").read_text().splitlines())
    files = sorted((LAB / "cache/touched" / tag).glob("*.xz")) or sorted((LAB / "cache/touched" / tag.removeprefix("touched-")).glob("*.xz"))
    users = collections.defaultdict(list)
    for n, f in enumerate(files):
        for m in read(f): users[m].append(n)
    names = [f.name.removesuffix(".xz") for f in files]
    INDEX.write_bytes(lzma.compress(json.dumps({"tests": names, "passed": [n for n, t in enumerate(names) if result.get(t) == "ok"], "users": users}, separators=(",", ":")).encode(), preset=6))
    print(f"{len(names)} tests, {len(users)} methods, {INDEX.stat().st_size // 1024} KB")


if __name__ == "__main__":
    what, *rest = sys.argv[1:] or sys.exit(__doc__)
    if what == "index": index(rest[0]); sys.exit()
    names = [m for r in rest for m in ([l.strip() for l in open(r[1:]) if l.strip()] if r[0] == "@" else [r])]
    at = Index()
    if what == "tests": print("\n".join(t.rpartition("-")[0] for t in at.of(names)))
    elif what == "users":
        for m in names: print(len(at.users.get(m, ())), m)
    else: sys.exit(__doc__)
