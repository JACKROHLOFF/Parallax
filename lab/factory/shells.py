#!/usr/bin/env python3
"""shells.py LIST [SOURCE]: gives every empty shell (a class of Darling's that only swallows messages) a file of its own.

The factory replaces a shell by a class that works by leaving out the object file with the shell. It can't where the same file holds something else too, a constant or another
class, and then the shell stayed for good. LIST has the names of the classes, one a line, the last word before " | " (factory/objc/gap.py says "shell").
The file CLASS+Shell.m gets the shell's implementation and the lines that import something; the CMake list gets the file."""
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(sys.argv[2] if len(sys.argv) > 2 else os.environ["LAB"] + "/src/darling-work/src")
PLACES = ["frameworks", "external/cocotron", "external/foundation"]
SWALLOWS = re.compile(r"^[-+]\s*\(NSMethodSignature \*\)\s*methodSignatureForSelector:", re.M)
made = 0
for line in open(sys.argv[1]):
    name = re.split(r"[\s|]+", line.strip())[0]
    if not name:
        continue
    found = subprocess.run(["grep", "-rlE", rf"^@implementation {name}\b *$", "--include=*.m", *PLACES], cwd=ROOT, capture_output=True, text=True).stdout.split()
    for path in (ROOT / f for f in found if "/dev-stubs/" not in f):
        text = path.read_text()
        m = re.search(rf"^@implementation {name} *\n.*?^@end *\n?", text, re.M | re.S)
        methods = re.findall(r"^[-+]\s*\(.*", m[0], re.M)
        if not SWALLOWS.search(m[0]) or any("forwardInvocation" not in x and "methodSignatureForSelector" not in x for x in methods):
            print(f"{name}: not only a shell in {path.relative_to(ROOT)}")
            continue
        rest = text.replace(m[0], "")
        bare = re.sub(r"/\*.*?\*/|//[^\n]*", "", rest, flags=re.S)
        if not re.search(r"@implementation|^[A-Za-z][^\n;]*=", bare, re.M):
            print(f"{name}: alone already")
            continue
        new = path.with_name(name + "+Shell.m")
        head = re.match(r"\s*(/\*.*?\*/|(?://[^\n]*\n)+)", text, re.S)
        lists = [p for p in (path.parent / "CMakeLists.txt", path.parent.parent / "CMakeLists.txt", path.parent.parent.parent / "CMakeLists.txt") if p.exists()]
        entry = next(((p, w) for p in lists for w in re.findall(rf"^[ \t]*\S*\b{re.escape(path.name)}[ \t]*$", p.read_text(), re.M)), None)
        if not entry:
            print(f"{name}: no list has {path.name}")
            continue
        imports = "".join(re.findall(r"^#(?:import|include)[^\n]*\n", text, re.M))
        face = re.search(rf"^@interface {name} *:[^\n]*\n.*?^@end *\n?", rest, re.M | re.S)
        if face:  # nobody else can know the class, so its interface goes along
            rest = rest.replace(face[0], "")
            m = [face[0] + "\n" + m[0]]
        new.write_text((head[0].rstrip() + "\n\n" if head else "") + imports + "\n" + m[0])
        path.write_text(rest.rstrip() + "\n")
        p, w = entry
        t = p.read_text()
        p.write_text(t.replace(w + "\n", w + "\n" + w.replace(path.name, new.name) + "\n", 1))
        made += 1
        print(f"{name}: out of {path.relative_to(ROOT)}")
print(made, "shells have a file of their own")
