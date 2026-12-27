#!/usr/bin/env python3
"""unanswered.py SRC (src/darling-work/src): what our SwiftUI asks of the libraries under it by names that aren't public, and that nobody answers. OpenSwiftUI wraps each such call: where the method is missing, it goes on
with a default (nothing, no, 0), without an error. So each line is a part of SwiftUI that quietly doesn't work, unless the default is right for us. A second.
Prints: the file of the wrapper, the selector, the default, and how often SwiftUI's Swift code uses the wrapper (0: nobody does, so it doesn't matter)."""
import re, subprocess, sys
from pathlib import Path

src = Path(sys.argv[1])
ui = src / "external/OpenSwiftUI"
asked = {}
for folder in ("Sources", ):
    for f in sorted((ui / folder).rglob("*.m")) + sorted((ui / folder).rglob("*.mm")):
        text = f.read_text(errors="replace")
        for m in re.finditer(r"OPENSWIFTUI_SAFE_WRAPPER_IMP\(\s*([^,]+),\s*@\"([^\"]+)\",\s*([^,)]+)", text):
            head = text.rfind("\n- (", 0, m.start()), text.rfind("\n+ (", 0, m.start())
            line = text[max(head):m.start()]
            wrapper = (re.search(r"\)\s*(\w+)", line) or [None, "?"])[1]
            asked[m[2]] = (f.relative_to(ui / folder), m[3].strip(), wrapper)

# Every selector that a source of ours defines, whole
have = set()
folders = [src / "external/cocotron", src / "external/foundation", src / "external/OpenRenderBox/Sources", src / "external/OpenAttributeGraph/Sources", src / "private-frameworks", src / "frameworks"]
files = subprocess.run(["grep", "-rlE", "^@implementation", "--include=*.m", "--include=*.mm", *map(str, folders)], capture_output=True, text=True).stdout.split("\n")
for name in filter(None, files):
    if "/tests/" in name: continue
    text = Path(name).read_text(errors="replace")
    for m in re.finditer(r"^[-+]\s*(?:\([^{;]*?\)\s*)?([\w][^{;]*?)\s*\{", text, re.M | re.S):
        words = re.sub(r"\((?:[^()]|\([^()]*\))*\)", " ", re.sub(r"//.*|/\*.*?\*/", "", m[1], flags=re.S))
        parts = re.findall(r"(\w+)\s*:", words)
        have.add("".join(p + ":" for p in parts) if parts else words.split()[0] if words.split() else "")
    for m in re.finditer(r"^@property\s*(?:\([^)]*\))?[^;]*?(\w+)\s*;", text, re.M): have |= {m[1], f"set{m[1][0].upper()}{m[1][1:]}:"}
    for m in re.finditer(r"@synthesize\s+([^;]+);", text):
        for one in m[1].split(","): n = one.split("=")[0].strip(); have |= {n, f"set{n[:1].upper()}{n[1:]}:"}

swift = "\n".join(f.read_text(errors="replace") for f in ui.rglob("*.swift") if "/Tests/" not in str(f))
rows = []
for selector, (file, default, wrapper) in asked.items():
    if selector in have: continue
    word = wrapper.replace("_openswiftui_safe_wrapper", "")
    rows.append((len(re.findall(rf"\b{re.escape(word)}\b", swift)) if word != "?" else 0, selector, default, str(file)))
for n, selector, default, file in sorted(rows, reverse=True): print(f"{n:4} {selector:60} -> {default:10} {file}")
print(f"{len(asked)} asked, {len(asked) - len(rows)} answered, {len(rows)} not, {sum(1 for r in rows if r[0])} of them used", file=sys.stderr)
