#!/usr/bin/env python3
"""whohas.py ROOT PROGRAM...: a test that was linked with -undefined dynamic_lookup and asks for functions that no linked library has ("Symbol not found ... flat namespace") says nothing about Darling: the recipe
didn't know the library. This looks up which library of ROOT has them. Prints for each program "PROGRAM<TAB>libraries to link<TAB>names that nobody has". The index of all exports is kept beside the lab's other caches."""
import collections, os, pickle, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab")); NM = os.environ.get("LLVM_NM") or str(LAB / "swift-compiler/usr/bin/llvm-nm")


def libraries(root):
    for top in ("System/Library/Frameworks", "System/Library/PrivateFrameworks", "System/iOSSupport/System/Library/Frameworks", "System/iOSSupport/System/Library/PrivateFrameworks", "usr/lib"):
        for at, folders, files in os.walk(root / top):
            folders[:] = [d for d in folders if not d.endswith((".lproj", ".bundle", ".app", ".xpc", ".plugin"))]
            for f in files:
                p = Path(at) / f
                if p.is_symlink() or not (f.endswith(".dylib") or "." not in f and any(x.endswith(".framework") for x in p.parts)): continue
                with p.open("rb") as h:
                    if h.read(4) in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"): yield p


def index(root):
    root = Path(root).resolve(); keep = LAB / "cache/hand" / ("exports-" + re.sub(r"\W+", "-", str(root))[-80:] + ".pickle"); all_ = sorted(libraries(root)); stamp = [(str(p), p.stat().st_mtime_ns) for p in all_]
    if keep.exists() and (old := pickle.loads(keep.read_bytes()))[0] == stamp: return old[1]
    def names(p): return p, {l.split()[-1] for l in subprocess.run([NM, "-gU", "--arch=x86_64", str(p)], capture_output=True, text=True, errors="replace").stdout.splitlines() if len(l.split()) >= 3}
    has = collections.defaultdict(list)
    with ThreadPoolExecutor(4) as pool:
        for p, ns in pool.map(names, all_):
            for n in ns: has[n].append(str(p.relative_to(root)))
    keep.parent.mkdir(parents=True, exist_ok=True); keep.write_bytes(pickle.dumps((stamp, dict(has)))); return dict(has)


def rank(path):
    """Public before private, a framework before what lies inside another one, and never a library that only stands for others"""
    return ("PrivateFrameworks" in path, "iOSSupport" in path, path.count(".framework"), "/usr/lib/system" in "/" + path, "Mock" in path or "ultralibrary" in path, len(path))


def loose(program):
    return [m[1] for m in re.finditer(r"\(undefined\) external (\S+) \(dynamically looked up\)", subprocess.run([NM, "-m", str(program)], capture_output=True, text=True).stdout)]


def best(todo, has):
    """The library that has the most of these names"""
    count = collections.Counter(l for n in todo for l in has[n]); return min(count, key=lambda l: (-count[l], rank(l)))


if __name__ == "__main__":
    has = index(sys.argv[1])
    for program in sys.argv[2:]:
        todo, take = loose(program), []; nobody = [n for n in todo if n not in has]
        todo = [n for n in todo if n in has]
        while todo:  # the library that answers the most of them first
            one = best(todo, has); take.append(one); todo = [n for n in todo if one not in has[n]]
        if take or nobody: print(program, " ".join(take), " ".join(nobody), sep="\t")
