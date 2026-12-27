#!/bin/bash
# textedit.sh RIDER.m [ARGUMENT...]: Darling's TextEdit (Apple's sample, whole: its nibs, plist and strings) as a bundle on the guest's disk, with one more file in it that works like a person and judges (textedit-*.m).
# In env.sh's setting: BARE=folder of parallel/bare, TREE, WORK. LIMIT=30 seconds. Its settings are forgotten before each run; KEEP=1 leaves them.
set -euo pipefail; . "$BARE/env.sh"; here=$(cd "$(dirname "$(readlink -f "$0")")" && pwd -P); rider=$(realpath "$1"); shift
s=$TREE/src/external/TextEdit; o=$WORK/t/TextEdit; app=/Applications/TextEdit.app/Contents; r=$WORK/root$app; mkdir -p "$o" "$r/Resources"
for f in Controller Document DocumentController DocumentPropertiesPanelController DocumentWindowController Edit_main EncodingManager FontNameTransformer LinePanelController MultiplePageView Preferences PrintingTextView PrintPanelAccessoryController ScalingScrollView; do
  [[ $o/$f.o -nt $s/$f.m ]] || echo "$f"
done | xargs -r -P4 -I{} "$BARE/guest.sh" "$s/{}.m" "$o/{}.o" -I"$s" 2>/dev/null || for f in "$s"/*.m; do n=$(basename "${f%.m}"); [[ $o/$n.o -nt $f ]] || "$BARE/guest.sh" "$f" "$o/$n.o" -I"$s"; done
"$BARE/guest.sh" "$rider" "$o/rider.o" -I"$(dirname "$rider")" -I"$s"
v=$(sed -nE 's/^CURRENT_PROJECT_VERSION *= *//p' "$s/Version.xcconfig"); sed "s/\$(CURRENT_PROJECT_VERSION)/$v/" "$s/Info-TextEdit.plist" > "$r/Info.plist"; printf APPLttxt > "$r/PkgInfo"
cp -r "$s"/{Base.lproj,English.lproj,DocumentWindow.nib,TextEdit.scriptSuite,TextEdit.scriptTerminology} "$r/Resources/"
[[ -n ${KEEP:-} ]] || rm -f "$WORK"/root/Users/bare/Library/Preferences/com.apple.TextEdit*.plist
# File types: the registry that a service of Darling fills (types_db.py). SQLite is this computer's own and looks at the real /private/var/db, so a link stands there (needs the right to make it).
python3 "$here/types_db.py" "$TREE" "$WORK" /Applications/TextEdit.app >&2; mkdir -p /private/var/db; ln -sfn "$WORK/root/private/var/db/launchservices.db" /private/var/db/launchservices.db; (cd "$BARE"; python3 cc.py FMDB > /dev/null)
p=$(cd "$BARE" && MORE=FMDB=FMDB BARE_PROGRAM=$app/MacOS/TextEdit python3 -c 'import sys, glob, world; print(world.program(sys.argv[1], sys.argv[2:]))' "$app/MacOS/TextEdit" "$o"/*.o)
HOME=/Users/bare exec timeout "${LIMIT:-30}" "$p" "$@"
