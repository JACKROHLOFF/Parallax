#!/usr/bin/env python3
"""hold_first.py [--write] FILE|FOLDER|ARCHIVE.tar.xz...: setters that let go of the old object before they keep the new one.

    [_view release]; _view = [view retain];

works until somebody sets what is there already (window.contentView = window.contentView, or a value that only the old one kept alive): then the object is gone before it is kept, and the program ends sometime later, somewhere else.
Told are the places where the new value is an argument of the method and nothing around it compares the two; --write turns them into Cocotron's own way: view = [view retain]; [_view release]; _view = view;
What macOS does with every property: compat/asked/set-to-itself.m (none loses its object)."""
import io, re, sys, tarfile
from pathlib import Path

PAIR = re.compile(r"(?P<in>[ \t]*)\[(?P<old>\w+(?:\([^()\n]*\))?(?:->\w+)?) release\];(?P<gap>\s*?\n[ \t]*)(?P=old) = \[(?P<new>\w+) (?P<how>retain|copy|mutableCopy)\];")
HEAD = re.compile(r"^[-+] ?\([^{;]*", re.M)


def mend(text):
    """(the text repaired, [(line, old, new)])"""
    heads, out, at, found = [m for m in HEAD.finditer(text)], [], 0, []
    for m in PAIR.finditer(text):
        head = next((h for h in reversed(heads) if h.start() < m.start()), None)
        if not head or not re.search(r"\)\s*" + m["new"] + r"\b", head[0]): continue
        body = text[head.end():m.start()]
        if re.search(r"(?:if|while) ?\([^{;]*(?:==|!=|isEqual)[^{;]*\b" + m["new"] + r"\b|(?:if|while) ?\([^{;]*\b" + m["new"] + r"\b[^{;]*(?:==|!=)\s*(?!nil|NULL|0\b)", body): continue
        if re.search(r"\b" + m["new"] + r" = \[+" + m["new"] + r" (?:retain|copy)", body): continue
        found.append((text[:m.start()].count("\n") + 1, m["old"], m["new"]))
        i, n = m["in"], m["new"]
        if "^" in body:  # inside a block the argument can't be written
            out += [text[at:m.start()], f"{i}id was = {m['old']};\n{i}{m['old']} = [{n} {m['how']}];\n{i}[was release];"]; at = m.end(); continue
        out += [text[at:m.start()], f"{i}{n} = [{n} {m['how']}];\n{i}[{m['old']} release];\n{i}{m['old']} = {n};"]
        at = m.end()
    return "".join(out) + text[at:], found


def main(args):
    write, total = "--write" in args, 0
    for a in (Path(x) for x in args if x != "--write"):
        if a.name.endswith(".tar.xz"):
            parts, changed = [], 0
            with tarfile.open(a) as t:
                for m in t.getmembers():
                    data = t.extractfile(m).read() if m.isfile() else b""
                    if m.name.endswith((".m", ".mm")):
                        new, found = mend(data.decode())
                        for f in found: print(f"{a.name}:{m.name}:{f[0]} {f[1]} = {f[2]}")
                        if found: data, changed = new.encode(), changed + len(found)
                        m.size = len(data)
                    parts.append((m, data))
            total += changed
            if write and changed:
                with tarfile.open(a, "w:xz") as t:
                    for m, data in parts: t.addfile(m, io.BytesIO(data) if m.isfile() else None)
            continue
        for f in sorted(a.rglob("*.m*")) if a.is_dir() else [a]:
            if f.suffix not in (".m", ".mm") or not f.is_file() or re.search(r"/(tests|WebKit|swift|OpenSwiftUI)/", str(f)): continue
            text = f.read_text(encoding="utf-8", errors="surrogateescape"); new, found = mend(text)
            for x in found: print(f"{f}:{x[0]} {x[1]} = {x[2]}")
            total += len(found)
            if write and found: f.write_text(new, encoding="utf-8", errors="surrogateescape")
    print(f"{total} places{' repaired' if write else ''}")


if __name__ == "__main__": main(sys.argv[1:])
