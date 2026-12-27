#!/usr/bin/env python3
"""What macOS never gives back mustn't go away here. An application that keeps such an object without holding on to it is wrong and never notices on macOS; here it dies of it, by luck and in ever different places
(DeSmuME and its "1.00x", 26 December 2026). The teacher is macOS: the recordings say of what class each answer was, and in some of them which object it was.

  forgiven.py mine                what macOS handed out that never goes away: classes that sit in the pointer, and makers without arguments that gave every caller the same object -> forgiven.tsv
  forgiven.py program FILE        the question as a program: each of these once, and is it still there when the pool is empty?
  forgiven.py run STATE PARTS     asks a Darling (laws.py's way); each line GONE is a finding

Not known from this: whether macOS gives an object back much later (a cache that is emptied). A maker that needs a running application or arguments isn't asked, except colours and strings, whose arguments the recordings give."""
import json, lzma, re, subprocess, sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path
HERE = Path(__file__).resolve().parent; DEV = HERE.parent.parent; REFERENCE = DEV / "farm/reference"; TABLE = HERE / "forgiven.tsv"
IN_THE_POINTER = re.compile(r"Tagged(Pointer|Date|Type)|TaggedPointerColor|^__NSCFConstant|^NSConstant|^_NSStatic_")


def recordings():
    blind = set((REFERENCE / "BLIND").read_text().split("#")[0].split())
    return [p for p in sorted(REFERENCE.glob("seam-unseen-*/*.txt.xz")) if p.parent.name.split("-")[-1] not in blind]


def one(p):
    """(class, selector, arguments) -> [calls, answers in the pointer, {which object}] of one application"""
    out, waiting, text = {}, {}, {}
    for l in lzma.open(p, "rt", errors="replace"):
        f = l.rstrip("\n").split("\t")
        if f[0] == "m" and len(f) > 5 and f[4][:1] == "+" and f[4][1:3] in ("NS", "UT", "CI", "CA"): waiting[f[1]] = (f[4][1:].split("\2")[0], f[5], "\t".join(f[6:]))
        elif f[0] == "=" and len(f) > 2 and (w := waiting.pop(f[1], None)) and (m := re.match(r"<(\w+)(?:\x02([0-9a-f]+))?", f[2])):
            e = out.setdefault(w, [0, 0, set(), set()]); e[0] += 1; e[1] += bool(IN_THE_POINTER.search(m[1])); e[3].add(m[1])
            if m[2]: e[2].add(m[2])
        elif f[0] == "m" and len(f) > 5 and f[4].split("\2")[0] == "NSTaggedPointerString" and f[5] in ("UTF8String", "copy", "description", "cString", "mutableCopy"): text[f[1]] = 1
        elif f[0] == "=" and len(f) > 2 and text.pop(f[1], None) and (m := re.match(r'"([ !#-\[\]-~]+)"', f[2])):
            out.setdefault(("NSString", "stringWithFormat:", m[1]), [0, 0, set(), {"NSTaggedPointerString"}])[0] += 1; out["NSString", "stringWithFormat:", m[1]][1] += 1
    return out


def mine():
    calls, inside, apps, same, other, classes = Counter(), Counter(), Counter(), Counter(), Counter(), defaultdict(Counter); files = recordings()
    with Pool(4) as pool:
        for found in pool.imap_unordered(one, files, 8):
            for k, (n, t, ids, cls) in found.items():
                if k[2] and k[0] != "NSString" and not (k[0] == "NSColor" and re.search(r"(White|green:blue):alpha:$", k[1]) and "Name" not in k[1]): continue
                calls[k] += n; inside[k] += t; apps[k] += 1; classes[k].update(cls)
                if n > 1 and ids: (same if len(ids) == 1 else other)[k] += 1
    rows = []
    for k, n in calls.items():
        # What is made anew is never the same twice (separatorItem: 0 of 245 applications); what is shared is it in a good part of them, not in all: a recording numbers objects by address, and starts again with a second process
        shared = same[k] and (not other[k] or same[k] >= 3 and same[k] >= 0.15 * (same[k] + other[k]))
        why = "in the pointer" if inside[k] == n else f"shared: the same in {same[k]} of {same[k] + other[k]} applications" if shared else None
        if why: rows.append("\t".join([k[0], k[1], k[2].replace("\t", " "), str(apps[k]), str(n), classes[k].most_common(1)[0][0], why]))
    print("not the same twice in one application:", ", ".join(f"{k[0]} {k[1]} ({other[k]} against {same[k]})" for k, _ in other.most_common(400) if not k[2] and not (same[k] >= 3 and same[k] >= 0.15 * (same[k] + other[k])))[:1000])
    TABLE.write_text("\n".join(sorted(rows)) + "\n"); print(len(files), "recordings:", len(rows), "makers whose object never goes away;", sum(1 for r in rows if "\t\t" in r), "without arguments;", len(calls), "seen")


def program(to):
    ask = []
    for r in TABLE.read_text().splitlines():
        cls, sel, args, *_ = r.split("\t")
        if cls == "NSString": ask.append(f'\tASK("+[NSString stringWithFormat:] {args.replace("%", "%%")}", [NSString stringWithFormat:@"%s", "{args}"]);')
        elif args:
            v = args.split(" "); parts = sel.split(":")[:-1]
            if len(v) != len(parts) or not all(re.fullmatch(r"-?[\d.]+(e-?\d+)?", x) for x in v): continue
            # the recording writes nine digits; a 255th is meant as one
            whole = lambda x: next((f"{round(float(x) * n)}.0/{n}" for n in (1, 255, 200) if f"{round(float(x) * n) / n:.9g}" == f"{float(x):.9g}"), x)
            ask.append(f'\tASK("+[{cls} {sel}] {args}", [NSColor {" ".join(f"{p}:{whole(x)}" for p, x in zip(parts, v))}]);')
        elif re.fullmatch(r"\w+", sel) and sel not in ("new", "alloc", "class", "superclass", "sharedApplication"): ask.append(f'\tASK("+[{cls} {sel}]", give("{cls}", "{sel}"));')
    Path(to).write_text((HERE / "laws/forgiven.head.m").read_text().replace("//ASK\n", "\n".join(sorted(set(ask))) + "\n"))
    print(len(set(ask)), "questions", file=sys.stderr)


if __name__ == "__main__":
    if sys.argv[1] == "mine": mine()
    elif sys.argv[1] == "program": program(sys.argv[2])
