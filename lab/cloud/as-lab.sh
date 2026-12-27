#!/bin/bash
# as-lab.sh COMMAND...: run a command as the container's test user, in the memory group for sandboxes, with the lab's settings.
LAB=${LAB:-/srv/lab}; here=$(cd "$(dirname "$0")" && pwd -P)
if [[ -d /run/systemd/system ]]; then own=; else own=$here/bin:; echo $$ > /sys/fs/cgroup/memory/maclab/cgroup.procs || exit 3; fi  # with systemd: its own commands and groups, no stand-ins
cd "$LAB" || exit 3
for d in Desktop Documents Downloads Music Pictures Public Videos; do  # what every desktop's user has: Darling's home links to them
  [[ -d /srv/lab/$d ]] || install -d -o lab -g lab "/srv/lab/$d"
done
pass=()
[[ -z ${FULL:-} ]] || { LINES_SHOWN=${LINES_SHOWN:-1000000}; WIDTH_SHOWN=${WIDTH_SHOWN:-100000}; }  # FULL=1: everything a test says
for v in RUNNER ONLY LIST JOBS PARTS FROM TO TEST_LIMIT TEST_LINES TEST_ARGS TEST_ENV WATCH SCREEN SCREEN_SCALE PLAIN_FONTS SDKS TAG SAID FULL GUEST_FLAGS MACLAB_PASS MACLAB_PLACES MACLAB_ALL_MEMORY MACLAB_MEMORY; do [[ -z ${!v:-} ]] || pass+=("$v=${!v}"); done
exec "$LAB/devtools/bin/setpriv" --reuid=lab --regid=lab --init-groups env -i HOME=/srv/lab USER=lab TERM=dumb LANG=C.UTF-8 \
  PATH="$own$LAB/tools/bin:$LAB/devtools/bin:/run/current-system/sw/bin:/usr/bin:/bin" XDG_RUNTIME_DIR="/run/user/$(id -u lab)" \
  LAB="$LAB" S="$LAB/scratch" BUILD="${BUILD:-$LAB/builds/official}" MACLAB_PARTS="${MACLAB_PARTS-}" MACLAB_DARLING_TREE="$LAB/src/darling-work" \
  MACLAB_NO_GPU=1 MACLAB_NO_UDMABUF=1 ARCHS="${ARCHS:-${ARCH:-$(uname -m | sed s/aarch64/arm64/)}}" LIMIT="${LIMIT:-150}" WIDTH_SHOWN="${WIDTH_SHOWN:-220}" LINES_SHOWN="${LINES_SHOWN:-60}" \
  "${pass[@]}" "$@"
