#!/bin/bash
# OLD BASE: parts that no patch touches are of c84a55145e here, not of upstream 92d42acb50, on which merged.tar.xz stands. For the newest source use parallel/tools/combined-tree.sh (claude/darling-parallel, claude/lead-integration).
# get_tree.sh FOLDER: Darling's source as the newest saved state of this repository has it, for reading (source_index.py), not for building. Half a gigabyte, about a minute.
# Darling at the commit of unfinished/rebase-*, our patches, the work in unfinished/in-work/merged.tar.xz, and factory/source; the factory's own frameworks beside it in FOLDER/written.
# Every patch is checked afterwards: `git apply` run inside another repository says nothing and changes nothing.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P); dev=$(cd "$here/../.." && pwd -P); out=${1:?folder}; export GIT_TERMINAL_PROMPT=0
[[ ! -e $out ]] || { echo "$out is there already"; exit 1; }
base=$(echo "$dev"/unfinished/rebase-*); full=$(sed -nE 's/.*`([0-9a-f]{40})`.*/\1/p' "$base/README.md" | head -1)
mkdir -p "$out/tree"
fetch() { local to=$1 url=$2 commit=$3; mkdir -p "$to"; ( cd "$to"; git init -q; git fetch -q --depth 1 --filter=blob:none "$url" "$commit"; git -c remote.o.url="$url" checkout -q FETCH_HEAD 2>/dev/null || { git remote add o "$url"; git fetch -q --depth 1 --filter=blob:none o "$commit"; git checkout -q FETCH_HEAD; } ); }
fetch "$out/tree" https://github.com/darlinghq/darling.git "$full"
cd "$out/tree"; jobs=()
for m in cocotron foundation corefoundation metal cfnetwork swift objc4 libnetwork glut; do
  p=src/external/$m; url=$(git config -f .gitmodules "submodule.$p.url"); rm -rf "${p:?}"
  fetch "$p" "https://github.com/darlinghq/$(basename "$url" .git).git" "$(git ls-tree HEAD "$p" | awk '{print $3}')" & jobs+=($!)
done
for j in "${jobs[@]}"; do wait "$j"; done
find . -name .git -prune -exec rm -rf {} +   # no repository around the patches: see above
python3 -B "$dev/cloud/apply.py" "$base" . | tail -1 || true   # those for parts that aren't fetched here (kernel, loader, SwiftUI) don't fit, and aren't read
tar xJf "$dev/unfinished/in-work/merged.tar.xz"
for p in "$dev"/factory/source/*.patch; do patch -p1 -N -s -r - --no-backup-if-mismatch < "$p" > /dev/null || true; done   # most of these are in merged.tar.xz already
mkdir -p "$out/written"; for f in "$dev"/factory/objc/written/*.tar.xz; do n=$(basename "$f" .tar.xz); mkdir "$out/written/$n"; tar xJf "$f" -C "$out/written/$n"; done
python3 -B - "$dev" "$base" . <<'P'
import json, re, sys
from pathlib import Path
dev, base, tree = map(Path, sys.argv[1:])
modules, lost, seen = json.loads((base / "patches/modules.json").read_text()), [], 0
for name, module in modules.items():
    if not (tree / module).exists() or not any((tree / module).iterdir()): continue
    file = None
    for line in (base / "patches" / name).read_text(errors="replace").splitlines():
        if line.startswith("+++ "): file = tree / module / line[6:].split("\t")[0]
        elif file and file.suffix in (".m", ".mm") and (m := re.match(r"\+[-+] \([^)]*\)\s*(\w+)", line)):
            seen += 1
            if not file.exists() or m[1] not in file.read_text(errors="replace"): lost.append(f"{name}: {file.name} {m[1]}")
print(f"{seen} methods that our patches add or change; {len(lost)} not in the tree" + "".join("\n  " + l for l in lost[:60]))
P
