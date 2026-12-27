#!/usr/bin/env python3
"""webkit_spi.py WEBKIT SENT: which of the system's private methods that WebKit calls does no class of Darling answer?
WebKit is open source and declares every one of them in its spi folders, with the class and the exact types; an unanswered one raises in the middle of every application with a web view.
WEBKIT: a checkout of https://github.com/WebKit/WebKit (webkit_spi.sh makes a small one). SENT: what methods.py says with FILE= the libraries of Darling's WebKit.
Prints class, method, "asked" (WebKit looks first whether it is there) or "sent", and where it is used. ALL=1: also those that this WebKit's source doesn't use."""
import collections, os, re, sys
from pathlib import Path

root = Path(sys.argv[1]) / "Source"
gone = {l.split("\t")[1].strip() for l in open(sys.argv[2]) if "\t" in l}
declared, sources = collections.defaultdict(set), {}
for f in root.rglob("*"):
    if f.suffix in (".mm", ".h", ".cpp", ".m") and f.is_file():
        sources[f] = f.read_text(errors="replace")
bare = lambda t: re.sub(r"\b(?:API_|NS_|__|WK_)\w+(?:\([^)]*\))?", "", t)
for f, text in sources.items():
    if "/spi/" not in str(f) or f.suffix != ".h":
        continue
    for m in re.finditer(r"@(interface|protocol)\s+(\w+)[^\n]*\n(.*?)^@end", text, re.S | re.M):
        for d in re.finditer(r"^\s*([-+])\s*\(([^;{]*?)\)\s*([^;{]+);", m[3], re.M):
            parts = re.findall(r"(\w+)\s*:", bare(d[3]))
            selector = "".join(p + ":" for p in parts) or bare(d[3]).split()[0]
            if selector in gone:
                declared[m[2], d[1], selector].add(" ".join(d[0].split()))
        for d in re.finditer(r"@property\s*(\([^)]*\))?\s*([^;]+);", m[3]):
            name = re.findall(r"(\w+)\s*(?:\[[^\]]*\])?\s*$", bare(d[2]).strip())
            if name:
                getter = re.search(r"getter\s*=\s*(\w+)", d[1] or "")
                for selector in (getter[1] if getter else name[0], f"set{name[0][0].upper()}{name[0][1:]}:"):
                    if selector in gone:
                        declared[m[2], "-", selector].add(" ".join(d[0].split()))
for (kind, sign, selector), how in sorted(declared.items()):
    first = selector.split(":")[0]
    words = [rf"{first}\s*:" if ":" in selector else rf"[\s.]{first}\s*[\];.)]"] + ([rf"\.{first[3].lower()}{first[4:]}\s*=[^=]"] if first.startswith("set") else [])
    used = [f"{f.relative_to(root)}:{t[:m.start()].count(chr(10)) + 1}" for f, t in sources.items() if "/spi/" not in str(f) for w in words for m in re.finditer(w, t) if "@selector" not in t[max(0, m.start() - 12):m.start()]]
    asked = any(re.search(rf"respondsToSelector:@selector\({re.escape(selector)}\)", t) for t in sources.values())
    if used or os.environ.get("ALL"):
        print(f"{'asked' if asked else 'sent '}  {sign}[{kind} {selector}]  {sorted(how)[0][:150]}  {', '.join(used[:2])}")
