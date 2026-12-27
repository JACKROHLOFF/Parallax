#!/usr/bin/env python3
"""seconds.py LACKS.tsv VERSION: Swift names that applications ask for and VERSION lacks (demand.py's TSV), but that are there under Darling's own spelling.

macOS made one module of two (SwiftUI and its core), so what the outer half adds to a type of the inner one has a name marked "extension in"; in Darling, where both are one, it hasn't. The function is there, the
application doesn't find it, and ends (Peel, Font.resolve(in:), 26 December). Written to edges/second.json as {module: {macOS's name: ours}}; written.py gives each of ours the second name when it lays the module down.
Only names that agree in everything else, the kind too, and with one candidate alone."""
import collections, json, os, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; LAB = Path(os.environ.get("LAB", "/srv/lab")); TOOLS = LAB / "swift-compiler/usr/bin"
PACKAGE = Path(os.path.realpath(LAB / "builds/all95-lab/darling")) / "opt/libexec/darling"
plain = lambda text: re.sub(r"\(extension in (\w+?)(?:Core)?\):(?=\1\b)", "", text)


def demangled(names):
    out = subprocess.run([str(TOOLS / "swift-demangle"), "-compact"], input="\n".join(names), capture_output=True, text=True).stdout.split("\n")
    return dict(zip(names, out))


def main(lacks, version):
    wanted = collections.defaultdict(dict)
    for line in open(lacks, errors="replace"):
        n = line.rstrip("\n").split("\t")
        name = next((x for x in n if x.startswith("_$s")), None)
        if name and "E" in name and (m := re.match(r"_\$s(\d+)", name)): wanted[name[3 + len(m[1]):][:int(m[1])]][name] = n[-1]
    out, file = {}, HERE / "edges/second.json"
    old = json.loads(file.read_text()) if file.exists() else {}
    for module, names in sorted(wanted.items()):
        libraries = [p / place for p in (LAB / "exp/parts" / version / "libexec/darling", PACKAGE) for place in (f"System/Library/Frameworks/{module}.framework/Versions/A/{module}", f"usr/lib/swift/libswift{module}.dylib")]
        library = next((l for l in libraries if l.exists()), None)
        if not library: continue
        have = [l for l in subprocess.run([str(TOOLS / "llvm-nm"), "-arch", "x86_64", "-gjU", str(library)], capture_output=True, text=True, errors="replace").stdout.split("\n") if l.startswith("_$s")]
        theirs = {n: t for n, t in demangled(sorted(names)).items() if "(extension in" in t and n not in have}
        if not theirs: continue
        ours = collections.defaultdict(list)
        for n, t in demangled(have).items(): ours[plain(t)].append(n)
        found = {n: hits[0] for n, t in theirs.items() if len(hits := [h for h in ours.get(plain(t), []) if h[-2:] == n[-2:]]) == 1}
        if found: out[module] = found; print(f"{module}: {len(found)} of {len(theirs)}"); [print("   ", names[n][:60], "|", plain(theirs[n])[:150]) for n in sorted(found)[:6]]
    merged = {m: dict(sorted({**old.get(m, {}), **out.get(m, {})}.items())) for m in sorted({*old, *out})}
    file.write_text(json.dumps(merged, indent=1) + "\n"); print(f"{sum(map(len, merged.values()))} second names in {len(merged)} modules")


if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(*sys.argv[1:])
