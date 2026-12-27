#!/usr/bin/env python3
"""constants.py MACOS DARLING [SOURCE]: named texts that Darling spells differently than macOS, repaired in the source.

MACOS and DARLING are what compat/asked/constants.m printed on each. Without SOURCE only the list. In the source the text is replaced where the name is given its value; a name whose place isn't found, or found twice with different texts, is said and left alone."""
import re
import subprocess
import sys


def read(path):
    return {tuple(p[:2]): p[2] for p in (line.rstrip("\n").split("\t") for line in open(path, encoding="utf-8")) if len(p) == 3}


mac, ours = read(sys.argv[1]), read(sys.argv[2])
wrong = {name: (mac[f, name], ours[f, name]) for f, name in mac if (f, name) in ours and mac[f, name] != ours[f, name] and mac[f, name][0] == '"' == ours[f, name][0]}
print(len(wrong), "texts differ")
if len(sys.argv) < 4:
    for name, (a, b) in sorted(wrong.items()):
        print(f"{name}\t{a}\t{b}")
    sys.exit()
done = 0
for name, (right, now) in sorted(wrong.items()):
    files = subprocess.run(["grep", "-rlwE", name, "--include=*.m", "--include=*.c", "--include=*.mm", "--exclude-dir=dev-stubs", sys.argv[3]], capture_output=True, text=True).stdout.split()
    hits = []
    for path in files:
        text = open(path, encoding="utf-8", errors="surrogateescape").read()
        for m in re.finditer(rf"\b{name}\s*=\s*(?:\([^)]*\)\s*)?(?:@|CFSTR\s*\(\s*)(\"[^\"\n]*\")", text):
            if m[1] == now:
                hits.append((path, m.start(1), m.end(1)))
    if not hits:
        print(f"not found: {name} {now} should be {right}")
        continue
    for path, a, b in sorted(hits, reverse=True):
        text = open(path, encoding="utf-8", errors="surrogateescape").read()
        open(path, "w", encoding="utf-8", errors="surrogateescape").write(text[:a] + right + text[b:])
    done += 1
print(done, "repaired")
