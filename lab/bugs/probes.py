#!/usr/bin/env python3
"""probes.py TREE [--written FOLDER] [--json OUT] [SLUG...]: is what each bug says about the source still so in this Darling source tree? Seconds, no build.

probes.tsv, one line a condition: slug, has|lacks, place, regular expression. A bug's fault stands ("there") if ALL its conditions hold; "changed" if one doesn't: somebody touched the place, so read it. "no place": the file is gone or was
never fetched. place: a file or folder below TREE/src, W/ for --written (factory/objc/written, unpacked, one folder a framework), and after # the start of a function's line: only its body is looked at.
Comments are left out, and so are tests, headers (unless the place is one) and other people's test folders.

"there" is a statement about the text, not about behaviour. "changed" is no repair either. A probe is worth something only if it says "there" for the tree on which the bug was read or run: --expect-there ends with 1 if one doesn't."""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE = {".m", ".mm", ".c", ".cpp", ".cc", ".swift", ".S"}
STRIP = re.compile(r'"(?:\\.|[^"\\\n])*"|/\*.*?\*/|//[^\n]*', re.S)
cache = {}


def text_of(path):
    if path not in cache: cache[path] = STRIP.sub(lambda m: m[0] if m[0][0] == '"' else " ", path.read_text(errors="replace"))
    return cache[path]


def files(at):
    if at.is_file(): return [at]
    if at not in cache: cache[at] = sorted(p for p in at.rglob("*") if p.suffix in CODE and p.is_file() and not re.search(r"/(tests?|Tests?|examples)/", str(p.relative_to(at)) + "/" if p.parent != at else ""))
    return cache[at]


def body(text, start):
    """from the line that matches START to the next line that begins with } (a function in Darling's style), all of them joined"""
    out = [m[0] for m in re.finditer(r"^(?:%s)[^\n;]*(?:\n(?!\}|[-+] ?\()[^\n]*)*\n\}" % start, text, re.M)]
    return "\n".join(out) if out else None


def ask(tree, written, test, place, regex):
    name, _, fn = place.partition("#")
    at = (written / name[2:]) if name.startswith("W/") and written else tree / "src" / name if (tree / "src").is_dir() else tree / name
    if name.startswith("W/") and not written: return None
    if not at.exists(): return None
    seen = False
    for f in files(at):
        t = text_of(f)
        if fn:
            t = body(t, fn)
            if t is None: continue
        seen = True
        if re.search(regex, t, re.M | re.S): return test == "has"
    return test == "lacks" if seen else None


def run(tree, written=None, only=()):
    found = {}
    for n, line in enumerate((HERE / "probes.tsv").read_text().splitlines(), 1):
        if not line.strip() or line.startswith("#"): continue
        parts = line.split("\t")
        if len(parts) != 4: sys.exit(f"probes.tsv line {n}: four columns wanted")
        slug, test, place, regex = parts
        if not only or slug in only: found.setdefault(slug, []).append((ask(tree, written, test, place, regex), f"{test} {place}: {regex}"))
    return {s: ("no place" if any(a is None for a, _ in c) else "there" if all(a for a, _ in c) else "changed", [w for a, w in c if not a]) for s, c in found.items()}


def main(args):
    def opt(o):
        if o not in args: return None
        i = args.index(o); v = args[i + 1]; del args[i:i + 2]; return v
    written, out = opt("--written"), opt("--json"); expect = "--expect-there" in args; args = [a for a in args if a != "--expect-there"]
    if not args: sys.exit(__doc__)
    got = run(Path(args[0]), Path(written) if written else None, args[1:])
    for s, (v, why) in sorted(got.items(), key=lambda x: (x[1][0], x[0])):
        if v != "there": print(f"{v:9} {s}   {'; '.join(why)[:230]}")
    n = {v: sum(x[0] == v for x in got.values()) for v in ("there", "changed", "no place")}
    print(f"{len(got)} bugs probed: " + ", ".join(f"{c} {v}" for v, c in n.items()))
    if out: Path(out).write_text(json.dumps({s: {"source": v, "why": w} for s, (v, w) in sorted(got.items())}, indent=1) + "\n")
    sys.exit(expect and n["there"] != len(got))


if __name__ == "__main__": main(sys.argv[1:])
