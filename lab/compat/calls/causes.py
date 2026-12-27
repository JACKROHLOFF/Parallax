#!/usr/bin/env python3
"""causes.py GROUP: which single difference explains the most answers. Every changed property of a call ("cellSize=...") and every whole answer is compared by itself;
   shown is how many answers would be macOS's if only this one thing were right, and how many it is part of.
   causes.py appkit    (after cloud/truth.sh; TOP=40)"""
import collections, lzma, os, re, sys
from pathlib import Path
here = Path(__file__).resolve().parent; sys.path.insert(0, str(here))
group = sys.argv[1]; arch = os.environ.get("ARCH", "x86_64")
source = (here / "against.py").read_text()
space = {"re": re}; exec(source[source.index("OUTSIDE = ["):source.index("def lines")], space)


def clean(s):
    for pattern, word in space["OUTSIDE"]:
        s = pattern.sub(word, s)
    return s


def load(text):
    return {n: clean(a) for n, a in (line.split("\t", 1) for line in text.splitlines() if "\t" in line)}


def parts(answer):
    if not answer.startswith("void "):
        return None
    return dict(p.split("=", 1) if "=" in p else (p, "") for p in re.split(r"; (?=\w+=)", answer[5:]) if p)


place = Path(os.environ["LAB"]) / "scratch/truth"
mac, ours = load(lzma.open(here / f"macos/{group}.tsv.xz").read().decode("utf-8", "replace")), load((place / f"{group}-{arch}.tsv").read_text(errors="replace"))
alone, part, example = collections.Counter(), collections.Counter(), {}
WORDS = re.compile(r"<\w+[^<>]*>|\{\{[^{}]*\} \{[^{}]*\}\}|\{[^{}]*\}")
for line in (place / f"{group}.cases").read_text().splitlines():
    n, cls, sign, selector, *_ = line.split("\t")
    a, b = mac.get(n, ""), ours.get(n, "")
    if a == b or not a:
        continue
    x, y = parts(a), parts(b)
    causes = set()
    if x is not None and y is not None:
        for k in x.keys() | y.keys():
            if x.get(k) != y.get(k):
                causes.add(f"{k}: " + ("not changed here" if k not in y else "changed only here" if k not in x else "other value"))
    elif b in ("absent", "no class", "no receiver", "") or b.startswith(("raises", "ends", "other arguments")):
        causes.add(f"{cls}: {b.split(' ')[0] or 'no answer'}")
    else:
        p, q = WORDS.findall(a), WORDS.findall(b)
        if len(p) == len(q) and WORDS.sub("*", a) == WORDS.sub("*", b):
            causes |= {f"{s[:46]} here {t[:46]}" for s, t in zip(p, q) if s != t}
        else:
            causes.add(f"{cls} {sign}{selector}")
    for c in causes:
        part[c] += 1; example.setdefault(c, f"{cls} {sign}{selector}: {a[:70]} | {b[:70]}")
    if len(causes) == 1:
        alone[causes.pop()] += 1
for c, n in sorted(part.items(), key=lambda i: (-alone[i[0]], -i[1]))[:int(os.environ.get("TOP", 40))]:
    print(f"{alone[c]:5} alone {n:5} in all  {c}\n                         {example[c]}")
