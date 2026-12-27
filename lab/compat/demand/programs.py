#!/usr/bin/env python3
"""programs.py PARTS: programs and files of the system that real applications name in their own strings (/usr/bin/top, /System/Library/...), and this Darling hasn't got. An application that starts one of them gets an
exception or an empty answer. Reads what is unpacked or still packed in farm/downloads (names of files only are kept). Sealed applications are left out."""
import collections, json, os, re, subprocess, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab")); KEEP = LAB / "cache/hand/names-of-programs.json"
SEALED = set(json.loads((Path("/srv/work/intel/lab/factory-next/reconstruction/loop/unseen.json")).read_text())["sealed"])
WANT = re.compile(rb"(?<![\w./-])/(?:usr/(?:bin|sbin|libexec)|bin|sbin|System/Library/(?:CoreServices|PrivateFrameworks|Frameworks|Sounds|Fonts|LaunchDaemons|LaunchAgents|PreferencePanes))/[\w.+/ -]{2,90}")


def names(data): return {m.decode().rstrip(" .") for m in WANT.findall(data)}


def of(file):
    file = Path(file); found = set()
    try:
        if file.suffix == ".zip":
            with zipfile.ZipFile(file) as z:
                for i in z.infolist():
                    if i.file_size < 300_000_000 and ("/Contents/MacOS/" in i.filename or "/Contents/Frameworks/" in i.filename and "." not in Path(i.filename).name or i.filename.endswith((".dylib", ".asar", ".sh", ".py", ".rb", ".js"))): found |= names(z.read(i))
        else: return file.stem, None
    except Exception: return file.stem, None
    return file.stem, sorted(found)


if __name__ == "__main__":
    known = json.loads(KEEP.read_text()) if KEEP.exists() else {}
    todo = [f for f in sorted((LAB / "farm/downloads").iterdir()) if f.suffix == ".zip" and f.stem not in SEALED and f.stem not in known]
    with ProcessPoolExecutor(2) as pool:
        for app, found in pool.map(of, map(str, todo)):
            if found is not None: known[app] = found
    KEEP.write_text(json.dumps(known))
    roots = [LAB / "exp/parts" / sys.argv[1] / "libexec/darling", Path(os.path.realpath(LAB / "builds/all95-lab/darling")) / "opt/libexec/darling"]
    by = collections.defaultdict(set)
    for app, l in known.items():
        for n in l: by[n].add(app)
    there = lambda n: any(os.path.lexists(r / n.lstrip("/")) for r in roots)
    gone = {n: a for n, a in by.items() if not there(n)}
    print(len(known), "applications read;", len(by), "names,", len(gone), "not there")
    for n in sorted(gone, key=lambda n: (-len(gone[n]), n))[:60]: print(f"{len(gone[n]):4}  {n[:90]:60} {' '.join(sorted(gone[n])[:4])}")
