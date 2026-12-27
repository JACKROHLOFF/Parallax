#!/usr/bin/env python3
"""wanted.py [WORD...]: what to write next. Every name that the surveyed apps ask of a system library, looked up in all of Darling's libraries as they are laid out now; what is missing, by framework, with the number of
apps that lack something of it, how many of those can't even start (a name that isn't weak, in a library without lazy binding, is a stop at launch), and which half of the factory is for it.

DEMAND (default /share/demand): the surveyed apps (compat/demand/needs.py). FACES (default /share/faces). WORD: only libraries whose path has it; then each missing name is shown with its apps. TOP=60."""
import json, os, re, sys
from collections import Counter, defaultdict
from pathlib import Path
import names

ARCH = os.environ.get("ARCH") or {"aarch64": "arm64"}.get(os.uname().machine, "x86_64")
DEMAND, FACES = Path(os.environ.get("DEMAND", "/share/demand")), Path(os.environ.get("FACES", "/share/faces"))
INTEL_ONLY = re.compile(r"_objc_msgSend_stret|_objc_msgSendSuper2?_stret|\$INODE64|\$UNIX2003|\$NOCANCEL|_objc_msgSend_fpret")


def main(words):
    index = names.index(ARCH)
    cache = {}

    def all_of(lib):
        return names.whole(lib, index, ARCH, cache)

    everywhere = set(n for p, (f, ns) in index.items() for n in ns)
    lacking, asked, stops = defaultdict(lambda: defaultdict(set)), defaultdict(set), defaultdict(set)
    for f in sorted(DEMAND.rglob("*.json")):
        d = json.loads(f.read_text())
        for hard in ("hard", "weak"):
            for lib, ns in (d.get(hard) or {}).items():
                if not lib.startswith(("/System/", "/usr/lib/")):
                    continue
                have = all_of(lib)
                for n in ns:
                    if INTEL_ONLY.search(n):
                        continue
                    asked[lib].add(n)
                    if have is None or n not in have:
                        lacking[lib][n].add(f.stem)
                        if hard == "hard" and (n.startswith(("_OBJC_CLASS_", "_OBJC_METACLASS_", "_$s")) or have is None):
                            stops[lib].add(f.stem)
    rows = []
    for lib, ns in lacking.items():
        apps = set().union(*ns.values())
        rows.append((len(stops[lib]), len(apps), lib, len(ns), len(asked[lib]), all_of(lib) is not None, sum(n in everywhere for n in ns)))
    rows.sort(reverse=True)
    if words:
        for stop, apps, lib, n, of, there, _ in rows:
            if any(w in lib for w in words):
                print(f"{lib}: {n} of {of} names missing, {apps} apps, {stop} of them stop" + ("" if there else "; the library isn't there"))
                for k, v in sorted(lacking[lib].items(), key=lambda x: -len(x[1]))[:int(os.environ.get("TOP", 60))]:
                    print(f"  {len(v):3} {k}{'  (elsewhere in Darling)' if k in everywhere else ''}   {' '.join(sorted(v)[:4])}")
        return
    print(f"{len(rows)} libraries lack something that a surveyed app asks for; {sum(r[3] for r in rows)} names.  stop: apps that need such a name to start; lack: apps that miss any")
    print("stop lack  missing of asked  library, and how many of them another library of Darling has")
    for stop, apps, lib, n, of, there, other in rows[:int(os.environ.get("TOP", 60))]:
        name = re.sub(r".*/|\.dylib$|^libswift", "", lib)
        swift = sum(k.startswith("_$s") for k in lacking[lib])
        how = "Swift" if swift > n / 2 else "Objective-C"
        face = " + face" if swift and (FACES / f"{re.sub(r'^libswift', '', name)}.swiftinterface").exists() else ""
        print(f"{stop:4} {apps:4}  {n:5} of {of:<5}  {re.sub('/System/Library/|/Versions/./[^/]+$', '', lib)}  ({how}{face}{'' if there else ', not there at all'}){f'  {other} elsewhere' if other else ''}")


if __name__ == "__main__":
    main(sys.argv[1:])
