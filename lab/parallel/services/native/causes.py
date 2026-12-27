#!/usr/bin/env python3
"""causes.py FOLDER [HOW_MANY] [faults]: adds up what KINDS=FOLDER replay-all.sh collected: every wrong answer of every framework, sorted by what kind of answer macOS gave and what kind came here. A line that spans many frameworks is one rule of
the factory's writer, not many faults. The number is an upper bound of what the rule can win: an answer can be wrong in more than one place, and only the first is counted.
With "faults": the single ones instead, a value or a method of one class, the most costly first, with the commonest example."""
import collections, json, sys
from pathlib import Path
if sys.argv[3:] == ["faults"]:
    every = sorted((json.loads(l) for f in Path(sys.argv[1]).glob("*.faults") for l in f.read_text().splitlines()), key=lambda x: -x[1])
    whole = len(every); every = [x for x in every if x[5] != '"nothing"']; some = every[:int(sys.argv[2])]
    print(whole - len(every), "values aren't there at all (mostly those of a class above that is Darling's own) and are left out;", len(every), "values or methods answer", sum(x[1] for x in every), "times otherwise than macOS; these", len(some), "do so", sum(x[1] for x in some), "times\nanswers\tframework\tclass\tvalue or method\tmacOS\there")
    for name, n, *k in some: print(n, name, *k, sep="\t")
    sys.exit()
count, where = collections.Counter(), collections.defaultdict(collections.Counter)
for f in Path(sys.argv[1]).glob("*.jsonl"):
    for l in f.read_text().splitlines(): name, n, *k = json.loads(l); count[tuple(k)] += n; where[tuple(k)][name] += n
away = sum(n for k, n in count.items() if k[3] in ("no class", "no object"))   # its class is Darling's own, not the factory's, or in no framework yet: no fault of a rule
for k in [k for k in count if k[3] in ("no class", "no object")]: del count[k]
print(sum(count.values()), "wrong answers in", len(count), "kinds, and", away, "to which there is no class here\nanswers\tframeworks\task\twhere\tmacOS\there\tmost in")
for k, n in count.most_common(int(sys.argv[2]) if len(sys.argv) > 2 else 40): print(n, len(where[k]), *k, ", ".join(f"{a} {b}" for a, b in where[k].most_common(3)), sep="\t")
