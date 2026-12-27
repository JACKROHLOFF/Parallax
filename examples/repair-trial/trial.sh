#!/bin/bash
# The whole loop on a real Darling source, with stand-ins for the agent. The case: Darling's own repair 71972375 of NSImage is taken back, its test stays.
set -e
T=/srv/lab/trial C=/srv/lab/darling/src/external/cocotron; cd /srv/lab/Parallax; git pull -q
git -C $C apply -R --check $T/fix.patch; git -C $C apply -R $T/fix.patch
git -C $C -c user.name=t -c user.email=t@localhost commit -qam "trial: 71972375 taken back"
test=external/cocotron/tests/appkit-image-resource-capital-extension.m
run() { echo "=== $1"; time python3 -m parallax fast repair $test --out $T/attempts --agent "$2" || true; git -C /srv/lab/darling status --porcelain | head -3; git -C $C status --porcelain | head -3; }
time python3 -m parallax fast failing > $T/failing.txt; grep -c . $T/failing.txt; grep capital-extension $T/failing.txt
run "nothing useful" "echo 'I do not know what macOS does here.'"
run "edits the test" "echo 'int main(void) { return 0; }' > src/$test"
run "changes something, repairs nothing" "sed -i '0,/^@implementation NSImage/s//static int thoughtAboutIt;\n@implementation NSImage/' src/external/cocotron/AppKit/NSImage.m"
run "repairs it" "cd src/external/cocotron && patch -s -p1 < $T/fix.patch"
run "repairs it and breaks the font of a box" "cd src/external/cocotron && patch -s -p1 < $T/fix.patch && sed -i '/^- (NSFont \*) titleFont {/,/^}/s/return .*;/return nil;/' AppKit/NSBox.m"
