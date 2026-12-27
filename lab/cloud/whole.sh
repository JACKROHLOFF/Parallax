#!/bin/bash
# whole.sh [WORLD]: one Darling with everything: what a world was built to (parts-WORLD), then every framework that the factory generated:
# 181 in Objective-C, 91 in Swift. Goes to parts-whole. About 25 minutes with 4 processors; parts-WORLD stays as it is.
#   ONLY=swift   the Objective-C half is there already and stays
#   ONLY=modules MODULES="Charts SwiftUI"   these Swift frameworks of the factory once more, over what is there
#   ONLY=fresh   only what was built since then is brought over from parts-WORLD (seconds): each file that the factory left alone
# In a lab with one Darling only (cloud/FROM-SOURCE.md) WORLD is the name of any parts folder: whole.sh new makes parts-whole out of parts-new.
#   ONLY=rest    goes on where a run was cut off: what the logs name as laid stays
# The logs: scratch/whole-objc.log and scratch/whole-swift.log ("STOPPED" and "left:" say what isn't in it). Afterwards: compat/scoreboard.py parts-whole.
source "${LAB:-/srv/lab}/cloud-env.sh"; export R; cd "$LAB" || exit 1
world=${1:-merged} here=$R/lab
export PARTS=$LAB/parts-whole
if [[ -d $LAB/worlds/$world ]]; then in=(bash "$here/cloud/world.sh" in "$world"); else in=(env); fi
if [[ ${ONLY:-} == rest ]]; then
  mapfile -t rest < <(comm -23 <(cd "$here/factory/objc/written" && printf '%s\n' *.tar.xz | sed 's/\.tar\.xz$//' | sort) <(sed -nE 's/^(\S+): laid down.*/\1/p' scratch/whole-objc.log | sort -u))
  ((${#rest[@]} == 0)) || AT_ONCE=3 JOBS=1 ASK=0 "${in[@]}" python3 -B "$here/factory/objc/assemble.py" again "${rest[@]}" >> scratch/whole-objc.log 2>&1
  ONLY=swift
fi
if [[ ${ONLY:-} == fresh ]]; then
  python3 - "parts-$world" parts-whole <<'PY'
import filecmp, os, sys
from pathlib import Path
source, whole = map(Path, sys.argv[1:])
theirs = set((whole / "factory-files.txt").read_text().split("\n"))
new = 0
for at, folders, files in os.walk(source):
    for name in files:
        p = Path(at, name)
        r = str(p.relative_to(source))
        q = whole / r
        if r in theirs or p.is_symlink() or q.is_symlink() or q.exists() and (q.samefile(p) or filecmp.cmp(p, q, shallow=False)): continue
        q.parent.mkdir(parents=True, exist_ok=True)
        t = q.with_name(q.name + ".new")
        if t.exists(): t.unlink()
        os.link(p, t)
        os.replace(t, q)
        new += 1
        print("fresh:", r)
print(new, "files brought over")
PY
  exit
fi
if [[ ${ONLY:-} == modules ]]; then
  # shellcheck disable=SC2086
  JOBS=${JOBS:-2} "${in[@]}" python3 -B "$here/factory/swift/written.py" again $MODULES 2>&1 | tee scratch/whole-modules.log | grep -E "STOPPED|left:|joined|instead|added to|new:|built" | cut -c1-170
  sed -nE 's#^\S+ +[0-9]+ s laid into #libexec/darling/#p' scratch/whole-modules.log | sort -u - parts-whole/factory-files.txt -o parts-whole/factory-files.txt
  exit
fi
if [[ ${ONLY:-} != swift ]]; then
  rm -rf parts-whole.new
  cp -al "parts-$world" parts-whole.new  # the same files, not copies: everything here replaces a file and never writes into one
  python3 - <<'PY'
import json, os
from pathlib import Path
whole = Path("parts-whole.new")
files = [Path(at, f) for at, _, names in os.walk(whole) for f in names if not Path(at, f).is_symlink()]
(whole / "first-files.json").write_text(json.dumps({str(p.relative_to(whole)): p.stat().st_ino for p in files}))
PY
  rm -rf parts-whole
  mv parts-whole.new parts-whole
  AT_ONCE=3 JOBS=1 ASK=0 "${in[@]}" python3 -B "$here/factory/objc/assemble.py" again all > scratch/whole-objc.log 2>&1
fi
JOBS=3 "${in[@]}" python3 -B "$here/factory/swift/written.py" again all > scratch/whole-swift.log 2>&1
grep -hE "STOPPED|left:" scratch/whole-objc.log scratch/whole-swift.log | cut -c1-170
echo "$(grep -c 'laid down' scratch/whole-objc.log) Objective-C and $(grep -c 'names more' scratch/whole-swift.log) Swift frameworks laid over parts-$world"
# Which files are the factory's: all that are new or another file than right after the copying
python3 - parts-whole <<'PY'
import json, os, sys
from pathlib import Path
whole = Path(sys.argv[1])
first = json.loads((whole / "first-files.json").read_text())
files = [Path(at, f) for at, _, names in os.walk(whole) for f in names if not Path(at, f).is_symlink()]
(whole / "factory-files.txt").write_text("\n".join(sorted(r for p in files if first.get(r := str(p.relative_to(whole))) != p.stat().st_ino)) + "\n")
PY
