#!/bin/bash
# guest.sh build FILE.c|FILE.m [OUT]    a Mac program from one source file, against the Darling of lab.sh (RT, default LAB/rt/cli)
# guest.sh run PROGRAM [ARG...]         that program in Darling; PREFIX (default LAB/prefix) is its Mac folder, one for each build; TIME: seconds until it is stopped (60)
# guest.sh stop                         ends the Darling of PREFIX
set -uo pipefail
LAB=${LAB:-/srv/lab}; RT=${RT:-$LAB/rt/cli}; SRC=${SRC:-$LAB/src/darling-work}; export DPREFIX=${PREFIX:-$LAB/prefix} DARLING_ROOTLESS=1
a=$(uname -m | sed s/aarch64/arm64/); root=$RT/libexec/darling; sdk=$SRC/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk
case $1 in
build)
  f=$2 out=${3:-$LAB/probes/$(basename "${2%.*}")}; mkdir -p "$(dirname "$out")"
  clang=$(ls -d /nix/store/*-clang-21.1.8/bin/clang | head -1) res=$(ls -d /nix/store/*-clang-21.1.8-lib/lib/clang/21/include | head -1) ld=$(ls /nix/store/*-lld-21*/bin/ld64.lld | head -1)
  # "// build: FLAGS" in the first lines of the file; -framework NAME, -lNAME and -Wl,WORDS go to the linker
  read -ra said <<< "$(sed -n '1,5s,^// build: *,,p' "$f")"; cf=() lf=(-lSystem)
  for ((i = 0; i < ${#said[@]}; i++)); do case ${said[i]} in -framework) lf+=(-framework "${said[++i]}") ;; -l*) lf+=("${said[i]}") ;; -Wl,*) IFS=, read -ra w <<< "${said[i]#-Wl,}"; lf+=("${w[@]}") ;; *) cf+=("${said[i]}") ;; esac; done
  if [[ -n ${RECIPE:-} ]]; then  # one of Darling's own tests, which say in many ways what they need (mac-suite/suite/recipe.py)
    said=$(python3 -B "$(dirname "$0")/../mac-suite/suite/recipe.py" "$f" "$root") || exit 3; cf=(${said%%--*}); lf=(-lSystem ${said#*--}); fi
  [[ $f == *.m ]] && lf+=(-lobjc -framework Foundation)
  "$clang" --target=$a-apple-macos11 -isysroot "$sdk" -nostdinc -isystem "$res" -isystem "$sdk/usr/include" -F "$sdk/System/Library/Frameworks" -I "$SRC/framework-include" -I "$(dirname "$0")" -O1 -g -w -fblocks "${cf[@]}" -c "$f" -o "$out.$$.o" &&
  "$ld" -w -arch $a -platform_version macos 11.0 11.0 -syslibroot "$root" -F "$root/System/Library/Frameworks" -undefined dynamic_lookup "${lf[@]}" "$out.$$.o" -o "$out.$$" && { [[ " ${lf[*]} " != *" -stack_size "* ]] || { w=" ${lf[*]} "; w=${w#* -stack_size }; python3 -B "$(dirname "$0")/stack_size.py" "$out.$$" "${w%% *}"; }; } && mv -f "$out.$$" "$out"; code=$?; rm -f "$out.$$.o"; exit $code ;;
run|stop) # RT_LAY=FOLDER: that installation in the place of RT, for this command alone (Darling knows its own place by its path)
  if [[ -n ${RT_LAY:-} ]]; then lay=$RT_LAY; unset RT_LAY; exec unshare -m bash -c 'mount --make-rprivate / && mount --bind "$1" "$2" && shift 2 && exec "$@"' x "$lay" "$RT" bash "$(readlink -f "$0")" "$@"; fi
  # AS=USER: as that user of the computer (root here is root outside: a test that sets the clock would set ours). Its PREFIX has to be its own.
  # AS_ROOT=1 with it: root in there all the same, with the rights of that user outside
  if [[ -n ${AS:-} && -n ${AS_ROOT:-} && $(id -u) == 0 ]]; then  # one room of users for all runs of a PREFIX: a second one couldn't reach the Darling that the first started
    user=$AS holder=$DPREFIX.users; unset AS AS_ROOT
    exec 9> "$holder.lock"; flock 9
    [[ -s $holder ]] && grep -qs "^Name:.*sleep" "/proc/$(< "$holder")/status" || { setsid setpriv --reuid="$user" --regid="$user" --init-groups unshare -Ur sleep infinity > /dev/null 2>&1 < /dev/null 9>&- & echo $! > "$holder"; sleep 0.3; }
    exec 9>&-; exec env HOME="$LAB" USER=root nsenter --user --target "$(< "$holder")" --setuid 0 --setgid 0 bash "$(readlink -f "$0")" "$@"; fi
  if [[ -n ${AS:-} && $(id -u) == 0 ]]; then user=$AS; unset AS; exec env HOME="$LAB" USER="$user" XDG_RUNTIME_DIR="/run/user/$(id -u "$user")" setpriv --reuid="$user" --regid="$user" --init-groups bash "$(readlink -f "$0")" "$@"; fi
  [[ $1 == run ]] || exec timeout 20 "$RT/bin/darling" shutdown
  p=$(readlink -f "$2"); shift 2; [[ -n ${KEEP_INPUT:-} ]] || exec < /dev/null
  exec timeout -k 5 "${TIME:-60}" "$RT/bin/darling" shell /usr/bin/env ${GUEST_ENV:-} "/Volumes/SystemRoot$p" "$@" ;;
*) sed -n 2,5p "$0"; exit 2 ;;
esac
