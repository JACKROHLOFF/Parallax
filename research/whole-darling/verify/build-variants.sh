#!/bin/bash
# Builds one Darling for each variant in variants.sh: the unchanged one, one for each patch alone, and one with all of them.
#
#   build-variants.sh SOURCE BUILD OUT
#
# SOURCE is a Darling checkout with the revisions of evidence/environment.txt, BUILD its finished CMake (Ninja) build with the install prefix
# /opt/darling. OUT gets a folder for each variant, to be mounted at /opt/darling. SOURCE is as before afterwards.
set -eu
here=$(cd "$(dirname "$0")" && pwd); . "$here/variants.sh"
source=$(realpath "$1") build=$(realpath "$2"); mkdir -p "$3"; out=$(realpath "$3")

apply() { # apply|undo NUMBER
    local -a how=(); [ "$1" = undo ] && how=(-R)
    git -C "$source/src/external/$(repository "$2")" apply --recount "${how[@]}" "$(change "$2")"
}

for line in "${VARIANTS[@]}"; do
    IFS=: read -r name patches folders <<< "$line"
    [ -e "$out/$name.done" ] && continue
    for n in $patches; do apply apply "$n"; done
    trap 'for n in $(tac -s " " <<< "$patches "); do apply undo "$n"; done' EXIT
    # without a folder: all of it
    # shellcheck disable=SC2086
    ninja -C "$build" $(for folder in $folders; do echo "$folder/all"; done) > "$out/$name.log" 2>&1
    rm -rf "${out:?}/$name"; mkdir "$out/$name"
    if [ "$name" = without ]; then
        DESTDIR="$out/$name" cmake --install "$build" > "$out/$name.install.log" 2>&1
        mv "$out/$name/opt/darling"/* "$out/$name/"; rm -r "$out/$name/opt"
    else
        cp -a "$out/without/." "$out/$name/"
        for folder in $folders; do
            mkdir -p "$out/$name.part"
            DESTDIR="$out/$name.part" cmake -P "$build/$folder/cmake_install.cmake" >> "$out/$name.install.log" 2>&1
        done
        cp -a --remove-destination "$out/$name.part/opt/darling/." "$out/$name/"; rm -rf "$out/$name.part"
    fi
    for n in $(tac -s " " <<< "$patches "); do apply undo "$n"; done
    trap - EXIT
    touch "$out/$name.done"; echo "built $name"
done
