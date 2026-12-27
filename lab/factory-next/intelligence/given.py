#!/usr/bin/env python3
"""given.py: which object does a program hold between +alloc and -init..., on macOS and here? A program can see it: some go on with the pointer that alloc gave them although init may return another one, some ask its class.
macOS hands out placeholders for some classes and the object itself for others; a class of ours that does it the other way round breaks such programs (xbar: a title whose text never arrives).
  given.py learn                 from the open recordings of macOS into given.json: {class of what init returned: {class of what init was sent to: [programs, times]}}
  given.py otherwise RESULTS...  where recordings of Darling differ, the classes that most programs make first"""
import collections, json, lzma, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; STORE = HERE / "given.json"
plain = lambda s: s.strip("<>").split("\x02")[0]  # what follows is the number of the object


def seen(files):
    """{(what was made, how it is said: "same" or the class of the placeholder): [programs, times]}, by the class that the program asked for"""
    got = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
    for f in files:
        c, open_, kinds = collections.Counter(), {}, {}
        try:
            for l in lzma.open(f, "rt", errors="replace"):
                p = l.rstrip("\n").split("\t")
                if p[0] == "K" and len(p) > 1: kinds[p[1]] = p[1:]
                elif p[0] == "m" and len(p) > 5 and p[5].startswith("init") and not p[4].startswith(("super ", "+")): open_[p[1]] = p[4]
                elif p[0] == "=" and len(p) > 2 and p[1] in open_: c[open_.pop(p[1]), p[2]] += 1
        except (OSError, EOFError, lzma.LZMAError): pass
        one = collections.Counter()
        for (to, back), n in c.items():
            t = plain(to); public = next((k for k in kinds.get(t, [t]) if re.match(r"(NS|CA|CI|UI|WK|AV|MK|MTL|CB|CL)[A-Z]", k) and "Concrete" not in k and "Placeholder" not in k), None)
            if public and re.match(r"_*(NS|CA|CI|UI|WK|AV|MK|MTL|CB|CL|CF)", t) and "." not in t: one[public, t] += n  # a program's own classes are its own
        for (public, t), n in one.items(): got[public][t][0] += 1; got[public][t][1] += n
    return {c: dict(sorted(w.items(), key=lambda x: -x[1][0])) for c, w in got.items()}


if __name__ == "__main__":
    if sys.argv[1:] == ["learn"]:
        sys.path[:0] = [str(HERE)]; import experiment
        s = seen(list(experiment.recordings().values())); STORE.write_text(json.dumps(s, indent=0, sort_keys=True)); print(len(s), "classes")
    elif sys.argv[1:2] == ["otherwise"]:
        mac = json.loads(STORE.read_text()); here = seen([f for d in sys.argv[2:] for f in Path(d).glob("*.seam.txt.xz")]); many = lambda w: sum(n for n, _ in w.values())
        print(len(here), "classes here,", len(set(here) & set(mac)), "of them seen on macOS")
        for c in sorted(set(mac) & set(here), key=lambda c: -many(mac[c])):
            if new := set(here[c]) - set(mac[c]): print(f"{many(mac[c]):4} programs on macOS  {c}: {', '.join(list(mac[c])[:4])}   here also {', '.join(sorted(new))}")
    else: sys.exit(__doc__)
