#!/usr/bin/env python3
"""hollow.py [N] [MODULE...]: which functions of our generated Swift frameworks are there by name only (they call _unfinished and give a neutral answer), ordered by how many surveyed apps ask for them.
A Mac or any computer with swift-demangle; nothing is run. NEEDS=FOLDER: the surveys (compat/demand, one APP.json each; otherwise the packed ones of compat/demand). OUT=FILE: all of them as a table.

An app gets a wrong answer from such a function without a word, and often stops later at another place (VimR stopped because Scanner.scanUInt64 gave nil). So these are to be written by hand first, from the top."""
import collections, json, os, re, shutil, subprocess, sys, tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
C_NAMES = {"Scanner": "NSScanner"}  # Swift's name of an Objective-C class; others are found without the NS in front


def surveys():
    if os.environ.get("NEEDS"):
        for p in sorted(Path(os.environ["NEEDS"]).glob("*.json")): yield p.stem, json.loads(p.read_text())
        return
    packed = sorted((HERE.parent.parent / "compat/demand").glob("needs-*.tar.xz"))[-1]
    with tarfile.open(packed) as t:
        for m in t:
            if m.name.endswith(".json"): yield Path(m.name).stem, json.load(t.extractfile(m))


def names(need):
    for kind in ("hard", "weak", "soft"):
        for of in (need.get(kind) or {}).values(): yield from (n for n in of if n.startswith("_$s"))


def labels(text, at):
    """The argument labels of the brackets that open at `at`: ("representation", "_")."""
    depth, piece, all_ = 0, "", []
    for i in range(at, len(text)):
        c = text[i]
        if c in "([{<" : depth += 1
        elif c in ")]}" or c == ">" and text[i - 1] != "-": depth -= 1
        if depth == 1 and c not in "([{<" or depth > 1 or depth == 1 and i > at: piece += c if not (depth == 1 and c == ",") else ""
        if depth == 1 and c == "," or depth == 0:
            if piece.strip(): all_.append(re.sub(r"@\w+(\([^)]*\))? +", "", piece.strip()))
            piece = ""
        if depth == 0: break
    return tuple((re.match(r"(\w+)[^:(\[]*:", x) or [0, "_"])[1] for x in all_)


def places(text):
    """Type.member of a demangled name, without generics, modules and what a member returns."""
    text = re.sub(r"^(?:dispatch thunk of |method descriptor for |static |protocol witness for |opaque type descriptor for |<<[^>]*>> |property descriptor for )*", "", text)
    text = re.sub(r"\(extension in \w+\):", "", text)
    while re.search(r"<[^<>]*>", text): text = re.sub(r"<[^<>]*>", "", text)
    head = re.split(r"[(:]| -> ", text, maxsplit=1)[0].strip()
    parts = [p for p in head.split(".") if p]
    if parts and parts[-1] in ("getter", "setter", "modify", "read"): parts.pop()
    parts = [p[2:] if re.match(r"NS[A-Z]", p) else p for p in parts]
    name = ".".join(parts[1:]) if len(parts) > 1 else head
    return name, labels(text, len(re.split(r"[(:]| -> ", text, maxsplit=1)[0])) if re.match(r"[^:]*?\(", text) else ()


def main():
    most = int(sys.argv[1]) if sys.argv[1:] and sys.argv[1].isdigit() else 60; only = [a for a in sys.argv[1:] if not a.isdigit()]
    asked = collections.defaultdict(set); apps = 0
    for app, need in surveys():
        apps += 1
        for n in names(need): asked[n].add(app)
    tool = [shutil.which("swift-demangle")] if shutil.which("swift-demangle") else ["xcrun", "swift-demangle"]
    order = sorted(asked); said = subprocess.run([*tool, "--compact"], input="\n".join(n[1:] for n in order), capture_output=True, text=True).stdout.splitlines()
    by = collections.defaultdict(lambda: (set(), set()))
    for n, s in zip(order, said):
        of = re.search(r"\(extension in (\w+)\)", s)
        for module in {of[1]} if of else set(re.findall(r"\b([A-Z_]\w+)\.", s)[:1]) | {s.split(".")[0].split(" ")[-1]}: by[module, places(s)][0].update(asked[n]); by[module, places(s)][1].add(s)
    table = []
    for p in sorted((HERE / "written").glob("*.tar.xz")):
        module = p.name[:-7]
        if only and module not in only: continue
        with tarfile.open(p) as t: text = "".join(t.extractfile(m).read().decode() for m in t if m.name.endswith(".swift"))
        declared = [(m.start(), m.end()) for m in re.finditer(r"\b(?:func [^\s(<]+|init[?!]?|subscript)\s*(?:<[^{]*?>)?\(", text)]; k = -1; seen = set()
        for m in re.finditer(r'_unfinished\("([^"]*)"\)', text):
            while k + 1 < len(declared) and declared[k + 1][0] < m.start(): k += 1
            member = m[1].split(".")[-1]; head = text[declared[k][0]:declared[k][1]] if k >= 0 else ""
            of = labels(text, declared[k][1] - 1) if member in head and "var " not in text[declared[k][1]:m.start()] else ()
            what = m[1] + (f"({''.join(x + ':' for x in of)})" if of else "")
            if what in seen: continue
            seen.add(what); key = ".".join(re.sub(r"^NS(?=[A-Z])", "", x) for x in m[1].split("(")[0].split("."))
            who, how = by.get((module, (key, of)), (set(), set())); table.append((len(who), module, what, sorted(who), sorted(how)))
    table.sort(key=lambda r: (-r[0], r[1], r[2])); wanted = [r for r in table if r[0]]
    print(f"{len(table)} functions of {len(set(r[1] for r in table))} modules are there by name only; {len(wanted)} of them are asked for by {len(set(a for r in wanted for a in r[3]))} of {apps} surveyed apps")
    for n, module, what, who, how in wanted[:most]: print(f"{n:4} {module}: {what}   {' '.join(who[:3])}   {how[0][:150]}")
    if os.environ.get("OUT"): Path(os.environ["OUT"]).write_text("".join(f"{n}\t{m}\t{w}\t{' '.join(a)}\t{' | '.join(h)}\n" for n, m, w, a, h in wanted))


if __name__ == "__main__": main()
