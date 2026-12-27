#!/bin/bash
# window.sh FILE.swift [STEP...]: makes a small Swift program an app and looks at it as look.sh looks at a real one: photos, clicks, keys, all its views. Everything lands in $LAB/scratch/look/one-NAME.
export LAB=${LAB:-/srv/lab}
source "$LAB/cloud-env.sh"; export R BUILD=${BUILD:-$LAB/builds/all95-lab} ARCH=${ARCH:-$(uname -m | sed s/aarch64/arm64/)}
cd "$LAB" || exit 1
src=$1 name=one-$(basename "$1" .swift); shift
app=apps/new/$name/app/$name.app/Contents
mkdir -p "$app/MacOS"
if [[ $src -nt $app/MacOS/$name || -n ${AGAIN:-} ]]; then
  rm -f "$app/MacOS/$name"
  bash suite/swiftbuild_one.sh "$ARCH" "$app/MacOS/$name" "$src" 2>&1 | grep -A4 error: | cut -c1-300
  [[ -f $app/MacOS/$name ]] || { echo "not built"; exit 1; }
fi
cat > "$app/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>$name</string><key>CFBundleIdentifier</key><string>lab.$name</string><key>CFBundleName</key><string>$name</string>
<key>CFBundlePackageType</key><string>APPL</string><key>LSMinimumSystemVersion</key><string>13.0</string><key>NSPrincipalClass</key><string>NSApplication</string>
</dict></plist>
P
chown -R lab "apps/new/$name"; chmod -R a+rX "apps/new/$name"
KEEP=1 exec bash "$R/lab/cloud/look.sh" "$name" "$@"
