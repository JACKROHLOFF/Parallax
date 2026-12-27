#!/usr/bin/env python3
"""slips.py GROUP ANSWERS: does our list of calls (survey_open.py) number them as the one did with which genuine macOS was asked (macos/GROUP.tsv.xz)? Where it doesn't, says between which two methods
the other list has more calls, or fewer. The answers themselves tell: Darling and macOS agree on most, so where the numbers slip, agreement stops, and a few numbers further on it is there again.
A rare answer says much, "0" says little. Nothing is written when nothing slips."""
import collections, lzma, math, re, sys
from pathlib import Path
here = Path(__file__).resolve().parent
group, answers = sys.argv[1:3]
strip = lambda s: re.sub(r"0x[0-9a-f]+|/[\w./-]*/", "*", s)
load = lambda text: dict((int(a), strip(b)) for a, b in (l.split("\t", 1) for l in text.splitlines() if "\t" in l))
mac = load(lzma.open(here / f"macos/{group}.tsv.xz").read().decode("utf-8", "replace")); dar = load(Path(answers).read_text(errors="replace"))
blocks = []
for line in Path(answers.rsplit("-", 1)[0] + ".cases").read_text().splitlines():
    n, cls, sign, selector, *_ = line.split("\t")
    if not blocks or blocks[-1][0] != (cls, sign, selector): blocks.append([(cls, sign, selector), int(n), 0])
    blocks[-1][2] += 1
seen = collections.Counter(mac.values()); total = sum(seen.values())
worth = {v: min(math.log(total / c), 6) for v, c in seen.items()}
low, high, change = -60, max(max(mac) - max(dar), 0) + 60, 22.0
score, back = [0.0 if o == 0 else -change for o in range(low, high)], []
for key, start, length in blocks:
    best = max(range(len(score)), key=score.__getitem__); row, new = [], []
    for i, o in enumerate(range(low, high)):
        stay = score[i] >= score[best] - change
        row.append(i if stay else best); s = score[i] if stay else score[best] - change
        for n in range(start, start + length):
            a = dar.get(n)
            if a is not None and mac.get(n + o) == a: s += worth[a]
        new.append(s)
    score = new; back.append(row)
i = max(range(len(score)), key=score.__getitem__); way = []
for row in reversed(back): way.append(i); i = row[i]
way.reverse(); last = 0; found = 0
for k, i in enumerate(way):
    if i + low != last:
        a, b = blocks[k - 1][0] if k else ("", "", "the start"), blocks[k][0]
        print(f"{i + low - last:+4}  between {a[1]}[{a[0]} {a[2]}] and {b[1]}[{b[0]} {b[2]}]   macOS: {' | '.join(mac.get(n, '-')[:28] for n in range(blocks[k][1] + last, blocks[k][1] + min(max(i + low, last), last + 6)))}")
        last = i + low; found += 1
end = max(mac) - (max(dar) + last)
# A few slips that cancel each other out are chance: a class where Darling's answers are often other ones than macOS's.
print(f"{group}: {found} slips; at the end {len(mac)} calls there, {blocks[-1][1] + blocks[-1][2]} here, {end} of them after the last")
