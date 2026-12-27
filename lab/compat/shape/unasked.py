#!/usr/bin/env python3
"""unasked.py FACTS ROOT [OVER...] [--needs FOLDER]: calls that applications wait for and that never come. A delegate or data source is asked by the system; if no library of Darling even has the name of
a method, nothing will ever send it, and the application isn't told: no menu, no drop, no "about to close". Nothing fails, so nothing else notices.
Takes the methods of Apple's protocols (FACTS, from facts.py), leaves out those whose names a library of Darling sends or asks for (its table of selectors, or the name as a text), and ranks what is left by
the surveyed applications that have such a method (needs.py: "own"; only programs built for macOS 11 or later say so).
ROOT is libexec/darling of a build, files in an OVER folder count before it.   TSV=file writes every finding   TOP=n   FRAMEWORK=AppKit only that one   SETS=file "protocol method" a line, for the witness"""
import collections, concurrent.futures, json, os, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "demand")]
from needs import INTEL, slices  # noqa: E402
from shape import libraries  # noqa: E402

# Another framework's own business, not something that the libraries of the system would send
IGNORE = {"NSObject", "NSObjectProtocol", "NSCopying", "NSMutableCopying", "NSCoding", "NSSecureCoding", "NSFastEnumeration"}


def texts(path):
    """Every name that this library sends, asks for, or has as a text."""
    halves = slices(path)
    if not halves:
        return set()
    s = halves.get(INTEL) or next(iter(halves.values()))
    sent, own = s.selectors()
    found = sent | own
    for section in ("__cstring", "__objc_methname_refs"):
        if section in s.sections:
            _, size, off = s.sections[section]
            found |= {t.decode("utf-8", "replace") for t in bytes(s.d[s.o + off:s.o + off + size]).split(b"\0") if t}
    return found


def main():
    args, needs = sys.argv[1:], None
    if "--needs" in args:
        at = args.index("--needs")
        needs = args[at + 1]
        del args[at:at + 2]
    facts, root, over = json.loads(Path(args[0]).read_text()), Path(args[1]), [Path(a) for a in args[2:]]
    with concurrent.futures.ProcessPoolExecutor() as pool:
        known = set().union(*pool.map(texts, libraries(root, over).values()))
    has = collections.defaultdict(set)
    for f in Path(needs).glob("*.json") if needs else ():
        for name in json.loads(f.read_text()).get("own", []):
            has[name].add(f.stem)
    rows, total = {}, 0
    for owner, sign, selector, *_, framework, _, _ in facts["methods"]:
        if owner not in facts["protocols"] or owner in IGNORE or sign != "-" or framework != os.environ.get("FRAMEWORK", framework):
            continue
        total += 1
        if selector not in known:
            rows.setdefault(selector, (framework, []))[1].append(owner)
    found = sorted(((len(has[s]), framework, owners, s) for s, (framework, owners) in rows.items()), key=lambda r: (-r[0], r[1], r[3]))
    if path := os.environ.get("TSV"):
        Path(path).write_text("".join(f"{n}\t{fw}\t{','.join(owners)}\t{s}\t{' '.join(sorted(has[s])[:12])}\n" for n, fw, owners, s in found))
    if path := os.environ.get("SETS"):
        Path(path).write_text("".join(f"{o} {s}\n" for _, _, owners, s in found for o in owners))
    print(f"{total} methods of Apple's protocols; {len(found)} that no library of Darling ever sends or asks for, {sum(1 for r in found if r[0])} of them waited for by one of the surveyed applications")
    per = collections.Counter()
    for n, fw, *_ in found:
        per[fw] += n > 0
    print(", ".join(f"{fw} {n}" for fw, n in per.most_common(16) if n))
    for n, fw, owners, s in found[:int(os.environ.get("TOP", 60))]:
        if n:
            print(f"{n:4} {fw:18} {owners[0]:42} {s:70} {' '.join(sorted(has[s])[:5])}")


if __name__ == "__main__":
    main()
