#!/usr/bin/env bash
# swiftapp.sh FILE STEP...: an app from one Swift file (with @main) or one Objective-C file (.m, with main), used by drive.py's steps. Its photos: photos/NAME-ARCH-*.png
# ARCHS (one) is the processor, TAG a word for the names. Several can run at once: each has its own app and run folder.
set -uo pipefail
L=$(cd "$(dirname "$0")/.." && pwd -P); n=$(basename "${1%.*}") a=${ARCHS:-arm64}; id=$n-$a${TAG:+-$TAG}; own=$id-$$; app=$L/apps/new/$own/app/$n.app/Contents; mkdir -p "$app/MacOS"
trap 'rm -rf "$L/apps/new/$own"' EXIT
case $1 in
  *.m) "$L/suite/guest_build.sh" $a "$app/MacOS/$n" "${SDK:-26.0}" "$1" || exit 1;;
  *) "$L/suite/swiftbuild_one.sh" $a "$app/MacOS/$n" "$1" || exit 1;;
esac
printf '<?xml version="1.0" encoding="UTF-8"?>\n<plist version="1.0"><dict><key>CFBundleExecutable</key><string>%s</string><key>CFBundleIdentifier</key><string>test.%s</string><key>CFBundleName</key><string>%s</string><key>CFBundlePackageType</key><string>APPL</string><key>NSPrincipalClass</key><string>NSApplication</string></dict></plist>\n' "$n" "$n" "$n" > "$app/Info.plist"
export MACLAB_RUN=$L/runs/app-$own MACLAB_PASS="SAID ${WATCH:+WATCH} ${MACLAB_PASS:-}"
"$L/suite/debug.sh" drive.sh "$own" "${@:2}"
mkdir -p "$L/photos"; for p in "$MACLAB_RUN"/*.png; do [[ -f $p ]] && cp "$p" "$L/photos/$id-${p##*/}" && echo "photos/$id-${p##*/}"; done
exit 0
