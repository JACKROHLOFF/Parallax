#!/bin/bash
# world.sh: another Darling beside ours, for the same scripts. For one command its source and build folder take the usual places (src/darling-work, devbuild); ours stays as it is.
#   world.sh make NAME [COMMIT]     the untouched Darling of its authors at COMMIT (default: their newest) in worlds/NAME. What is the same as in ours isn't built again
#   world.sh in NAME COMMAND...     runs COMMAND there; SIDE=pure: with the untouched source in place of the one that packages were laid on
#   world.sh build NAME             configures it, finds out what differs from the nightly build, builds that and lays it out as parts-NAME (long; log: scratch/dev-NAME.log)
#   world.sh configure NAME         only configures it anew, after changes in CMake's files; then `world.sh in NAME try.sh LIBRARY,...` builds and lays single libraries
#   world.sh parts NAME             only lays out what is built
# worlds/NAME/pure stays untouched: it is the "without our change" that every package for upstream is compared with. LAB is the lab's folder.
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB" || exit 1
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P) self=$(readlink -f "$0") what=${1:?make, in, configure, build or parts} name=${2:?name of the world}; shift 2
world=$LAB/worlds/$name

inside() {  # a mount namespace of its own: the other place is only seen by this command and what it starts
  [[ -d $world/src && -d $world/build ]] || { echo "no such world: $name" >&2; exit 1; }
  [[ -e $world/targets.txt ]] || cp "$here/targets.txt" "$world/targets.txt"
  WORLD=$name unshare -m bash -c 'set -e; mount --make-rprivate /; mount --bind "$1/${SIDE:-src}" "$2/src/darling-work"; mount --bind "$1/build" "$2/devbuild"; mount --bind "$1/build.tools" "$2/devbuild.tools"
    mount --bind "$1/targets.txt" "$3/targets.txt"; shift 3; exec "$@"' - "$world" "$LAB" "$here" "$@"
}

# Configures the build anew, for changes in CMake's files.
configure() {
  rm -f "$world/build/build.ninja" "$world"/build/lab*.ninja
  OLDER_SOURCE=$(ls -dt "$LAB"/scratch/newsrc/darling-source-* | head -1); export OLDER_SOURCE  # our build folder was made from this one
  # Programs and services that no test here needs come from the nightly build even if they changed: they are more than half of the work.
  export LEAVE=${LEAVE-"external/(security|MITKerberosShim|Heimdal|iterm|Console|TextEdit|Chess|installer|cups|SmartCardServices|OpenDirectory|SecurityTokend|network_cmds|system_cmds|file_cmds|gnudiff|grep|zip|unar|screen|top|crontabs|syslog|mDNSResponder/darling|sqlite/sqlite3)|UIKit|frameworks/(Carbon/(OpenScripting|AppleScript)|TWAIN|QuickTime|QTKit|OpenGLES|GameplayKit)|Python|python"}
  [[ ! -e $world/targets.txt ]] || cp "$here/targets.txt" "$world/targets.txt"
  inside "$here/new.sh" --alone configure > "scratch/world-$name-configure.log" 2>&1 || { tail -5 "scratch/world-$name-configure.log"; return 1; }
  grep "changed files" "scratch/world-$name-configure.log"
  [[ -z $LEAVE || ! -d $world/pure ]] || python3 -B "$here/leftout.py" "$world/src/src" "$world/pure/src" "$LEAVE" || true
}
case $what in
make)
  [[ ! -e $world/src ]] || { echo "$world is there already"; exit 1; }
  mkdir -p "$world"
  "$LAB/tools/bin/python3" -B "$here/world.py" pure "${1:-newest}" "$world/pure"
  cp -a src/darling-work "$world/src"; cp -a devbuild "$world/build"; cp -a devbuild.tools "$world/build.tools"; rm -f "$world/build/build.ninja"
  "$LAB/tools/bin/python3" -B "$here/world.py" mirror "$world/pure" "$world/src" ;;
in) inside "$@" ;;
configure) configure ;;
build)
  echo "build not ended yet, begun $(date -u +%T)" > "scratch/dev-$name.log"  # or the end of the last one would be read as this one's
  [[ -e $world/build/build.ninja && -z ${AGAIN:-} ]] || configure || exit 1
  mapfile -t targets < <(sed "s/aarch64-apple-darwin20-ld$/$(uname -m)-apple-darwin20-ld/" "$world/targets.txt" ${SWIFTUI:+"$here/targets-swiftui.txt"} | sort -u)
  mapfile -t known < <(printf '%s\n' "${targets[@]}" | comm -12 - <(ninja -C "$world/build" -t targets all 2>/dev/null | cut -d: -f1 | sort -u))
  inside "$here/dev.sh" "$name" -k0 "${known[@]}"; tail -1 "scratch/dev-$name.log"
  "$self" parts "$name" ;;
parts)
  mkdir -p "parts-$name"; PACKAGE=$(readlink -f builds/all95-lab/darling) inside "$LAB/tools/bin/python3" "$R/lab/mac-suite/tools/lay_built.py" "$LAB/devbuild" "$LAB/parts-$name" | tail -3
  chown -R lab "parts-$name"; "$here/engines.sh" "$LAB/parts-$name" ;;
*) sed -n '2,8p' "$self"; exit 2 ;;
esac
