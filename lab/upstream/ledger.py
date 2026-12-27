#!/usr/bin/env python3
"""ledger.py WORLD [--write FILE] [--both]: the account of a merge, patch by patch.

For every patch of ours it counts the functions, methods, classes and Swift members that the patch adds, how many of them Darling's
authors have written meanwhile as well (covered), and how many the merged source has (there). --both lists what both sides wrote.
A name is a C function, -[Class method], @Class or Swift's Type.member(label:). The folders are the ones of lost.py: the common
base, theirs (worlds/WORLD/pure), ours (src/darling-work) and the merged source (worlds/WORLD/src). LAB is the lab's folder.
"""
import collections
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import lost  # noqa: E402
import twice  # noqa: E402

PATCHES = Path(__file__).resolve().parents[1] / "unfinished"
SWIFT_TYPE = re.compile(r"\b(?:extension|class|struct|enum|protocol|actor)\s+([A-Z][\w.]*)[^{}]*\{")
SWIFT_MEMBER = re.compile(r"(?:^|(?<=[\n;{]))[ \t]*(?:@\w+(?:\([^)]*\))?[ \t\n]*|(?:public|open|internal|package|static|class|override|final|mutating|nonmutating|"
                          r"convenience|required|prefix|postfix|indirect|dynamic|optional|weak|lazy|nonisolated)[ \t]+)*(func\s+([^\s(<]+)|init[?!]?|subscript|var\s+(\w+)|let\s+(\w+))"
                          r"\s*(?:<[^>]*>)?\s*(\([^)]*\))?")


def swift(text):
    """names of the members, with the first line of each"""
    text = re.sub(r'"(?:\\.|[^"\\\n])*"', '""', twice.without_comments(text))
    found, stack, depth, at = {}, [], 0, 0
    marks = sorted([(m.end() - 1, "type", m.group(1)) for m in SWIFT_TYPE.finditer(text)] + [(m.start(1), "member", m) for m in SWIFT_MEMBER.finditer(text)], key=lambda x: x[0])
    for place, kind, what in marks:
        for c in text[at:place]:
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                while stack and stack[-1][1] > depth:
                    stack.pop()
        at = place
        if kind == "type":
            depth += 1
            at = place + 1
            stack.append((what, depth))
            continue
        if stack and stack[-1][1] != depth:
            continue  # inside a function
        word = what.group(1).split()[0]
        name = what.group(2) or what.group(3) or what.group(4) or re.sub(r"[?!]", "", word)
        if word == "let" and not stack:
            continue
        labels = ""
        if what.group(5) is not None and not (what.group(3) or what.group(4)):
            inner = re.sub(r"\([^()]*\)", "", what.group(5)[1:-1])
            labels = "(" + "".join((re.match(r"\s*(?:@\w+\s+)*(\w+)", part) or [0, "_"])[1] + ":" for part in inner.split(",") if part.strip()) + ")"
        start = text.rfind("\n", 0, what.start(1)) + 1
        found.setdefault((stack[-1][0].split(".")[-1] + "." if stack else "") + name + labels, text[start:text.find("\n", what.start(1))])
    return found


def named(path):
    """{name: first line of its definition}"""
    if not path.is_file():
        return {}
    text = path.read_text(errors="replace")
    if path.suffix == ".swift":
        return swift(text)
    if path.suffix not in twice.CODE:
        return {}
    plain, found = twice.without_comments(text), {}
    for match in twice.FUNCTION.finditer(plain):
        if match.group(1) not in twice.WORDS:
            found.setdefault(match.group(1), match.group().split("\n")[0])
    for match in twice.IMPLEMENTATION.finditer(plain):
        for method in twice.METHOD.finditer(match.group(2)):
            name = twice.selector(method.group(2))
            if name:
                found.setdefault(f"{method.group(1)}[{match.group(1)} {name}]", method.group().split("\n")[0])
    for match in twice.CLASS.finditer(plain):
        found.setdefault("@" + match.group(1), match.group())
    return found


def added(job):
    """the names of one file that its side added, and the names that the base had there"""
    name, base, side = job
    old, new = named(base / name), named(side / name)
    return name, {n: line for n, line in new.items() if n not in old}


def place(files, ours):
    """a patch for a module names its files from the module's folder"""
    global MODULES
    if MODULES is None:
        MODULES = [""] + [str(p.relative_to(ours)) + "/" for top in ("src/external", "src") for p in (ours / top).iterdir() if p.is_dir()]
        MODULES += ["src/external/metal/deps/indium/", "src/external/metal/deps/mslc/", "src/external/swift/swift-foundation/"]
    return max(MODULES, key=lambda m: (sum((ours / (m + f)).exists() for f in files), -len(m)))


MODULES = None


def patches():
    folder = max(PATCHES.glob("rebase-*/patches"), key=lambda p: p.stat().st_mtime)
    for patch in sorted(folder.glob("*.patch")):
        lines, file = collections.defaultdict(set), None
        for line in patch.read_text(errors="replace").split("\n"):
            if line.startswith("+++ "):
                file = re.sub(r"^\w/", "", line[4:].split("\t")[0])
            elif line.startswith("+") and file:
                lines[file].add(lost.plain(line[1:]))
        yield patch.stem, lines


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    world = lost.LAB / "worlds" / sys.argv[1]
    base, theirs, ours, merged = lost.base().resolve(), (world / "pure").resolve(), lost.LAB / "src/darling-work", world / "src"
    wanted = twice.CODE | {".swift"}
    side = {}
    with ProcessPoolExecutor() as pool:
        for what, folder in (("ours", ours), ("theirs", theirs)):
            names = [n for n in lost.changed(base, folder) if Path(n).suffix in wanted]
            side[what] = {n: a for n, a in pool.map(added, [(n, base, folder) for n in names], chunksize=20) if a}
        now = dict(zip(side["ours"], pool.map(named, [merged / n for n in side["ours"]], chunksize=20)))
        files = sorted({n for n in lost.changed(ours, merged) if Path(n).suffix in wanted} - side["ours"].keys())
        elsewhere = set().union(*(set(x) for x in pool.map(named, [merged / n for n in files], chunksize=20)))
    test = re.compile(r"(^|/)(tests?|Tests)/")
    covered = {n for f, a in side["theirs"].items() if not test.search(f) for n in a if n != "main"}
    mine = {(f, n) for f, a in side["ours"].items() if not test.search(f) for n in a}
    there = set().union(*(set(x) for x in now.values())) | elsewhere
    if "--both" in sys.argv:
        for f, n in sorted(mine):
            if n in covered:
                print(f"{f}\t{n}")
    rows, homeless = [], set(mine)
    for patch, lines in patches():
        prefix = place(lines, ours)
        lines = {prefix + f: plain for f, plain in lines.items()}
        names, tests = set(), set()
        for file, plain in lines.items():
            if test.search(file):
                tests.add(file)
                continue
            for n, line in side["ours"].get(file, {}).items():
                if lost.plain(line) in plain:
                    names.add((file, n))
        homeless -= names
        both = sorted(n for _, n in names if n in covered)
        gone = sorted(n for _, n in names if n not in there)
        rows.append((patch, len(names), len(both), len(gone), sorted(t for t in tests if (ours / t).exists()), [t for t in tests if (ours / t).exists() and not (merged / t).exists()], both, gone))
    total = len({n for _, n in mine})
    print(f"{total} names of ours in {len(side['ours'])} files; {len({n for _, n in mine if n in covered})} written by both sides; {len({n for _, n in mine if n not in there})} not in the merged source; "
          f"theirs: {len(covered)} names in {len(side['theirs'])} files; {len(homeless)} of ours in no patch", file=sys.stderr)
    if "--write" in sys.argv:
        text = ["| patch | adds | of it theirs have too | not in the merged source | tests | tests left out |", "|---|---:|---:|---|---:|---|"]
        for patch, count, both, gone, tests, out, _, names in rows:
            text.append(f"| {patch} | {count} | {both or ''} | {', '.join(f'`{n}`' for n in names[:12])}{f' and {gone - 12} more' if gone > 12 else ''} | {len(tests) or ''} | {', '.join(Path(t).name for t in out)} |")
        Path(sys.argv[sys.argv.index("--write") + 1]).write_text("\n".join(text) + "\n")


if __name__ == "__main__":
    main()
