#!/usr/bin/env python3
"""twice.py WORLD [--write] [FOLDER...]: what a merged source defines twice in one library.

After a merge both sides may have written the same function or class, each in a file of its own. The linker says so one library
at a time, after an hour of building; this says it for all of them in seconds. Lists of functions that only fail loudly
(NOT_IMPLEMENTED(name) and its kin) give way to a real definition: --write takes the name out of the list.

A method that a class and a category of it both have links without a word, and one of the two is never called: those are
listed as -[Class method]. --than=WORLD leaves out what that one has twice as well, such as one that is known to work.
"""
import collections
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab"))
CODE = {".c", ".m", ".mm", ".cpp", ".cc"}
LOUD = re.compile(r"^(?:\w*(?:NOT_IMPLEMENTED|FAIL_LOUD|UNIMPLEMENTED|NOT_WRITTEN))\((\w+)\)[ \t]*;?[ \t]*\n", re.M)
FUNCTION = re.compile(r"^(?!static\b|typedef\b|extern\s+\"C\"\s*\{|return\b|else\b|#|//|\s)[A-Za-z_][\w \t\*\n]*?[\s\*](\w+)[ \t]*\("
                      r"([^;{}=]*)\)\s*(?:__attribute__\s*\(\(.*?\)\)\s*)?\{", re.M)
CONSTANT = re.compile(r"^(?!static\b|typedef\b|extern\b|return\b|else\b|using\b|#|\s)[A-Za-z_][\w \t\*]*?[ \t\*](\w+)(?:\[\w*\])?[ \t]*=(?!=)", re.M)
CLASS = re.compile(r"^@implementation\s+(\w+)\s*(?!\s*\()(?:$|\{|//|:)", re.M)
IMPLEMENTATION = re.compile(r"^@implementation\s+(\w+)[^\n]*\n(.*?)^@end", re.M | re.S)
METHOD = re.compile(r"^([-+])[ \t]*((?:[^;{}\n]|\n)*?)[ \t\n]*\{", re.M)
ADDS = r"\badd_\w*(?:framework|library|circular)"
WORDS = {"if", "for", "while", "switch", "defined", "sizeof"}


def expanded(text):
    """Functions that a macro of the same file writes: TYPE_ID(CGLayer, O2Layer) is a CGLayerGetTypeID() too."""
    for name, params, body in re.findall(r"^#[ \t]*define[ \t]+(\w+)\(([\w, \t]*)\)((?:[^\n]*\\\n)*[^\n]*)", text, re.M):
        if "{" not in body:
            continue
        params = [word.strip() for word in params.split(",")]
        body = body.replace("\\\n", "\n")

        def written(use):
            given = dict(zip(params, (word.strip() for word in use.group(1).split(","))))
            return re.sub(r"\s*##\s*", "", re.sub(r"\w+", lambda word: given.get(word.group(), word.group()), body)).lstrip()
        text = re.sub(r"^" + name + r"\(([^()\n]*)\)[ \t]*;?[ \t]*$", written, text, flags=re.M)
    return text


def without_comments(text):
    text = re.sub(r"/\*.*?\*/", lambda found: "\n" * found.group().count("\n"), text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def selector(text):
    while "(" in text:
        shorter = re.sub(r"\([^()]*\)", " ", text)
        if shorter == text:
            return None
        text = shorter
    parts = re.findall(r"(\w*)\s*:", text)
    if parts:
        return "".join(part + ":" for part in parts)
    word = re.match(r"\s*(\w+)", text)
    return word and word.group(1)


def definitions(path):
    text = path.read_text(errors="replace")
    loud = set(LOUD.findall(text))
    text = expanded(without_comments(text))
    # The other branches of a condition hold the same function for another processor.
    plain = re.sub(r"^#\s*else\b.*?^#\s*endif", "", text, flags=re.M | re.S)
    count = collections.Counter(name for name, _ in FUNCTION.findall(plain))
    names = {name for name, _ in FUNCTION.findall(text)} - WORDS - loud
    again = {name for name in names if count[name] > 1}
    if path.suffix in {".cpp", ".cc", ".mm"} and 'extern "C"' not in text:
        names = {name for name in names if name.startswith(("CG", "CA", "CT", "CF", "NS", "_"))}
        again = set()
    if path.suffix in {".c", ".m"}:
        constants = collections.Counter(CONSTANT.findall(plain))
        names |= constants.keys()
        again |= {name for name, times in constants.items() if times > 1}
    names |= {"@" + name for name in CLASS.findall(text)}
    for owner, body in IMPLEMENTATION.findall(text):
        # Of two branches of a condition only one is built.
        body = re.sub(r"^#\s*else\b.*?^#\s*endif", "", body, flags=re.M | re.S)
        for sign, rest in METHOD.findall(body):
            name = selector(rest)
            if name:
                name = f"{sign}[{owner} {name}]"
                (again if name in names else names).add(name)
    names |= {name + " " for name in again}
    return str(path), names, loud


def libraries(source):
    """Folders that are built as one library: those whose CMakeLists.txt adds one, without the ones below that do too."""
    for lists in source.rglob("CMakeLists.txt"):
        if any(part in {"tests", "test", ".git"} for part in lists.relative_to(source).parts):
            continue
        text = lists.read_text(errors="replace")
        if re.search(ADDS + r"\s*\(", text):
            yield lists.parent, text


def main():
    arguments = [a for a in sys.argv[1:] if not a.startswith("--")]
    write = "--write" in sys.argv
    old = set()
    for option in sys.argv[1:]:
        if option.startswith("--than="):
            old = set(search(option.split("=")[1], arguments[1:], False))
    lines = [line for line in search(arguments[0], arguments[1:], write) if line not in old]
    print("\n".join(lines))
    print(f"{len(lines)} defined twice" + (" that are not so there" if old else ""), file=sys.stderr)


def search(world, wanted, write):
    source = (LAB / "worlds" / world / "src/src") if "/" not in world else Path(world)
    work = []
    found = dict(libraries(source))
    for folder, text in found.items():
        name = str(folder.relative_to(source))
        if wanted and not any(name.startswith(w) for w in wanted):
            continue
        files = []
        for word in set(re.findall(r"[\w./+${}-]+\.(?:c|m|mm|cpp|cc)\b", text)):
            path = folder / re.sub(r"\$\{\w+\}/?", "", word)
            if path.suffix in CODE and path.is_file():
                files.append(path)
        # Lists of files that stand in a file of their own.
        for word in re.findall(r"file\s*\(\s*GLOB(?:_RECURSE)?\s+\w+[^)]*?([\w./*${}-]+\.(?:c|m|mm))", text):
            files += folder.glob(re.sub(r"\$\{\w+\}/?", "", word))
        work.append((folder, text, sorted(set(files))))
    everything = sorted({file for _, _, files in work for file in files})
    with ProcessPoolExecutor() as pool:
        known = {path: (names, loud) for path, names, loud in pool.map(definitions, everything, chunksize=16)}
    dropped = collections.defaultdict(set)
    lines = []
    for folder, text, files in work:
        where = collections.defaultdict(list)
        for file in files:
            for name in known[str(file)][0]:
                where[name].append(file)
        for file in files:
            real = known[str(file)][1] & where.keys()
            if real:
                dropped[file] |= real
        # Files that are built for different libraries of one folder may share a name.
        blocks = re.findall(r"(?:" + ADDS + r"|\bset)\s*\(([^()]*(?:\([^()]*\)[^()]*)*)\)", text)
        for name, places in sorted(where.items()):
            if name.endswith(" "):
                lines.append(f"{folder.relative_to(source)}\t{name.strip()}\ttwice in {places[0].relative_to(folder)}")
                continue
            if len(places) < 2:
                continue
            together = [b for b in blocks if sum(bool(re.search(r"(?<![\w/])(?:[\w./${}-]*/)?" + re.escape(p.name) + r"\b", b)) for p in places) > 1]
            if together or not blocks:
                lines.append(f"{folder.relative_to(source)}\t{name}\t" + "  ".join(str(p.relative_to(folder)) for p in places))
    for file, names in sorted(dropped.items()):
        print(f"{file.relative_to(source)}: {len(names)} names that only fail loudly are written: {' '.join(sorted(names))[:300]}")
        if write:
            text = file.read_text()
            file.write_text(LOUD.sub(lambda match: "" if match.group(1) in names else match.group(), text))
    print(f"{world}: {len(work)} libraries, {len(everything)} files, {sum(map(len, dropped.values()))} names "
          f"{'taken out of' if write else 'needless in'} the lists that fail loudly", file=sys.stderr)
    return lines


if __name__ == "__main__":
    main()
