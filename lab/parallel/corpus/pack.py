#!/usr/bin/env python3
"""pack.py new FOLDER DATE OUT...: the facts of read_apps.py as packs in the form of compat/demand: needs-DATE.tar.xz, nibkeys-DATE.tar.xz, paths-DATE.tar.xz and facts-DATE.tar.xz in FOLDER. OUT: folders with needs/, nibkeys/, paths/, facts/.
pack.py join PACK... NEW: one pack with the apps of all; of an app in two of them the last one counts. The tools in compat/ and factory/ read only the newest needs-*.tar.xz in compat/demand, so the joined pack is what goes there:
    python3 pack.py join ../../compat/demand/needs-2026-12-24.tar.xz needs-2026-12-25.tar.xz ../../compat/demand/needs-2026-12-25.tar.xz
The same facts give the same bytes."""
import io, lzma, sys, tarfile
from pathlib import Path


def write(files, target):
    """files: {name: bytes}"""
    with lzma.open(target, "wb", preset=9) as packed, tarfile.open(fileobj=packed, mode="w", format=tarfile.USTAR_FORMAT) as t:
        for name in sorted(files):
            info = tarfile.TarInfo("./" + name); info.size = len(files[name]); info.mode = 0o644
            t.addfile(info, io.BytesIO(files[name]))
    print(f"{target}: {len(files)} apps, {Path(target).stat().st_size / 1e6:.1f} MB")


def main(what, *rest):
    if what == "new":
        folder, date, *outs = rest
        for kind in ("needs", "nibkeys", "paths", "facts"):
            files = {p.name: p.read_bytes() for o in outs for p in sorted((Path(o) / kind).iterdir()) if p.is_file()} if any((Path(o) / kind).is_dir() for o in outs) else {}
            if files: write(files, Path(folder) / f"{kind}-{date}.tar.xz")
    elif what == "join":
        files = {}
        for pack in rest[:-1]:
            with tarfile.open(pack) as t: files.update({Path(m.name).name: t.extractfile(m).read() for m in t if m.isfile()})
        write(files, rest[-1])
    else: sys.exit(__doc__)


if __name__ == "__main__":
    if len(sys.argv) < 4: sys.exit(__doc__)
    main(*sys.argv[1:])
