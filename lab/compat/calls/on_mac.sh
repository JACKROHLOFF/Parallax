#!/bin/bash
# on_mac.sh SURVEY GROUP...: genuine macOS's answers to the generated calls, from the lab's own macOS machine (mac-host/mac up), into macos/GROUP.tsv.xz: from then on nobody needs a Mac to compare
# (against.py). In the machine the user is "lab", without a network, at 0:00 GMT, in English: nothing of anybody's is in the answers. SURVEY: compat/survey.py.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P); survey=$1; shift; H=$here/../../mac-host; L=${LAB_MAC:-$HOME/parallax/darling-lab}
place=$(mktemp -d); trap 'rm -rf "$place"' EXIT
cat > "$place/there" <<E2
#!/bin/bash
exec python3 $H/macos/ask.py $L/macos/${NAME:-run}/line "cd /; exec \$(printf '%q ' "\$@") 2>/dev/null"
E2
chmod +x "$place/there"
for group; do
  python3 -B "$here/generate.py" "$survey" "$group" "$place"
  # built as for Darling (guest_build.sh): a program for macOS 11
  xcrun clang -arch arm64 -mmacosx-version-min=11.0 -O1 -w -fblocks -fno-objc-arc $(sed -n 's/^\/\/ flags: //p' "$place/$group.m") -framework Foundation -framework Cocoa -framework CoreFoundation -undefined dynamic_lookup -o "$place/$group" "$place/$group.m"
  "$H/mac" sh 'rm -rf /tmp/calls-lab'; "$H/mac" put -C "$place" "$group" "$group.cases" /tmp/calls-lab
  GUEST_CASES=/tmp/calls-lab/$group.cases PARTS=${PARTS:-6} python3 -B "$here/drive.py" "/tmp/calls-lab/$group" "$place/$group.cases" "$place/$group.tsv" "$place/there"
  xz -9e -c "$place/$group.tsv" > "$here/macos/$group.tsv.xz"
  "$H/mac" sh 'sw_vers -productVersion; sw_vers -buildVersion' | paste -sd' ' - > "$here/macos/$group.from"
  echo "$group: $(wc -l < "$place/$group.tsv") answers of $(wc -l < "$place/$group.cases"), macOS $(cat "$here/macos/$group.from"), $(du -k "$here/macos/$group.tsv.xz" | cut -f1) KB"
done
