#!/bin/bash
# win.sh NAME SECONDS PROGRAM...: win.py in a namespace of its own; results in bugs/win/runs/NAME
L=/srv/lab; run=$L/bugs/win/runs/$1; shift; mkdir -p $run/{home,runtime}; chmod 700 $run/runtime; rm -f $run/{said,display,*.png}
S=/srv/work/bugs/lab/mac-suite/suite
export run S L; exec unshare -m bash -c 'mount --make-rprivate /; mkdir -p /run-folder /suite /run/current-system; mount --bind $run /run-folder; mount --bind $S /suite; ln -sfn $(readlink -f $L/builds/graphics) /run/opengl-driver
  [[ -z ${RT_LAY:-} ]] || mount --bind $RT_LAY $L/rt/cli; unset RT_LAY WAYLAND_DISPLAY; export HOME=/run-folder/home XDG_RUNTIME_DIR=/run-folder/runtime MACLAB_SANDBOX=1 MACLAB_INPUT=$L/lab-input/bin/lab-input DPREFIX=${PREFIX:-$run/prefix} DARLING_ROOTLESS=1 LIBGL_ALWAYS_SOFTWARE=1 WLR_RENDERER=${WLR_RENDERER:-pixman} PATH=$L/tools/bin:$PATH
  [ -e /run-folder/home/.config ] || mkdir -p /run-folder/home/.config; exec dbus-run-session --config-file=$(ls -d /nix/store/*-dbus-1*/share/dbus-1/session.conf | head -1) -- python3 -B $L/bugs/win/win.py "$@"' x "$@"
