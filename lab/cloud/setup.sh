#!/bin/bash
# setup.sh [LAB]: what a cloud container needs before the lab's sandboxes run in it: an ordinary user (Darling behaves differently
# for root), memory groups in place of systemd, and a graphics driver that draws with the processor. Run as root, in a throwaway container only.
# After it: cloud/as-lab.sh COMMAND... runs a command as that user with the lab's settings.
set -euo pipefail
LAB=${1:-/srv/lab}; here=$(cd "$(dirname "$0")" && pwd -P)
: "${MACLAB_NIXPKGS:?set it to the pinned nixpkgs, see mac-suite/tools/new_lab.sh}"
[[ -d /run/systemd/system && $(hostname) != lab ]] && { echo "this looks like a real computer, not a container or the lab's own machine (../mac-host): nothing done" >&2; exit 1; }
id lab >/dev/null 2>&1 || useradd -m -s /bin/bash lab
if [[ ! -d /run/systemd/system ]]; then  # the lab's own machine has systemd for this
group=/sys/fs/cgroup/memory/maclab
mkdir -p "$group"; echo 1 > "$group/memory.use_hierarchy" 2>/dev/null || true
echo "${MACLAB_ALL_MEMORY:-11G}" > "$group/memory.limit_in_bytes"
chown lab "$group" "$group/cgroup.procs" "$group/tasks"
fi
# cgroup v1 lets a user move only their own processes, and only with write access to where they come from: as-lab.sh starts in this group.
nix build --impure --expr "with import $MACLAB_NIXPKGS { config = { }; overlays = [ ]; }; symlinkJoin { name = \"maclab-cloud\"; paths = [ bubblewrap patchelf util-linux gdb xwayland ]; }" --out-link "$LAB/devtools"
nix build --impure --expr "with import $MACLAB_NIXPKGS { config = { }; overlays = [ ]; }; symlinkJoin { name = \"software-graphics\"; paths = [ mesa ]; }" --out-link "$LAB/builds/graphics"
[[ -d /run/systemd/system ]] || { mkdir -p /run/current-system /run/user/"$(id -u lab)"; ln -sfn "$(readlink -f "$LAB/builds/graphics")" /run/opengl-driver; chown lab /run/user/"$(id -u lab)"; chmod 700 /run/user/"$(id -u lab)"; }
mkdir -p "$LAB"/{runs,probes,photos,cache,fixtures,apps,scratch}; chown lab "$LAB"/{runs,probes,photos,cache,fixtures,apps,scratch} "$LAB"
chmod a+rw /dev/fuse
echo "ready: $here/as-lab.sh"
