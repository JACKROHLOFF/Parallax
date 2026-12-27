#!/usr/bin/env python3
"""silent.py DARLING-SOURCE: methods and functions that are given a completion handler and never do anything with it.

A program that waits for such a handler waits for ever, and nothing says so: no crash, no message, a button that does nothing. Found by reading Darling's source: the parameter is a
block, its name or the last part of the selector says that it is called when something is over, and the body never names it. Placeholder classes answer by themselves
(Foundation/DarlingStubAnswer.m) and are not in the list. With --needs FOLDER... (lists of what real apps ask for, demand/needs) the ones that apps send come first, with their number.
"""
import argparse, collections, json, re, sys
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("source", type=Path)
parser.add_argument("--needs", nargs="*", type=Path, default=[])
parser.add_argument("--all", action="store_true", help="also handlers for events, not only for the end of something")
args = parser.parse_args()

METHOD = re.compile(r"^[-+]\s*\([^;{]*?\{", re.M | re.S)
PART = re.compile(r"(\w*)\s*:\s*(\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))\s*(\w+)")
ENDS = re.compile(r"completion|reply|resulthandler|handler$|callback", re.I)
SKIP = re.compile(r"/(tests?|test|WebKit/Source|LayoutTests|third_party|examples?)/")


def body(text, at):
    """The text from the brace at `at` to the one that closes it; strings and comments don't count."""
    depth, i, n = 0, at, len(text)
    while i < n:
        c = text[i]
        if c == '"' or c == "'":
            i += 1
            while i < n and text[i] != c:
                i += 2 if text[i] == "\\" else 1
        elif text.startswith("//", i):
            i = text.find("\n", i)
            if i < 0:
                return text[at:]
        elif text.startswith("/*", i):
            i = text.find("*/", i) + 1
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if not depth:
                return text[at:i + 1]
        i += 1
    return text[at:]


asked = collections.Counter()
for folder in args.needs:
    for f in folder.glob("*.json"):
        words = set()

        def walk(x):
            if isinstance(x, dict):
                for k, v in x.items():
                    walk(k), walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
            elif isinstance(x, str):
                words.add(x)

        walk(json.loads(f.read_text()))
        asked.update(words)

found = []
for path in args.source.rglob("*.m*"):
    if path.suffix not in (".m", ".mm") or SKIP.search(str(path)):
        continue
    text = path.read_text(errors="replace")
    if "ompletion" not in text and "andler" not in text and "reply" not in text:
        continue
    for m in METHOD.finditer(text):
        head = m.group()[:-1]
        if "^" not in head and "Handler" not in head and "Block" not in head and "completion" not in head.lower():
            continue
        parts = PART.findall(head[head.index(")") + 1:])
        if not parts:
            continue
        selector = "".join(f"{name}:" for name, _, _ in parts)
        name, kind, parameter = parts[-1]
        if "^" not in kind and not re.search(r"(Handler|Block|Completion)\b", kind):
            continue
        if not (args.all or ENDS.search(name) or ENDS.search(parameter)) or re.search(r"\badd|observe|^set[A-Z]", selector):
            continue
        inside = body(text, m.end() - 1)
        plain = re.sub(r"//[^\n]*|/\*.*?\*/", "", inside, flags=re.S)
        if re.search(rf"\b{parameter}\b", plain) or "forwardInvocation" in plain or "NSInvalidAbstractInvocation" in plain:
            continue
        classes = re.findall(r"^@implementation\s+(\w+)", text[:m.start()], re.M)
        found.append((asked[selector], f"{head.strip()[0]}[{classes[-1] if classes else '?'} {selector}]", path.relative_to(args.source), text.count("\n", 0, m.start()) + 1))

for apps, what, where, line in sorted(found, key=lambda f: (-f[0], f[1])):
    print(f"{apps}\t{what}\t{where}:{line}")
print(f"{len(found)} are given a handler and never call it, {sum(1 for f in found if f[0])} of them are sent by real apps", file=sys.stderr)
