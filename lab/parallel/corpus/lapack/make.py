#!/usr/bin/env python3
"""make.py TREE OPENBLAS [NEEDS...]: the whole of LAPACK for Darling's Accelerate, in one run: all routines (also those that LAPACK's own header leaves out) and all names with 64-bit integers.

It runs factory/engines/bind.py on its own lapack.json, with the header of lapack_aux.py beside LAPACK's own, and then wide.py. TREE is Darling's source, OPENBLAS a checkout of github.com/OpenMathLib/OpenBLAS (lapack-netlib is enough). NEEDS: folders or packs of survey files (needs-*.tar.xz); a name that macOS added later than Darling's list and that an app in them asks for is brought as well. Needs clang, nothing else: no Nix, no OpenBLAS build."""
import json, shutil, sys, tarfile, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "factory/engines")]
import bind, lapack_aux, wide


def asked(places):
    names = set()
    def add(app):
        for part in ("hard", "weak"):
            for some in app.get(part, {}).values(): names.update(n[1:] for n in some if n.endswith("$NEWLAPACK") and not n.startswith("_cblas_"))
    for p in map(Path, places):
        if p.is_dir():
            for f in p.glob("*.json"): add(json.loads(f.read_text()))
        else:
            with tarfile.open(p) as t:
                for m in t:
                    if m.name.endswith(".json"): add(json.load(t.extractfile(m)))
    return {n.split("$")[0] for n in names}


tree, source, needs = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
spec = json.loads((HERE.parents[2] / "factory/engines/lapack.json").read_text())
with tempfile.TemporaryDirectory() as work:
    for h in (source / "lapack-netlib/LAPACKE/include").glob("*.h"): shutil.copy(h, work)
    found, _ = lapack_aux.prototypes(source / "lapack-netlib")
    (Path(work) / "lapack_aux.h").write_text("#include <stddef.h>\n" + "\n".join(found[n] for n in sorted(found)) + "\n")
    spec["include"] = work; spec["headers"].append("lapack_aux.h"); spec["also"] = sorted(set(spec.get("also", [])) | asked(needs) - set(spec["keep"]))
    (Path(work) / "lapack.json").write_text(json.dumps(spec))
    bind.main(Path(work) / "lapack.json", tree)
folder = tree / Path(spec["out"]).parent
wide.main(source, folder / "lapack_wide.c")
lists = folder.parent / "CMakeLists.txt"; text = lists.read_text()
if "lapack_wide.c" not in text: lists.write_text(text.replace("    src/lapack_host.c\n", "    src/lapack_host.c\n    src/lapack_wide.c\n", 1))
