#!/usr/bin/env python3
"""asked.py [PARTS]: what applications asked the system for while they ran, and were told that it isn't there: programs and folders, libraries opened by name, functions looked up by name, classes. By the number of applications.

Why: missing.py and needs.py read what a program is linked with. An application also starts /usr/bin/csrutil, opens MobileKeyBag.framework by its path or looks a function up with dlsym(), often without a look at the answer, and ends
there. The witness has written that down in every run of the farm, so this costs a second and needs no new run. What PARTS (or the newest kept version) has by now is left out."""
import collections, json, os, re, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab")); PACKAGE = Path(os.path.realpath(LAB / "builds/all95-lab/darling")) / "opt/libexec/darling"
SEALED = set(json.loads(Path("/srv/work/intel/lab/factory-next/reconstruction/loop/unseen.json").read_text())["sealed"])
FILE = re.compile(r"(?<![\w./-])(/(?:usr/(?:bin|sbin|libexec)|bin|sbin|System/Library/(?:CoreServices|PrivateFrameworks|Frameworks))/[\w.+-]{2,60}(?:/[\w. +-]+)*)")
OURS = r"libswiftCore|CoreFoundation|Foundation|AppKit|SwiftUI|dyld|Wayland|lib[\w+.]+\.dylib|bash|sh"


def one(f):
    out = set()
    try: log = json.loads(f.read_text()).get("log") or ""
    except (OSError, ValueError): return f.stem, out
    for l in log.split("\n"):
        by = re.search(r"asked by ([^|\n]+?)(?: for ([^|\n]+?))?(?: \||$)", l); who = (by[1] if by else "").strip()
        if m := re.match(r"WITNESS no library (/(?:System|usr)/\S.*?) \|", l): out.add(("library", re.sub(r"/Versions/\w+", "", m[1]), who))
        elif m := re.match(r"WITNESS no symbol in its library (\S+)", l): out.add(("function", m[1], who))
        elif m := re.match(r"WITNESS no class (\S+)", l): out.add(("class", m[1], who))
        elif "No such file" in l or "launch path" in l or re.match(r"WITNESS error NSCocoaErrorDomain 4 .*NSConcreteTask", l):
            if "libswiftCore" not in who:
                for m in FILE.finditer(l): out.add(("file", m[1].strip(), who))
    return f.stem, out


def main():
    tops = [PACKAGE] + ([LAB / "exp/parts" / sys.argv[1] / "libexec/darling"] if len(sys.argv) > 1 else []); there = lambda p: any(os.path.lexists(t / p.lstrip("/")) for t in tops)
    got, who, apps = collections.defaultdict(set), collections.defaultdict(collections.Counter), set(); files = list((LAB / "farm/results").glob("*/*.json"))
    with ProcessPoolExecutor(3) as pool:
        for a, s in pool.map(one, files, chunksize=64):
            if a in SEALED: continue
            apps.add(a)
            for kind, what, by in s: got[kind, what].add(a); who[kind, what][by] += 1
    print(f"{len(files)} runs of {len(apps)} applications")
    for kind in ("file", "library", "function", "class"):
        rows = sorted((-len(a), w) for (k, w), a in got.items() if k == kind and not (kind in ("file", "library") and there(w)))
        # what the application itself asks for counts most, what a library of ours asks for is seldom missed
        own = [(n, w) for n, w in rows if any(not re.fullmatch(OURS, b) for b in who[kind, w])]
        print(f"\n{kind}: {len(own)} asked for by the applications themselves")
        for n, w in own[:int(os.environ.get("TOP", "40"))]: print(f"  {-n:4}  {w[:90]:92}{' '.join(sorted(got[kind, w])[:4])[:70]}")


if __name__ == "__main__": main()
