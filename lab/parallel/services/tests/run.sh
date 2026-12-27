#!/bin/bash
# run.sh [NAME...]: builds the cores for this Linux and runs their tests against mock services (bus, wifi, speech, share, store, language). Nothing of Darling's is needed but src/libdarlingdbus, nothing leaves the
# folder OUT (default: a temporary one). DARLING=tree (its src/libdarlingdbus is used), DBUS_INCLUDE=folder with dbus/dbus.h if pkg-config has none, PY=a python3 with dbus and gi, SAN=1: with address and undefined-behaviour sanitizers.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P); lib=$here/../libdarlingservices; : "${DARLING:?the Darling source tree}"; out=${OUT:-$(mktemp -d)}; mkdir -p "$out"; cc=${CC:-clang}; export PYTHONDONTWRITEBYTECODE=1
py=${PY:-$(for p in python3 python3.12 python3.13 python3.11; do "$p" -c 'import dbus, gi' 2> /dev/null && echo "$p" && break; done || true)}
flags=(-std=gnu11 -g -O1 -Wall -Wextra -Werror -D_GNU_SOURCE -I"$lib/include" -I"$lib/generated" -I"$lib" -I"$DARLING/src/libdarlingdbus/include" -I"$out")
if [[ -n ${DBUS_INCLUDE:-} ]]; then flags+=(-isystem "$DBUS_INCLUDE"); else read -ra more <<< "$(pkg-config --cflags dbus-1)"; flags+=("${more[@]}"); fi
[[ -z ${SAN:-} ]] || flags+=(-fsanitize=address,undefined -fno-omit-frame-pointer)
[[ $# -gt 0 ]] || set -- bus wifi speech share store language
python3 "$here/../gen/dbusgen.py" "$here/echo.xml" -o "$out"
bad=0
for name; do
  sources=("$here/check_$name.c" "$lib"/*.c "$lib"/generated/*.c "$DARLING/src/libdarlingdbus/darling_dbus.c"); [[ $name != bus ]] || sources+=("$out/svc_echo.c")
  "$cc" "${flags[@]}" -o "$out/check_$name" "${sources[@]}" -lpthread -ldl -lm
  if [[ -f $here/check_$name.py ]]; then "$py" "$here/check_$name.py" "$out/check_$name" > "$out/$name.log" 2>&1 && r=ok || r=FAILED; else "$out/check_$name" > "$out/$name.log" 2>&1 && r=ok || r=FAILED; fi
  echo "$name: $r, $(tail -1 "$out/$name.log")"; [[ $r = ok ]] || { bad=1; grep -m12 -E 'FAIL|rror|Trace' "$out/$name.log" || tail -5 "$out/$name.log"; }
done
exit $bad
