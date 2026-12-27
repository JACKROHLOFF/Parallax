#!/usr/bin/env python3
"""unanswered.py TREE WRITTEN NEEDS [FRAMEWORK...]: methods of the generated frameworks (factory/objc/written) that are given a handler and never call it, where Darling has no method of its own.

compat/shape/silent.py asks this of Darling's source. The frameworks that the factory lays over it aren't in that source, so what they swallow was in no list. A program that waits for such a handler
waits for ever: no name is missing, nothing crashes, one line in the log.
TREE  Darling's source with our patches      WRITTEN  folder with factory/objc/written/*.tar.xz unpacked, a folder each      NEEDS  compat/demand/needs-*.tar.xz unpacked
A line each: apps that name the class and send the message, method, place, some apps. "!" in front: no app can get past it (Darling has no such method). JSON=file for programs."""
import collections, json, os, re, sys
from pathlib import Path

METHOD = re.compile(r"^([-+])\s*(\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)[^;{]*?)\{", re.M | re.S)
PART = re.compile(r"(\w*)\s*:\s*(\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))\s*(\w+)")
CLASS = re.compile(r"^@implementation\s+(\w+)", re.M)


def body(text, at):
    depth, i = 0, at
    while i < len(text):
        c = text[i]
        if c == '"':
            i += 1
            while i < len(text) and text[i] != '"': i += 2 if text[i] == "\\" else 1
        elif c == "{": depth += 1
        elif c == "}":
            depth -= 1
            if not depth: return text[at:i]
        i += 1
    return text[at:]


def methods(text):
    starts = [(m.start(), m[1]) for m in CLASS.finditer(text)]
    for m in METHOD.finditer(text):
        owner = next((c for at, c in reversed(starts) if at < m.start()), None)
        head = m[2][m[2].index(")") if False else 0:]
        rest = re.sub(r"^\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)", "", head).strip(); parts = PART.findall(rest)
        yield m[1], owner, "".join(f"{n}:" for n, _, _ in parts) or rest.split()[0] if rest else "", parts, m


def flat(x):
    if isinstance(x, dict):
        for k, v in x.items(): yield k; yield from flat(v)
    elif isinstance(x, list):
        for v in x: yield from flat(v)
    elif isinstance(x, str): yield x


def main():
    tree, written, needs, wanted = *map(Path, sys.argv[1:4]), set(sys.argv[4:])
    apps = {p.stem: set(flat(json.loads(p.read_text()))) for p in sorted(needs.rglob("*.json"))}
    rows, classes = [], set()
    for p in sorted(written.rglob("*.m*")):
        frame = p.relative_to(written).parts[0]
        if p.suffix not in (".m", ".mm") or wanted and frame not in wanted: continue
        text = re.sub(r"//[^\n]*", "", p.read_text(errors="replace"))
        for sign, owner, selector, parts, m in methods(text):
            blocks = [name for _, kind, name in parts if "^" in kind or re.search(r"(Handler|Block|Completion)\b", kind)]
            if not blocks or re.search(r"\badd|observe|^set[A-Z]|^init", selector): continue
            code = body(text, m.end() - 1)
            if any(re.search(rf"\b{b}\b", code) for b in blocks): continue
            rows.append([owner, sign, selector, f"{frame}/{p.name}:{text.count(chr(10), 0, m.start()) + 1}"]); classes.add(owner)
    own = set()  # what Darling's own source answers
    for p in (tree / "src").rglob("*.m*"):
        if p.suffix not in (".m", ".mm") or re.search(r"/(tests?|WebKit|dev-stubs)/", str(p)): continue
        text = p.read_text(errors="replace")
        if not classes.intersection(CLASS.findall(text)): continue
        own.update((o, s, n) for s, o, n, _, _ in methods(text) if o in classes)
    out = []
    for owner, sign, selector, place in rows:
        if (owner, sign, selector) in own: continue
        who = sorted(a for a, w in apps.items() if selector in w and f"_OBJC_CLASS_$_{owner}" in w)
        out.append({"apps": len(who), "method": f"{sign}[{owner} {selector}]", "where": place, "names": who})
    out.sort(key=lambda r: (-r["apps"], r["method"]))
    for r in out: print(r["apps"], r["method"], r["where"], " ".join(r["names"][:8]), sep="\t")
    print(f"{len(rows)} generated methods swallow a handler; Darling has {len(rows) - len(out)} of them itself, {len(out)} are left, {sum(r['apps'] > 0 for r in out)} of these sent by apps that link the class", file=sys.stderr)
    if os.environ.get("JSON"): Path(os.environ["JSON"]).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__": main()
