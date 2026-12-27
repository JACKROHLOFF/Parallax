. "$(dirname "$0")/env.sh"
export MACLAB_PASS=LOOK_ENV LOOK_ENV="WAYLAND_DEBUG=client"
for i in $(seq ${1:-12}); do
  LIMIT=60 timeout 90 ./suite/debug.sh drive.sh keepassxc "wait 8" "key Return" "wait 2" "at 230 408" click "wait 3" windows "key Return" "wait 2" windows "key Return" "wait 2" windows > $S/c$2-$i.txt 2>&1
  s=$(command grep -aoE "database…', \[[0-9, ]*\]" $S/c$2-$i.txt | command grep -oE "[0-9]+\]" | tr '\n' ' '); r=$(command grep -l "" /dev/null; ls -dt runs/debug-drive-*/ | head -3 | tr '\n' ' ')
  echo "$i: $s"; [[ $s == "458] 495] 495] " ]] || { echo "CAUGHT $r"; ls -t $r; }
done
