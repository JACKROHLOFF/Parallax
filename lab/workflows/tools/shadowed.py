#!/usr/bin/env python3
"""shadowed.py TREE WRITTEN: methods the factory lays over one library though Darling has them, for the same class, in another one (AppKit over UIFoundation, Foundation over CoreFoundation). Both are
categories or a class and a category; the one loaded last wins, and that is the library that depends on the other: the generated one. A line each: class, method, where Darling has it, where the generated one is, and
"empty" when the generated body calls nothing. Reads source only: whether it wins is asked with tests/methods-that-pretend.m in a full Darling."""
import collections, importlib.util, re, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("u", Path(__file__).resolve().parents[2] / "files-media-frameworks/tools/unanswered.py")
if not Path(spec.origin).exists(): sys.exit("needs files-media-frameworks/tools/unanswered.py of claude/files-media-frameworks beside this folder")
u = importlib.util.module_from_spec(spec); spec.loader.exec_module(u)
tree, written = Path(sys.argv[1]) / "src", Path(sys.argv[2])
PAIRS = {"AppKit": ["private-frameworks/UIFoundation"], "Foundation": ["external/corefoundation"]}
for lib, others in PAIRS.items():
    own = {}
    for o in others:
        for p in (tree / o).rglob("*.m"):
            for kind, cls, sel, _, _ in u.methods(p.read_text(errors="replace")): own.setdefault((kind, cls, sel), p.relative_to(tree))
    n = collections.Counter()
    for p in sorted((written / lib).rglob("*.m")):
        text = p.read_text(errors="replace")
        for kind, cls, sel, _, m in u.methods(text):
            if (kind, cls, sel) in own:
                body = re.sub(r"//.*|/\*.*?\*/", "", u.body(text, m.end() - 1), flags=re.S); empty = not re.search(r"[\[(=]", body)
                n["empty" if empty else "full"] += 1; print(f"{kind}[{cls} {sel}]\t{own[kind, cls, sel]}\t{p.relative_to(written)}:{text.count(chr(10), 0, m.start()) + 1}\t{'empty' if empty else ''}")
    print(f"# {lib}: {n['full'] + n['empty']} methods, {n['empty']} of them empty")
