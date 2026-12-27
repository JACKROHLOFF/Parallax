#!/usr/bin/env python3
"""single.py TEST.m > appkit-NAME.m: a test of tests/ with its headers written into it, as Darling's own tests are one file each."""
import re, sys
from pathlib import Path
def text(p):
    out = []
    for line in p.read_text().split("\n"):
        m = re.match(r'#include "(\w+\.h)"', line)
        if m: out += [f"// ---- {m[1]}", text(p.parent / m[1]).rstrip(), "// ----"]
        elif line.strip() != "#pragma once": out.append(line)
    return "\n".join(out)
print(text(Path(sys.argv[1])), end="")
