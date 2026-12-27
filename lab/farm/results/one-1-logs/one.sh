export XDG_RUNTIME_DIR=/run/user/$(id -u); export DBUS_SESSION_BUS_ADDRESS=unix:path=$XDG_RUNTIME_DIR/bus
export LAB=/srv/lab; source $LAB/cloud-env.sh; cd $LAB; export PYTHONDONTWRITEBYTECODE=1 GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="*"
D=$R/lab
for i in $(seq 1 120); do [[ -e src/joined/.ready ]] && break; sleep 10; done; [[ -e src/joined/.ready ]] || { echo "no tree"; exit 1; }
[[ ! -e src/darling-work/.joined ]] || mv src/darling-work/.joined src/darling-work/.joined.before-one
echo "$(date -u +%T) compile"; bash $D/cloud/joined.sh; echo "$(date -u +%T) compile ended $?"
[[ -e scratch/new-parts.done ]] || exit 1
sed "s/AT_ONCE=3 JOBS=1 /AT_ONCE=4 JOBS=3 /; s/^JOBS=3 /JOBS=5 /" $D/cloud/whole.sh > scratch/whole-faster.sh
echo "$(date -u +%T) factory"; bash scratch/whole-faster.sh dev; echo "$(date -u +%T) factory ended $?"
echo "$(date -u +%T) run"; JOBS=6 bash $D/farm/bench.sh one-1 $D/farm/bench-78.txt $LAB/parts-whole; $LAB/tools/bin/python3 -B $D/farm/keep.py pack one-1 $LAB/parts-whole; echo "$(date -u +%T) run ended"
