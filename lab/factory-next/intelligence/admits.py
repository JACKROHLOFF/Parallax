#!/usr/bin/env python3
"""admits.py: the holes that Darling's source admits itself (#warning, TODO, "not implemented", "for now"...), ranked by how many apps ask that very method on genuine macOS.
No run and no comparison needed: what is known to be missing is laid beside what 487 apps were recorded asking (norms.json.xz).

  admits.py SOURCE [MOST]

A method counts as admitting if the words stand inside its body (or in a function of the same file that it calls). Many admissions are harmless or out of date: a list to read from the top,
not a list of faults."""
import collections, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE)]; sys.dont_write_bytecode = True
WORDS = re.compile(r"#\s*warning|\bTODO\b|\bFIXME\b|\bXXX\b|\bunimplemented\b|\bUnimplemented\w*|not (?:yet )?implemented|isn't implemented|\bstub(?:bed)?\b|\bfor now\b|does nothing yet|not supported yet|incomplete", re.I)
DIRS = ("external/cocotron", "external/foundation/src", "external/corefoundation", "private-frameworks", "frameworks")


def bodies(text):
    """(name, first line, body) of the methods and functions of a file, by their braces at the margin"""
    import whence
    lines, cls, i = text.split("\n"), None, 0
    while i < len(lines):
        line = lines[i]
        if m := whence.CLASS.match(line): cls = m[2] if m[1] == "implementation" else None
        method = cls and re.match(r"^\s{0,3}[-+]\s*(?:\(|[A-Za-z_])", line); function = not method and whence.FUNCTION.match(line) and not line.startswith((" ", "\t", "}"))
        if method or function:
            head, k = line, i
            while "{" not in head and ";" not in head and k - i < 12 and k + 1 < len(lines): k += 1; head += "\n" + lines[k]
            if "{" in head:
                end = k
                if not re.search(r"\}\s*$", lines[k]) or head.count("{") != head.count("}"):
                    while end + 1 < len(lines) and not re.match(r"^\}", lines[end + 1]): end += 1
                    end += 1
                name = f"{line.strip()[0]}[{cls} {whence.selector(head.split('{')[0].strip()[1:])}]" if method else whence.FUNCTION.match(line)[1]
                yield name, i + 1, "\n".join(lines[i:end + 1]); i = end
        i += 1


def main(source, most=60):
    import norms
    root = Path(source).resolve(); asked = norms.Norms().by; by_sel = collections.defaultdict(dict)
    for key, apps in asked.items(): by_sel[key.lstrip("+").split(" ", 1)[-1], key.startswith("+")][key.lstrip("+").split(" ", 1)[0]] = apps
    rows, n, admitting = [], 0, 0
    for d in DIRS:
        for f in (root / "src" / d).rglob("*.m"):
            if "/tests/" in str(f) or "/test" in str(f): continue
            text = f.read_text(errors="replace")
            if not WORDS.search(text): continue
            every = list(bodies(text)); says = {}
            for name, line, body in every:
                if m := WORDS.search(body): says[name] = (line + body[:m.start()].count("\n"), next(x for x in body.split("\n") if WORDS.search(x)).strip())
            for name, line, body in every:
                n += 1; own = says.get(name); via = None
                if not own and name[0] in "+-":
                    for g in says:
                        if g[0] not in "+-" and re.search(rf"\b{re.escape(g)}\s*\(", body): own, via = says[g], g; break
                if not own or name[0] not in "+-": continue
                admitting += 1; cls, sel = name[2:-1].split(" ", 1)
                apps = by_sel.get((sel, name[0] == "+"), {}).get(cls)
                if apps: rows.append((len(apps), name, str(f.relative_to(root / "src")), own[0], own[1][:150], via))
    rows.sort(key=lambda r: (-r[0], r[1])); print(f"{admitting} methods admit a hole; {len(rows)} of them were asked by apps on genuine macOS")
    for r in rows[:most]: print(f"{r[0]:4} apps  {r[1]}{'  through ' + r[5] if r[5] else ''}\n           {r[2]}:{r[3]}  {r[4]}")
    return rows


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 60)
