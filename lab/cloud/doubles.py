#!/usr/bin/env python3
"""doubles.py OLD-SOURCE NEW-SOURCE TREE: after a move to a newer Darling: what our files now define twice, because its authors added the same thing meanwhile.
Looks at the Objective-C methods (in one @implementation or category), C functions and named C types of every file that both sides changed."""
import re, subprocess, sys
from collections import Counter
from pathlib import Path

old, new, tree = (Path(a).resolve() for a in sys.argv[1:4])
METHOD = re.compile(r"^([-+]) ?\(.*?\)\s*([^\n{;]*)", re.M)


def names(text):
    text = re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.S)
    found = Counter()
    for m in re.finditer(r"@implementation\s+(\w+)\s*(\(\s*\w*\s*\))?(.*?)@end", text, re.S):
        for k in re.finditer(r"^([-+])\s*(?:\([^{;]*?\))?\s*(\w[^{;]*?)\s*\{", m[3], re.M):
            words = re.findall(r"(\w+)\s*:", k[2]) if ":" in k[2] else [k[2].split()[0]]
            found[f"{k[1]}[{m[1]} {':'.join(words)}]"] += 1
    text = re.sub(r"@implementation.*?@end", "", text, flags=re.S)
    for m in re.finditer(r"^(?!static|return|else|#)[A-Za-z_][\w \t*]*?\b(\w+)\s*\([^;{}]*\)\s*\{", text, re.M):
        found[m[1] + "()"] += 1
    for m in re.finditer(r"^\s*(?:typedef\s+)?(?:struct|enum|union)\s+(\w+)\s*\{", text, re.M):
        found["type " + m[1]] += 1
    return found


def main():
    out = subprocess.run(["diff", "-rq", "--no-dereference", f"{old}/src", f"{new}/src"], capture_output=True, text=True).stdout
    theirs = [line.split(" and ")[0].removeprefix(f"Files {old}/") for line in out.splitlines() if line.startswith("Files ")]
    for name in theirs:
        a, b, c = old / name, new / name, tree / name
        if a.suffix not in (".h", ".c", ".m", ".mm", ".cpp") or not c.is_file() or c.read_bytes() == b.read_bytes():
            continue
        was, now = names(b.read_text(errors="replace")), names(c.read_text(errors="replace"))
        twice = sorted(n for n, k in now.items() if k > 1 and k > was[n])
        if twice:
            print(name, *twice, sep="\n    ")


main()
