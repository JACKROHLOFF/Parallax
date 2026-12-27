#!/bin/bash
# ready.sh make OUT.tar.xz | lay PACK.tar.xz: a measured tree as it stands, for another machine: the source of bare's pack, everything compiled, the recorded calls, Darling's own tests as programs, and the store of trace/ (which function runs in which call).
# So a machine is ready in half a minute instead of 4 minutes of compiling and 10 of measuring. The objects hold paths, so it lies at the same place everywhere: TREE=/srv/work/w/lead, WORK=/srv/work/w/lead-work. Nothing may stand there yet.
set -euo pipefail; here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P); T=/srv/work/w/lead W=/srv/work/w/lead-work
case ${1:-} in
  make) export TREE=$T WORK=$W; . "$here/env.sh"; list=$(mktemp); [[ -s $W/cover/marks.pickle ]] || { echo "first ../trace/full.sh"; exit 2; }
    [[ -s $W/pack.files ]] || { echo "first pack.py: it writes $W/pack.files"; exit 2; }
    { sed "s,^,$T/," "$W/pack.files"; echo "$T/.git-head"; find "$W/obj" "$W/cover" "$W/index.json" -type f; find "$W/cfg" -type f \( -name '*.h' -o -name '*.inc' -o -name '*.pch' -o -name '*.hpp' -o -name '*.plist' -o -name lay.txt \); find "$W/tests" -maxdepth 1 -type f \( -name '*.o' -o -name '*.pch' -o -name 'all.h' \); ls "$W"/tests.tsv "$W"/calls/{foundation,appkit}.{o,m,cases,tsv,first.tsv,slow} "$W"/calls/survey.tsv "$W"/calls/appkit.macos.tsv; } > "$list"
    git -C "$T" log -1 --format=%H%n%s > "$T/.git-head"; tar --format=posix --no-recursion -cf - -T "$list" 2> >(grep -v "Removing leading" >&2) | xz -T0 -3 > "$2"; rm -f "$list"; ls -la "$2" ;;
  lay) [[ ! -e $T && ! -e $W ]] || { echo "$T or $W is there already"; exit 2; }; mkdir -p "$T" "$W"; xz -dc -T0 "$2" | tar -xf - -C /; export TREE=$T WORK=$W
    touch "$W"/calls/*.o; git -C "$T" init -q; git -C "$T" config core.compression 0; printf '*.o\n.git-head\n' > "$T/.git/info/exclude"; git -C "$T" add -A; git -C "$T" -c user.name=bare -c user.email=bare@localhost commit -qm "Darling's source as packed: $(tail -1 "$T/.git-head")"
    "$here/new.sh" 2>&1 | grep -v "dbus" ;;
  *) sed -n 2,3p "$0"; exit 2 ;;
esac
