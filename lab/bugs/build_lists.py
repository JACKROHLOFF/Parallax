#!/usr/bin/env python3
"""build_lists.py TREE [OLD_TREE]: source files and folders that TREE's CMakeLists.txt name and that aren't there.
With OLD_TREE, only names that are missing in TREE and not already in OLD_TREE. No CMake runs: names with a variable that isn't one of the
usual folder variables are counted and left out, conditions (if) aren't judged, and files that the build itself writes show as missing."""
import re, sys
from pathlib import Path
SOURCE = re.compile(r"\.(c|cc|cpp|cxx|m|mm|s|S|defs|y|l)$")
def missing(tree):
    out, unknown, asked = {}, 0, 0
    src = tree / "src"
    for lists in src.rglob("CMakeLists.txt"):
        here = lists.parent
        text = re.sub(r"#\[\[.*?\]\]", "", lists.read_text(errors="replace"), flags=re.S)
        text = re.sub(r"(?m)(^|\s)#.*$", "", text)
        for word in re.findall(r"add_subdirectory\(\s*\"?([^\s)\"]+)", text) :
            if "$" in word: unknown += 1; continue
            asked += 1
            if not (here / word / "CMakeLists.txt").exists(): out[str((here / word).relative_to(tree)) + "/"] = str(lists.relative_to(tree))
        for call in re.findall(r"(?:set|add_[a-z_0-9]+|list|target_sources)\s*\(([^()]*(?:\([^()]*\)[^()]*)*)\)", text, re.S):
            for word in re.findall(r'"[^"]+"|\S+', call):
                word = word.strip('"')
                if not SOURCE.search(word) or word.startswith("-"): continue
                full = re.sub(r"\$\{(CMAKE_CURRENT_SOURCE_DIR|CMAKE_CURRENT_LIST_DIR)\}", str(here), word)
                full = re.sub(r"\$\{(CMAKE_SOURCE_DIR|DARLING_TOP_DIRECTORY)\}", str(tree), full)
                if "$" in full or "*" in full or "BINARY_DIR" in word: unknown += 1; continue
                asked += 1
                path = Path(full) if full.startswith("/") else here / full
                if not path.exists():
                    try: name = str(path.relative_to(tree))
                    except ValueError: name = str(path)
                    out[name] = str(lists.relative_to(tree))
    return out, asked, unknown
def main(args):
    tree = Path(args[0]).resolve(); found, asked, unknown = missing(tree)
    if len(args) > 1:
        before = missing(Path(args[1]).resolve())[0]
        found = {k: v for k, v in found.items() if k not in before}
    for name in sorted(found): print(f"{name}\t{found[name]}")
    print(f"{len(found)} missing of {asked} names; {unknown} names with a variable left out", file=sys.stderr)
if __name__ == "__main__": main(sys.argv[1:])
