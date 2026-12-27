#!/usr/bin/env python3
"""reached.py VERSION [FLOOR]: does what the factory wrote reach the version (a folder of exp/parts)? For each module in written/ how many names (Swift, C and Objective-C) its library hands out, against how many it handed out when the source was
saved (recipe.json). A few seconds. Ends with 1 if a module has less than FLOOR percent (90) of them.

Why: until 26 December StoreKit had 618 of 2,031 names, AppIntents 3,059 of 6,719 and GroupActivities none of its 580, in every version, and nobody noticed: written.py only says so in a file, and a small type of Darling's
own had made a whole written one give way."""
import json, os, re, subprocess, sys, tarfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab")); PACKAGE = Path(os.path.realpath(LAB / "builds/all95-lab/darling")) / "opt/libexec/darling"
NM = LAB / "swift-compiler/usr/bin/llvm-nm"


def names(file, arch=True):
    return {l for l in subprocess.run([str(NM), *(["-arch", "x86_64"] if arch else []), "-gjU", str(file)], capture_output=True, text=True, errors="replace").stdout.split("\n") if l}


def handed(place, parts, seen=frozenset()):
    """What a program that names this library gets from it: its own names and those of the libraries that it hands on"""
    file = next((p / place[1:] for p in (parts, PACKAGE) if (p / place[1:]).exists()), None)
    if file is None or place in seen: return set()
    heads = subprocess.run([str(NM.with_name("llvm-objdump")), "--macho", "--arch=x86_64", "--private-headers", str(file)], capture_output=True, text=True, errors="replace").stdout
    on = re.findall(r"cmd LC_REEXPORT_DYLIB\n\s*cmdsize \d+\n\s*name (\S+)", heads); return names(file).union(*(handed(o, parts, seen | {place}) for o in on))


def one(archive, parts):
    with tarfile.open(archive) as t: r = json.load(t.extractfile("recipe.json"))
    m = r["module"]; homes = {h for h, _ in r["homes"]} | {f"/usr/lib/swift/libswift{m}.dylib", f"/System/Library/Frameworks/{m}.framework/Versions/A/{m}"}; have = set()
    for home in homes:  # some modules have two homes, and Darling may have put the names into the other one
        file = next((p / home[1:] for p in (parts, PACKAGE) if (p / home[1:]).exists()), None)
        if file: have |= names(file)
    # What the factory compiled last is the exact measure. A mere count was misleading: CloudKit's Objective-C half has enough names to hide that none of the Swift half's 1,084 was there (until 26 December).
    made = set()
    for o in (LAB / "factory" / m).glob("*Written*.x86_64.o"):
        for l in subprocess.run([str(NM), "-m", "--defined-only", str(o)], capture_output=True, text=True, errors="replace").stdout.split("\n"):
            if ") external " in l or ") weak external " in l: made.add(l.split()[-1])
    made = {n for n in made if n.startswith("_$s")}
    # Each home by itself: a program names one of them. The second home of CloudKit handed on nothing in t68 and the sum of both looked complete; 13 applications would have stopped (26 December)
    if made: return min(((f"{m} by {h}" if len(r["homes"]) > 1 else m, len(made & handed(h, parts)), len(made)) for h, _ in r["homes"]), key=lambda x: x[1], default=(m, len(made & have), len(made)))
    return m, len(have), (r.get("names") or [0])[0]


def main(version, floor=90):
    parts = LAB / "exp/parts" / version / "libexec/darling"
    with ThreadPoolExecutor(3) as pool: rows = list(pool.map(lambda a: one(a, parts), sorted((Path(__file__).parent / "written").glob("*.tar.xz"))))
    short = sorted((h / n, m, h, n) for m, h, n in rows if n and h < n * int(floor) / 100)
    print(f"{len(rows)} written modules, {len(short)} with less than {floor} % of their names in {version}")
    for share, m, h, n in short: print(f"  {m:32} {h:6} of {n:6}  {share:4.0%}")
    return len(short)


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    sys.exit(1 if main(*sys.argv[1:]) else 0)
