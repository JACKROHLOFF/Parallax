#!/bin/bash
# joined.sh: in a lab that new.sh has made (as root): the joined source (parallel/tools/combined-tree.sh, then lanes.sh) as LAB/src/darling-work, built, and laid out as
# parts-dev. What was built before is kept beside it, each folder with the ending .before-TIME. "joined.sh without-lanes" leaves lanes.sh out (the lead's "before").
# Goes on where it stopped. Logs: LAB/scratch/joined-*.log and new-STEP.log.
source "${LAB:-/srv/lab}/cloud-env.sh"
cd "$LAB" || exit 1
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0='*'  # the repository belongs to another account than the lab's root
# the build runs as units of the user's own manager, and a lab job has no word of where that listens ("Failed to connect to bus: No medium found")
export XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}
export DBUS_SESSION_BUS_ADDRESS=${DBUS_SESSION_BUS_ADDRESS:-unix:path=$XDG_RUNTIME_DIR/bus}
d=$R/lab lanes=${1:-with-lanes}
want="$lanes $(git -C "$R" rev-parse --short HEAD)"

if [[ $(cat src/darling-work/.joined 2> /dev/null) != "$lanes "* ]]; then
  if [[ ! -e src/joined/.ready ]]; then
    rm -rf src/joined src/joined.work src/joined.clashes
    echo "$(date -u +%T) the combined tree"
    PURE=$LAB/nix-roots-source bash "$d/parallel/tools/combined-tree.sh" "$LAB/src/joined" > scratch/joined-tree.log 2>&1
    git -C src/joined init -q
    git -C src/joined add -A -f
    git -C src/joined -c user.name=lab -c user.email=lab@localhost commit -qm "combined tree"
    if [[ $lanes == with-lanes ]]; then
      echo "$(date -u +%T) the lanes"
      bash "$d/parallel/tools/lanes.sh" "$LAB/src/joined" > scratch/joined-lanes.log 2>&1
      tail -1 scratch/joined-lanes.log
    fi
    echo "$want" > src/joined/.joined
    touch src/joined/.ready
  fi
  before=before-$(date -u +%m%d-%H%M)
  for f in src/darling-work devbuild parts-new parts-dev; do [[ ! -e $f ]] || mv "$f" "$f.$before"; done
  rm -f scratch/new-{configure,build,parts}.done src/joined/.ready
  mv src/joined src/darling-work
fi

for step in configure build parts; do
  [[ -e scratch/new-$step.done ]] || bash "$d/cloud/new.sh" "$step"
done
echo "$(cat src/darling-work/.joined) (combined tree on upstream 92d42acb50)" > parts-dev.commit
echo "$(date -u +%T) built: $(cat parts-dev.commit)"
grep -E '^FAILED:' scratch/dev-new.log | head -5 || true
