#!/usr/bin/env python3
"""apply.py FOLDER TREE: the patches that mac-suite/tools/recut.py cut (FOLDER/patches with modules.json) and FOLDER/swiftui-support.patch.xz, put into TREE,
an untouched copy of the Darling source they are for. The reverse of recut.py. Ends with 1 if one doesn't fit; the others are applied all the same."""
import json, lzma, os, subprocess, sys
from pathlib import Path

folder, tree = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(); bad = 0
env = os.environ | {"GIT_CEILING_DIRECTORIES": str(tree.parent), "GIT_CONFIG_GLOBAL": "/dev/null"}
modules = json.loads((folder / "patches/modules.json").read_text())
for name, module in sorted(modules.items()):
    r = subprocess.run(["git", "apply", "--binary", "--whitespace=nowarn", str(folder / "patches" / name)], cwd=tree / module, env=env | {"GIT_CEILING_DIRECTORIES": str((tree / module).parent)},  # above it: in a tree that is a checkout itself git would pass over every file without a word
                       capture_output=True, text=True)
    if r.returncode: bad += 1; print("DOESN'T FIT", name, r.stderr.strip()[:300])
support = folder / "swiftui-support.patch.xz"
if support.exists():
    r = subprocess.run(["patch", "-p1", "-s", "--no-backup-if-mismatch"], cwd=tree / "src/external", input=lzma.decompress(support.read_bytes()), capture_output=True)
    if r.returncode: bad += 1; print("DOESN'T FIT", support.name, r.stdout.decode()[:300])
print(f"{len(modules)} patches, {bad} don't fit"); sys.exit(bad != 0)
