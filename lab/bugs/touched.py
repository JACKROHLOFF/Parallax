#!/usr/bin/env python3
"""touched.py OLD NEW: for each bug, files that its text or its probes name and that differ between two source trees, with the changed lines. A probe that still says 'there' looks at one place; a repair can come by another
(upstream repaired runtime-peer-is-always-root in a new file). So: read what this lists before calling a bug open after a move to a newer source."""
import re, subprocess, sys
from collections import defaultdict
from pathlib import Path
HERE = Path(__file__).resolve().parent
def main(old, new):
    old, new = Path(old) / "src", Path(new) / "src"; names, rows = defaultdict(set), []
    for f in [p for p in HERE.glob("*-*.md") if p.name != "to-the-lead.md"]:
        t = f.read_text(errors="replace"); t = t.split("## Test result")[0]
        names[f.stem] |= {m.split("/")[-1] for m in re.findall(r"[\w./+-]+\.(?:mm?|cpp|c|h|swift)\b", t)}
        names[f.stem] |= {f"{c}.m" for c in re.findall(r"[-+]\[(\w+) ", t)}
    for l in (HERE / "probes.tsv").read_text().splitlines():
        p = l.split("\t")
        if len(p) == 4 and not l.startswith("#"): names[p[0]].add(p[2].split("#")[0].split("/")[-1])
    changed = defaultdict(list)
    for l in subprocess.run(["diff", "-rq", "--no-dereference", "-x", ".git", "-x", "tests", old, new], capture_output=True, text=True).stdout.splitlines():
        m = re.match(r"Files (\S+) and (\S+) differ", l)
        if m: changed[Path(m[1]).name].append((m[1], m[2]))
        m = re.match(rf"Only in {re.escape(str(new))}(\S*): (\S+)", l)
        if m: changed[m[2]].append((None, f"{new}{m[1]}/{m[2]}"))
    for slug, some in sorted(names.items()):
        hit = [(n, c) for n in sorted(some) for c in changed.get(n, [])]
        for n, (a, b) in hit:
            k = "new" if a is None else sum(x[:1] in "+-" and x[:3] not in ("+++", "---") for x in subprocess.run(["diff", "-u", a, b], capture_output=True, text=True, errors="replace").stdout.splitlines())
            print(f"{slug}\t{k}\t{Path(b).relative_to(new)}")
if __name__ == "__main__": main(*sys.argv[1:3])
