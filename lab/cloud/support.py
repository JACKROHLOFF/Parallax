#!/usr/bin/env python3
"""support.py FOLDER: what SwiftUI needs of its sister projects (attribute graph, drawing engine and so on), as FOLDER/swiftui-support.patch.xz: everything in which these folders of src/darling-work differ from
the untouched Darling that FOLDER (unfinished/rebase-VERSION) is for. recut.py leaves them out, because they belong to projects of their own; apply.py puts the patch in. Part of "advance.sh cut"."""
import lzma, os, re, subprocess, sys
from pathlib import Path

PROJECTS = ("OpenAttributeGraph", "OpenCoreGraphics", "OpenObservation", "OpenRenderBox")
JUNK = re.compile(r"(?:.*/)?(?:\.git|__pycache__)(?:/.*)?|.*\.(?:orig|rej|pyc)")

lab, folder = Path(os.environ["LAB"]), Path(sys.argv[1]).resolve()
before = (lab / f"scratch/newsrc/darling-source-{folder.name.removeprefix('rebase-')}").resolve() / "src/external"
after = (lab / "src/darling-work/src/external").resolve()
# each machine writes its own paths into the first lines of scripts
clean = lambda b: re.sub(rb"/nix/store/[^/\s\"']+(/bin)?/?", b"", re.sub(rb"\A#!.*\n", b"", b))
text, files = [], 0
for project in PROJECTS:
    names = set()
    for top in (before / project, after / project):
        names |= {str(Path(at, f).relative_to(top)) for at, _, found in os.walk(top) for f in found}
    for name in sorted(names):
        a, b = before / project / name, after / project / name
        if JUNK.fullmatch(name) or a.is_symlink() or b.is_symlink() or (a.is_file() and b.is_file() and clean(a.read_bytes()) == clean(b.read_bytes())):
            continue
        r = subprocess.run(["git", "diff", "--no-index", "--no-renames", str(a) if a.is_file() else "/dev/null", str(b) if b.is_file() else "/dev/null"], capture_output=True)
        d = r.stdout
        if b"\nBinary files " in d:
            sys.exit(f"{project}/{name} isn't text: patch can't carry it")
        d = re.sub(rb"^(index .*|(?:old|new) mode .*)\n", b"", d, flags=re.M)
        for side in (b"a", b"b"):  # git names both sides after the one that there is
            for path in (a, b):
                d = d.replace(side + os.fsencode(path), side + b"/" + os.fsencode(f"{project}/{name}"))
        text.append(d); files += 1
out = folder / "swiftui-support.patch.xz"
data = b"".join(text)
if not out.exists() or lzma.decompress(out.read_bytes()) != data:
    out.write_bytes(lzma.compress(data, preset=9))
    print(f"{files} files of SwiftUI's sister projects saved in {out.name}")
