#!/usr/bin/env python3
"""nearly.py VERSION LACKS.tsv: Swift names that applications ask for and Darling hasn't got, although it has the same function under a slightly different name. About ten seconds.

LACKS.tsv comes from demand.py (TSV=file). A Swift name holds everything about the declaration, also what no caller sees: whether a condition stands on the extension or on the function,
an effect, a default. Written once by hand and once by Apple, a function can be complete and still not be found. Those are the cheapest repairs there are: a declaration to move, nothing to write.
The names are read without conditions ("where"), attributes and modules; equal then means "the same function". MORE=1 also shows names of which only the function's own name and type are here (its other
overloads), a hint and no more. VERSION is a folder of exp/parts."""
import collections, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab")); BIN = LAB / "swift-compiler/usr/bin"
ROOTS = [LAB / "exp/parts" / sys.argv[1] / "libexec/darling", Path(os.path.realpath(LAB / "builds/all95-lab/darling")) / "opt/libexec/darling"]


def without(text, opening="<", closing=">"):
    """The text without anything between angle brackets that holds conditions: "A<B where C>" keeps its parameters, loses the conditions"""
    out, depth, skip = [], 0, []
    for i, c in enumerate(text):
        if c == opening and text[i - 1:i] != "-": skip.append(None); out.append(c); continue
        if c == closing and text[i - 1:i] != "-" and skip:
            if skip.pop() is not None: del out[skip_at.pop():]
            out.append(c); continue
        if text.startswith(" where ", i) and skip and skip[-1] is None:
            skip[-1] = 1; skip_at.append(len(out))
        out.append(c)
    return "".join(out)


skip_at = []


def plain(name):
    """What a caller would recognise"""
    n = re.sub(r"\(extension in \w+\):", "", name); skip_at.clear(); n = without(n)
    n = re.sub(r"\b(?:Swift|SwiftUI|SwiftUICore|Foundation|FoundationEssentials|__C|CoreGraphics)\.", "", n)
    n = re.sub(r"(init|[A-Za-z_]\w*)<[^()]*?>\(", r"\1(", n)  # the function's own parameters
    n = re.sub(r"@\w+(?:\([^)]*\))? |__(?:owned|shared|consuming) |\b(?:sending|isolated|borrowing|consuming) ", "", n)
    return re.sub(r"\s+|<>", "", n)


def demangled(names):
    names = list(names); said = subprocess.run([str(BIN / "swift-demangle"), "-compact"], input="\n".join(n[1:] if n.startswith("_$") else n for n in names), capture_output=True, text=True, errors="replace").stdout.split("\n")
    return dict(zip(names, said))


def exported(library):
    """The Swift names of a library that LACKS.tsv calls by its short name; what the module's other home has counts too"""
    have = set(); homes = [f"System/Library/Frameworks/{library}.framework/Versions/A/{library}", f"usr/lib/swift/libswift{library}.dylib", f"usr/lib/swift/{library}", f"usr/lib/{library}"]
    if library == "SwiftUI": homes.append(homes[0].replace("SwiftUI", "SwiftUICore"))
    for home in homes:
        file = next((r / home for r in ROOTS if (r / home).exists()), None)
        if file: have |= {l for l in subprocess.run([str(BIN / "llvm-nm"), "-arch", "x86_64", "-gjU", str(file)], capture_output=True, text=True, errors="replace").stdout.split("\n") if l.startswith("_$s")}
    return have


def main():
    wanted = collections.defaultdict(dict)
    for line in open(sys.argv[2]):
        c = line.rstrip("\n").split("\t")
        if len(c) >= 5 and c[3].startswith("_$s"): wanted[c[2]][c[3]] = c[4].split()
    with ThreadPoolExecutor(3) as pool: have = dict(zip(wanted, pool.map(exported, wanted)))
    found, hints, elsewhere, total = [], [], collections.defaultdict(list), 0
    for library, names in wanted.items():
        ours = have[library]; called = demangled(set(names) | ours); by = collections.defaultdict(list); base = collections.defaultdict(list); total += len(names)
        for n in ours: by[plain(called[n])].append(n); base[re.split(r"[(:]", plain(called[n]))[0]].append(n)
        for n, apps in names.items():
            if n in ours: elsewhere[library].append((n, apps)); continue
            if same := by.get(plain(called[n])): found.append((len(apps), library, n, called[n], [(s, called[s]) for s in same], apps))
            elif more := base.get(re.split(r"[(:]", plain(called[n]))[0]): hints.append((len(apps), library, n, called[n], [(s, called[s]) for s in more], apps))
    for library, names in sorted(elsewhere.items(), key=lambda x: -len(x[1])):
        print(f"{library}: {len(names)} names are in the module's other home and not in the one that {len({a for _, apps in names for a in apps})} apps ask (one library must re-export the other), for example {names[0][0]}: {' '.join(names[0][1][:4])}")
    for title, rows in [("Here under another name", found), *([("Only other overloads are here", hints)] if os.environ.get("MORE") else [])]:
        print(f"\n{title}: {len(rows)} of {total} missing Swift names")
        for count, library, n, words, same, apps in sorted(rows, reverse=True):
            print(f"\n{count:3} {library}: {', '.join(apps[:6])}\n    wanted  {words}\n            {n}")
            for s, w in same[:3]: print(f"    here    {w}\n            {s}")
    print(f"\n{sum(map(len, elsewhere.values()))} in the other home, {len(found)} here under another name, {len(hints)} more have other overloads here, {total} missing Swift names in all")


main()
