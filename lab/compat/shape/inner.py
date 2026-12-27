#!/usr/bin/env python3
"""inner.py FACTS TREE [--all]: documented methods of Darling that hand out a Core Foundation object (CGImageRef, CGColorRef, CGPathRef ...) that belongs to a variable of theirs, bare.
The compiler keeps an object that a method returns alive for the caller, but not one of these: a program compiled with automatic reference counting releases the owner after its last use, and the
image dies with it before the program can retain it. A Mac's methods hand out something that lives on until the pool is drained (seen with Paintbrush 2.6: -[NSBitmapImageRep CGImage], the owner
released, then CGImageRetain). Those whose header says NS_RETURNS_INNER_POINTER are safe, the compiler keeps the owner alive: SAFE. --all: also the undocumented ones."""
import json, re, sys
from pathlib import Path

FOLDERS = ("src/external/cocotron", "src/external/foundation/src", "src/external/corefoundation", "src/external/metal", "src/frameworks", "src/private-frameworks")
SAFE = {"graphicsPort", "CGContext"}
TYPE = r"(?:const\s+)?((?:CG|CF|CT|CV|CM|Sec|IO)\w+Ref)"

facts, tree = json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2])
names = {k: v[0] for k, v in facts["classes"].items()}
known = {(names.get(o, o), sel) for o, sign, sel, *_ in facts["methods"]}
count = 0
for folder in FOLDERS:
    for p in sorted((tree / folder).rglob("*")):
        if p.suffix not in (".m", ".mm") or "/tests/" in str(p) or not p.is_file():
            continue
        text = p.read_text(errors="replace")
        for part in re.finditer(r"@implementation\s+(\w+)(.*?)^\s*@end", text, re.S | re.M):
            for m in re.finditer(r"^([-+])\s*\(\s*" + TYPE + r"\s*\)\s*([^{;]*?)\{(.*?)^\}", part[2], re.S | re.M):
                words = re.findall(r"(\w+)\s*:", re.sub(r"\([^()]*\)", "", m[3]))
                sel = ":".join(words) + ":" if words else m[3].strip()
                if sel in SAFE or re.match(r"(?:copy|create|new|_?init)", sel) or (part[1], sel) not in known and "--all" not in sys.argv:
                    continue
                out = re.findall(r"return\s+([^;]+);", m[4])
                bare = [r for r in out if re.fullmatch(r"(?:\(\w+\)\s*)?(?:NS_EXTRA\([^)]*\)->|self->)?_\w+", r.strip())]
                if bare:
                    count += 1
                    at = text.count("\n", 0, part.start(2) + m.start()) + 1
                    print(f"{m[1]}[{part[1]} {sel}]  {m[2]}  {bare[0].strip()}  {p.relative_to(tree)}:{at}")
print(count, "methods hand out a bare pointer")
