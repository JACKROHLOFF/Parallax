#!/usr/bin/env python3
"""demanded.py survey NEEDS            reads all apps that are downloaded in this lab, unsealed ones only: NEEDS/APP.json each (what is there stays). A few seconds an app
demanded.py PARTS NEEDS [N]: which names do real apps demand that this Darling hasn't, in the order of how many apps demand them, and which of them does it have under another name? Nothing is run.
NEEDS: a folder of APP.json from compat/demand/needs.py. PARTS: a laid Darling. Sealed apps are left out (unseen.json).

A Swift function's name says also where it was declared: init() written inside of the type with "where A == B" and the same init() in an extension "where A == B" are two names. TimelapzeApp wants the first, Darling had the second, and the app ended,
though everything was there. "under another name" lists all of those: the repair is to declare it where macOS does. The rest is missing outright."""
import collections, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab")); HERE = Path(__file__).resolve().parent; TOOLS = LAB / "swift-compiler/usr/bin"


def names(f):
    said = subprocess.run([TOOLS / "llvm-nm", "-gU", f"--arch={os.environ.get('CPU', 'x86_64')}", f], capture_output=True, text=True, errors="replace").stdout
    return {m[1] for m in re.finditer(r"^[0-9a-f ]{16} [A-Za-z] (\S+)", said, re.M)}  # "I _memcpy (indirect for ...)" is one that is handed on


def has(parts):
    """{name: library}"""
    root = Path(parts) / "libexec/darling"; files = [f for d in ("usr/lib", "System/Library/Frameworks", "System/Library/PrivateFrameworks") for f in (root / d).rglob("*") if f.is_file() and not f.is_symlink() and (f.suffix in (".dylib", ".tbd") or "." not in f.name and f.parent.name not in ("bin", "sbin", "libexec", "Resources"))]
    out = {}
    with ThreadPoolExecutor(4) as pool:
        for f, ns in zip(files, pool.map(names, files)):
            for n in ns: out.setdefault(n, str(f.relative_to(root)))
    return out


def spoken(ns):
    ns = list(ns); said = subprocess.run([TOOLS / "swift-demangle", "-compact"], input="\n".join(ns), capture_output=True, text=True).stdout.split("\n"); return dict(zip(ns, said))


def plain(s):
    """What a name is about, without where it was declared: no "(extension in X):", and the conditions ("where ...") taken out of the angle brackets. What they demand stays, for the same function under other conditions is another function"""
    s = re.sub(r"\(extension in [\w.]+\):", "", s); out, i, depth, skip, taken = [], 0, 0, None, []
    while i < len(s):
        c = s[i]
        if c == "<": depth += 1
        elif c == ">" and s[i - 1] != "-":
            if skip == depth: skip = None
            depth -= 1
        elif skip is None and depth and s.startswith(" where ", i): skip = depth
        (out if skip is None else taken).append(c)
        i += 1
    asks = {x.split("==")[-1].split(": ")[-1].strip() for x in re.split(r", (?![^<(]*[>)])", "".join(taken).replace(" where ", ", ")) if x.strip()}
    return "".join(out).replace("< >", "").replace("<>", "") + " | " + ", ".join(sorted(asks))


def survey(folder):
    sealed = set(json.loads((HERE / "unseen.json").read_text())["sealed"]); want, where = collections.defaultdict(set), {}
    for f in sorted(Path(folder).glob("*.json")):
        d = json.loads(f.read_text())
        if f.stem in sealed: continue
        own = set(d.get("own") or [])
        for lib, ns in (d.get("hard") or {}).items():
            for n in ns:
                if n not in own: want[n].add(f.stem); where.setdefault(n, lib)
    return want, where


def main(parts, folder, most=40):
    want, where = survey(folder); there = has(parts); lacks = {n: a for n, a in want.items() if n not in there}; swift = [n for n in lacks if n.startswith("_$s")]
    mine = [n for n in there if n.startswith("_$s")] if swift else []
    of = collections.defaultdict(list)
    for n, s in spoken(mine).items(): of[plain(s)].append(n)
    said = spoken(swift); near = {n: [x for x in of.get(plain(said[n]), []) if x != n] for n in swift}; near = {n: x for n, x in near.items() if x}
    rank = lambda ns: sorted(ns, key=lambda n: (-len(lacks[n]), n)); show = lambda n: said.get(n, n)[:200]
    print(f"{len(want)} names demanded, {len(lacks)} not there, {len(near)} of those there under another name\n\nUNDER ANOTHER NAME")
    for n in rank(near)[:most]: print(f"{len(lacks[n]):4} apps  {show(n)}\n           wanted {n}\n           there  {near[n][0]}   ({', '.join(sorted(lacks[n])[:4])})")
    print("\nMISSING")
    for n in rank(set(lacks) - set(near))[:most]: print(f"{len(lacks[n]):4} apps  {show(n)}  [{where[n].split('/')[-1]}]   ({', '.join(sorted(lacks[n])[:4])})")
    return lacks, near


def read_all(to):
    """What every downloaded app demands of the system, by its own tables. Its processor's half is the one that this lab runs"""
    import shutil, tempfile
    sys.path[:0] = [str(HERE.parents[2] / "farm"), str(HERE.parents[2] / "compat/demand")]; import farm, foreman, needs
    sealed = set(json.loads((HERE / "unseen.json").read_text())["sealed"]); pins = farm.listed(); to = Path(to); to.mkdir(parents=True, exist_ok=True); there = {f.name for f in (LAB / "farm/downloads").iterdir()}
    todo = [a for a in sorted(pins) if a not in sealed and not (to / f"{a}.json").exists() and any(n.startswith(f"{a}.") and not n.endswith(".part") for n in there)]
    def one(a):
        with tempfile.TemporaryDirectory(dir=LAB / "apps") as t:
            try: farm.fetch(a, pins[a], Path(t)); d = needs.needs(str(Path(t) / a / "app"), needs.INTEL); (to / f"{a}.json").write_text(json.dumps({**d, "app": a})); said = f"{len(d['sent'])} messages"
            except Exception as e: said = f"{type(e).__name__}: {e}"[:120]
            finally: subprocess.run(["chmod", "-R", "u+w", t], capture_output=True); shutil.rmtree(Path(t) / a, ignore_errors=True)
        print(a, said, flush=True)
    with ThreadPoolExecutor(int(os.environ.get("AT_ONCE", "1"))) as pool: list(pool.map(one, todo))


if __name__ == "__main__":
    if sys.argv[1:2] == ["survey"] and len(sys.argv) == 3: read_all(sys.argv[2])
    elif len(sys.argv) in (3, 4): main(sys.argv[1], sys.argv[2], *(int(x) for x in sys.argv[3:]))
    else: sys.exit(__doc__)
