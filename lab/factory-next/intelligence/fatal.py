#!/usr/bin/env python3
"""fatal.py DARLING_RECORDING [MACOS_RECORDING] [RESULT.json]: the last things that an app was told before it ended, and what macOS said there. No knowledge of any class; nothing is chosen by hand.

A program that ends itself (a Swift trap, a failed assertion) does so because of something it was just told. The answers that count are the last ones, they come from the system, and most often the wrong one is "nothing" where
macOS gave something. Such answers can't be handed to the app by seam/teach.h, since an object can't be written down; so the experiment with macOS's answers can't find them, and this does.

Prints, best suspect first: how many calls before the end, what was asked, what was answered here and there. A suspect is no proof: prove.py makes the trial."""
import difflib, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parent.parent
sys.path[:0] = [str(DEV / "seam")]; sys.dont_write_bytecode = True
import seam

EMPTY = {"nil", "0", "NO", "@0", '""', "array0()", "dictionary0()", "set0()"}


def key(r, c, deep=False):
    sign = "+" if c.who.startswith("+") else ""
    k = (c.kind, sign + r.public(c.who.replace("super ", "").lstrip("+")) if c.kind == "m" else c.who if c.kind == "c" else "", c.name)
    return k + tuple(c.values) if deep else k


def told(c):
    return "never came back" if c.back is None else " ".join(c.back)


def last_run(r, path):
    """The calls of the run that ended: a recording may hold several starts, and only the last calls of the first one count"""
    text = seam.text_of(path); n = 0
    for line in text.split("\n"):
        if line.startswith("R\t") and n: break
        n += line[:2] in ("m\t", "c\t", "f\t", "w\t")
    return r.calls[:n]


def suspects(here_path, there_path=None, back=400):
    here = seam.Record(here_path); calls = last_run(here, here_path); tail = calls[-back:]; out = []
    if there_path:
        there = seam.Record(there_path); a = [key(here, c) for c in calls]; b = [key(there, c) for c in there.calls[:len(calls) * 3 + 2000]]
        pair = {}; last = None
        for i, j, n in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks() if len(a) * len(b) < 4e8 else []:
            for k in range(n): pair[i + k] = j + k; last = (i + k, j + k)
        asked = {}
        for c in there.calls: asked.setdefault(key(there, c, True), []).append(told(c))
        for i, c in enumerate(calls[-back:], len(calls) - len(tail)):
            if c.kind == "c": continue
            mine = told(c); theirs = told(there.calls[pair[i]]) if i in pair else None; same = asked.get(key(here, c, True))
            if c.back is None and "no such method" in c.values: theirs = theirs or "(has this method)"
            elif same and mine not in same: theirs = same[0]  # the very same question, wherever it was asked
            elif theirs is None or seam_alike(here, there, mine, theirs): continue
            score = 1 / (1 + (len(calls) - 1 - i)) * (3 if mine in EMPTY or mine.startswith("nil") else 1) * (2 if c.back is None else 1) * (4 if "no such method" in c.values else 1)
            out.append((score, len(calls) - 1 - i, str(c)[:200], mine[:120], theirs[:120]))
        after = [str(c)[:160] for c in there.calls[last[1] + 1:last[1] + 6]] if last else []
        return sorted(out, reverse=True), len(calls), [str(c)[:160] + " -> " + told(c)[:80] for c in calls[-4:]], after
    for i, c in enumerate(tail, len(calls) - len(tail)):
        if c.kind != "c" and (told(c) in EMPTY or c.back is None): out.append((1 / (1 + len(calls) - 1 - i), len(calls) - 1 - i, str(c)[:200], told(c)[:120], "?"))
    return sorted(out, reverse=True), len(calls), [str(c)[:160] + " -> " + told(c)[:80] for c in calls[-4:]], []


def seam_alike(here, there, a, b):
    if a == b: return True
    if (a in EMPTY) != (b in EMPTY): return False
    kind = lambda r, x: re.sub(r"<(\+?[^>\s]+)[^>]*>", lambda m: "<" + r.public(m[1]) + ">", x)
    a, b = kind(here, a), kind(there, b)
    if a == b: return True
    if a[:1] == "<" and b[:1] == "<": return True  # another private class of the same kind says nothing
    if a[:1] == "{" and b[:1] == "{" and "nil" not in a + b: return True  # places and sizes: they differ everywhere and end nobody
    return bool(re.fullmatch(r"-?[\d.e+-]+", a) and re.fullmatch(r"-?[\d.e+-]+", b))  # numbers of layouts and handles: too many to be suspects


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    found, n, end, after = suspects(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print(f"{n} calls until the end. The last ones:"); [print("   ", e) for e in end]
    if after: print("macOS went on with:"); [print("   ", e) for e in after]
    print("suspects:")
    for score, before, what, mine, theirs in found[:6]: print(f"  {score:.3f}  {before} before the end: {what}\n         here {mine}   macOS {theirs}")
