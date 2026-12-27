#!/usr/bin/env python3
"""sheet.py GROUP ANSWERS CLASS[,CLASS...]: everything that is needed to put a whole class right in one go: each method that answers otherwise than genuine macOS, what macOS and Darling said to each call, where Darling's
method stands and what it does now. Without a CLASS: the classes, those first whose differences the most apps meet. In the lab (it reads the sources in LAB/src/darling-work).
  BODY=14 longest method that is shown whole     SHOWN=4 examples of each kind     ONLY=selector,selector     SKIP=selector,... """
import collections, os, re, sys
from pathlib import Path
sys.argv, words = [sys.argv[0]] + sys.argv[1:3], sys.argv[3:]
if words: os.environ["CLASS"] = ",".join(words)
os.environ.update(TOP="0")
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()) as head: import against
SOURCE = Path(os.environ.get("LAB", "/srv/lab")) / "src/darling-work/src"
PLACES = {"appkit": ["external/cocotron/AppKit", "external/cocotron/QuartzCore", "external/cocotron/CoreAutoLayout", "external/cocotron/CollectionViewCore", "frameworks/UniformTypeIdentifiers"], "foundation": ["external/foundation", "external/corefoundation", "external/objc4", "external/cocotron/AppKit"]}
METHOD = re.compile(r"^([-+])\s*(?:\(([^)]*(?:\([^)]*\)[^)]*)*)\))?\s*([^;{]*)", re.S)


def index(group):
    """{class: {sign+selector: (file, first line, body)}}, {class: superclass}"""
    out, parents = collections.defaultdict(dict), {}
    for place in PLACES[group]:
        for p in sorted((SOURCE / place).rglob("*.[mh]*")):
            if "/tests/" in str(p) or p.suffix not in (".m", ".mm", ".h"): continue
            text = p.read_text(errors="replace")
            for m in re.finditer(r"^@interface\s+(\w+)\s*(?:<[^>]*>)?\s*:\s*(\w+)", text, re.M): parents.setdefault(m[1], m[2])
            if p.suffix == ".h": continue
            for block in re.finditer(r"^@implementation\s+(\w+).*?^@end", text, re.S | re.M):
                first = text.count("\n", 0, block.start()) + 1; lines = block[0].split("\n"); i = 0
                while i < len(lines):
                    if lines[i][:1] in "+-" and (h := METHOD.match("\n".join(lines[i:i + 8]))):
                        selector = "".join(re.findall(r"(\w+\s*:)", re.sub(r"\([^()]*(?:\([^()]*\)[^()]*)*\)", "", h[3]))).replace(" ", "") or h[3].split()[0] if h[3].split() else "?"
                        j = i
                        while j < len(lines) and not (lines[j].startswith("}") or j == i and lines[j].rstrip().endswith("}") and "{" in lines[j]): j += 1
                        out[block[1]].setdefault(h[1] + selector, (p, first + i, lines[i:j + 1])); i = j
                    elif s := re.match(r"\s*@synthesize\s+([^;]+);", lines[i]):
                        for w in s[1].split(","):
                            name = w.split("=")[0].strip()
                            for sel in (f"-{name}", f"-set{name[:1].upper()}{name[1:]}:"): out[block[1]].setdefault(sel, (p, first + i, [lines[i]]))
                    i += 1
    return out, parents


def main():
    group = sys.argv[1]; most = int(os.environ.get("SHOWN", "4")); longest = int(os.environ.get("BODY", "14")); sent = against.demand()
    print(head.getvalue().strip())
    if not words:
        weight, count, total = collections.Counter(), collections.Counter(), collections.Counter(c for c, _ in against.asked)
        for (cls, name), found in against.differs.items(): weight[cls] += sent[name[1:]] ** 0.7; count[cls] += 1
        for cls, w in weight.most_common(int(os.environ.get("MOST", "120"))): print(f"{w:7.0f} {cls} {count[cls]} of {total[cls]}")
        return
    where, parents = index(group); only, skip = [set(filter(None, os.environ.get(k, "").split(","))) for k in ("ONLY", "SKIP")]
    for cls in ",".join(words).split(","):
        files = sorted({str(v[0].relative_to(SOURCE)) for v in where[cls].values()}); print(f"\n=== {cls} : {parents.get(cls, '?')}   {' '.join(files)}")
        for (c, name), found in sorted(against.differs.items(), key=lambda m: (-sent[m[0][1][1:]], m[0])):
            if c != cls or only and name[1:] not in only or name[1:] in skip: continue
            at, up = where[cls].get(name), cls
            while not at and up in parents: up = parents[up]; at = where[up].get(name)
            print(f"{name}  [{sent[name[1:]]}] {len(found)}/{against.asked[c, name]}  {at[0].name + ':' + str(at[1]) + (' (' + up + ')' if up != cls else '') if at else 'NOT THERE'}")
            shown = collections.Counter()
            for receiver, texts, a, b in found:
                key = (re.sub(r"[\d.]+", "0", (a or "")[:24]), re.sub(r"[\d.]+", "0", (b or "")[:24])); shown[key] += 1
                if shown[key] > 2 or sum(shown.values()) > most: continue
                print(f"    #{receiver}({', '.join(t[:70] for t in texts)})  mac: {(a or 'ends')[:260]}  | dar: {'' if b == 'absent' else ''}{(b or 'ends')[:200]}")
            if at and len(at[2]) <= longest and not all(f[3] in ("absent",) for f in found): print("\n".join("      " + l for l in at[2]))


if __name__ == "__main__": main()
