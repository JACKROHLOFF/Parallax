#!/usr/bin/env bash
# sandbox.sh RUN-FOLDER SOURCE NET(yes|no) COMMAND...: run a command apart from the owner's desktop.
# Own processes, home, /tmp, runtime folder, sound server and message bus. Only RUN-FOLDER is writable.
# The owner's home, sockets and Darling folder are not in there at all. When it ends, all its processes end.
set -euo pipefail
[[ -n ${MACLAB_SLOT:-} ]] || exec "$(cd "$(dirname "$0")" && pwd -P)/slot.sh" "$0" "$@"  # never more than six at once
run=$(realpath "$1") src=$(realpath "$2") net=$3; shift 3
here=$(cd "$(dirname "$0")" && pwd -P) lab=$(dirname "$(cd "$(dirname "$0")" && pwd -P)")
tools=$(readlink -f "$lab/tools")
mkdir -p "$run"/{home,runtime,tmp} "$lab/cache"
chmod 700 "$run/runtime"
bash=$(readlink -f "$tools/bin/bash")
args=(--unshare-user --unshare-pid --unshare-ipc --unshare-uts --hostname maclab --die-with-parent --new-session
  --proc /proc --dev /dev $([[ ${MACLAB_NO_GPU:-} == 1 ]] || echo --dev-bind /dev/dri /dev/dri) --dev-bind /dev/fuse /dev/fuse $([[ ${MACLAB_NO_UDMABUF:-} == 1 ]] || echo --dev-bind-try /dev/udmabuf /dev/udmabuf)
  --ro-bind /sys /sys --ro-bind /nix /nix --ro-bind /etc /etc
  --tmpfs /run --ro-bind /run/current-system /run/current-system --ro-bind /run/opengl-driver /run/opengl-driver
  --tmpfs /bin --symlink "$bash" /bin/bash --symlink "$bash" /bin/sh --ro-bind /usr /usr
  --tmpfs /home --bind "$run" /run-folder --bind "$run/home" /home/tester --bind "$run/tmp" /tmp
  --ro-bind "$here" /suite --ro-bind "$lab/fixtures" /fixtures --ro-bind "$lab/probes" /probes --ro-bind "$lab/apps" /apps --ro-bind-try "${MACLAB_DARLING_TREE:-$lab/src/darling-patched}" /darling-src --ro-bind "$src" /source --bind "$lab/cache" /cache
  --perms 0700 --dir /run/user --bind "$run/runtime" "/run/user/$(id -u)"
  --clearenv --setenv PATH "$tools/bin" --setenv HOME /home/tester --setenv USER tester --setenv LANG "${MACLAB_LANG:-en_US.UTF-8}"
  --setenv XDG_RUNTIME_DIR "/run/user/$(id -u)" --setenv XDG_CACHE_HOME /cache --setenv TMPDIR /tmp
  --setenv OURDESKTOP_DARLING_STATE /run-folder/darling-state --setenv DPREFIX /run-folder/darling
  --setenv PYTHONDONTWRITEBYTECODE 1 --setenv MACLAB_SANDBOX 1 --setenv MACLAB_OUTER_UID "$(id -u)"
  --chdir /run-folder)
[[ $net == yes ]] || args+=(--unshare-net)
# The user is "tester" in here, also in the user list: programs ask it for their own name (login), and the owner's name stays out of the results.
me=$(id -un)
sed "s|^$me:\([^:]*:[^:]*:[^:]*\):[^:]*:[^:]*:|tester:\1:Tester:/home/tester:|" /etc/passwd > "$run/passwd"; sed "s/\b$me\b/tester/g" /etc/group > "$run/group"
args+=(--ro-bind "$run/passwd" /etc/passwd --ro-bind "$run/group" /etc/group)
[[ ${MACLAB_DEBUG:-} == 1 ]] && args+=(--cap-add CAP_SYS_PTRACE)  # for a debugger, over the processes of this sandbox only
# A Darling that isn't in the Nix store (cloud/from-source.sh)
[[ -z ${MACLAB_DARLING:-} || $MACLAB_DARLING == /nix/* ]] || args+=(--ro-bind "$MACLAB_DARLING" "$MACLAB_DARLING")
# MACLAB_PARTS: a folder of changed parts, laid over the package's own files in here only (see suite/lay.sh). It can bring new files too.
if [[ -n ${MACLAB_PARTS:-} && -n ${MACLAB_DARLING:-} ]]; then
  args+=(--overlay-src "$MACLAB_DARLING/opt" --overlay-src "$(realpath "$MACLAB_PARTS")" --ro-overlay "$MACLAB_DARLING/opt")
fi
# MACLAB_NO_GPU=1: everything is drawn by the processor. Slower, but a mistake in new drawing code can't reach the graphics driver: try that first.
[[ ${MACLAB_NO_GPU:-} == 1 ]] && args+=(--setenv MACLAB_NO_GPU 1 --setenv LIBGL_ALWAYS_SOFTWARE 1 --setenv WLR_RENDERER pixman)
for v in ${MACLAB_PASS:-}; do args+=(--setenv "$v" "${!v-}"); done
# A memory limit of its own, apart from the program that started the test: on 22 December 2026 a darlingserver in here grew to
# 36 GB in under a minute, and the kernel ended the desktop's apps with it. Over the limit, only this sandbox ends.
# A Mac folder in copy mode takes 1.7 GB of the disk, and a run can make many. A full disk hurts the whole computer.
(( $(df --output=avail -BG "$run" | tail -1 | tr -dc 0-9) >= 10 )) || { echo "INVALID: less than 10 GB of the disk is free" >&2; exit 3; }
# All sandboxes together: 14 GB of the computer's 22, so that several at once can't fill it either. Each one: 6 GB, or what MACLAB_MEMORY says.
systemctl --user set-property --runtime maclab.slice "MemoryMax=${MACLAB_ALL_MEMORY:-14G}" MemorySwapMax=512M || { echo "INVALID: no memory limit for the sandboxes together" >&2; exit 3; }
limit=(systemd-run --user --scope --quiet --collect --slice=maclab.slice -p "MemoryMax=${MACLAB_MEMORY:-6G}" -p MemorySwapMax=256M -p OOMPolicy=kill)
"${limit[@]}" true || { echo "INVALID: no memory limit for the sandbox" >&2; exit 3; }
exec "${limit[@]}" bwrap "${args[@]}" "$@"
