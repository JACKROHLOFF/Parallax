#!/usr/bin/env python3
"""callbacks.py TREE REFERENCE_FOLDER [TOP]: the calls that genuine macOS made into real apps (delegates, data sources, actions, overridden methods) and that no code in Darling's source ever makes.
Reads the recordings of all apps that aren't blind, and every message that Darling's source sends. A selector counts as sent when it stands in a message expression, in @selector(...), or in sel_registerName/NSSelectorFromString.
TSV=file: apps, functions, calls, selector, class line that has it in the app, apps by name."""
import collections, concurrent.futures, lzma, os, re, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent))
from index import SKIP, TOKEN, CODE  # noqa: E402

WHICH = re.compile("\2[0-9a-f]+")
OWN = {"dealloc", "retain", "release", "copyWithZone:", "hash", "isEqual:", "init", "description", "encodeWithCoder:", "initWithCoder:", "class", "self", "respondsToSelector:", "autorelease", ".cxx_destruct", "count", "length"}


def first_parts(path):
    """Every word before a colon, and every last word of a message without one, outside of method headings"""
    try: s = TOKEN.sub(lambda m: m.group(0) if m.group(0)[0] in '@"' else " ", open(path, errors="replace").read())
    except OSError: return set()
    s = re.sub(r"^[ \t]*[-+][ \t]*\([^{;]*(?=[{;])", " ", s, flags=re.M)  # headings
    s = re.sub(r"@interface.*?@end|@protocol\s+\w+[^;]*?@end", " ", s, flags=re.S) if path.endswith(".h") else s
    return set(re.findall(r"(\w+:(?:\w*:)+)", s)) | set(re.findall(r"\b(\w+):", s)) | set(re.findall(r"[\s\])](\w+)\s*\]", s)) | set(re.findall(r"@selector\(\s*([\w:]+)\s*\)", s)) | set(re.findall(r'"([\w]+:?(?:\w+:)*)"', s)) | set(re.findall(r"\.(\w+)\b", s))


def one(path):
    text = WHICH.sub("", lzma.open(path).read().decode("utf-8", "replace")); app, part = path.name.split(".")[0], ""; out = collections.defaultdict(lambda: [0, set(), ""]); kinds = {}
    for line in text.split("\n"):
        p = line.split("\t")
        if p[0] == "P": part = p[2] if len(p) > 2 else ""
        elif p[0] == "K" and len(p) > 1: kinds[p[1]] = p[1:]
        elif p[0] == "c" and len(p) > 5 and p[5] not in OWN and not p[5].startswith(("_", ".")):
            x = out[p[5]]; x[0] += 1; x[1].add(part or "start"); x[2] = p[4].lstrip("+-")
    return app, {k: (n, sorted(w), next((c for c in kinds.get(c0, [c0]) if re.match(r"(NS|WK|UN|CA|AV|MTK)[A-Z]", c)), "")) for k, (n, w, c0) in out.items()}


def main():
    tree, folder, top = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 60
    blind = set(re.sub("#.*", "", (folder / "BLIND").read_text()).split())
    files = [f for d in sorted(folder.glob("seam-*")) if d.name.split("-")[-1] not in blind for f in sorted(d.glob("*.txt.xz"))]; jobs = []
    for d, ds, fs in os.walk(tree / "src"):
        if SKIP.search(d + "/"): ds[:] = []; continue
        jobs += [os.path.join(d, f) for f in fs if f.endswith((".m", ".mm", ".c", ".h", ".swift", ".cpp"))]
    sent = set(); rows = collections.defaultdict(lambda: [set(), 0, 0, collections.Counter()])
    with concurrent.futures.ProcessPoolExecutor(os.cpu_count()) as pool:
        for s in pool.map(first_parts, jobs, chunksize=128): sent |= s
        for app, out in pool.map(one, files, chunksize=4):
            for k, (n, w, c) in out.items():
                if k in sent or (":" in k and all(q in sent for q in k.rstrip(":").split(":")) and k.count(":") == 1): continue
                r = rows[k]; r[0].add(app); r[1] += len([x for x in w if x != "start"]); r[2] += n; r[3][c] += 1
    want = sorted(rows.items(), key=lambda x: (-len(x[1][0]), -x[1][1])); print(f"{len(files)} apps; {len(want)} selectors that macOS sent to them and nothing here sends")
    if os.environ.get("TSV"): open(os.environ["TSV"], "w").writelines("\t".join([str(len(a)), str(n), str(m), k, (c.most_common(1) or [("", 0)])[0][0], " ".join(sorted(a))]) + "\n" for k, (a, n, m, c) in want)
    for k, (a, n, m, c) in want[:top]: print(f"{len(a):4} {n:5} {m:7} {(c.most_common(1) or [('', 0)])[0][0]} {k}")


if __name__ == "__main__": main()
