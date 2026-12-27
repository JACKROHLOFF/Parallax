#!/usr/bin/env bash
# slot.sh COMMAND...: wait for one of the six places for sandboxes, then run the command and keep the place until it ends.
# On 22 December 2026 the computer went down within half a minute after 14 sandboxes had started together. The cause isn't known, but with 10 at once
# the graphics driver had already turned down requests for want of room ("capacity refusal LogicalQueues" in the kernel's log). So never more than six,
# whoever starts them: more only wait here. sandbox.sh takes a place itself if whoever calls it has none.
set -uo pipefail
if [[ -z ${MACLAB_SLOT:-} ]]; then
  places=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/maclab-slots; mkdir -p "$places" || exit 3
  while :; do
    for ((i = 1; i <= ${MACLAB_PLACES:-6}; i++)); do
      exec {place}> "$places/$i"; flock -n "$place" && break 2; exec {place}>&-
    done
    sleep 0.3
  done
  # This process becomes the command; the lock is held by a small one that ends with it, so that no program of the test inherits it.
  tail --pid=$$ -s 0.5 -f /dev/null < /dev/null > /dev/null 2>&1 &
  exec {place}>&-; export MACLAB_SLOT=$i
fi
exec "$@"
