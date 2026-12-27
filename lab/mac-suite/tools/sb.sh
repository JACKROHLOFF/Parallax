. "$(dirname "$0")/env.sh"
# configure restages the sources; the build shows each error once
./devbuild.sh configure > $S/conf.txt 2>&1 || tail -5 $S/conf.txt
(time ./swiftbuild.sh -k 0 openswiftui) > $S/sw.txt 2>&1
command grep -E "^/.*error:" $S/sw.txt | sort -u | sed 's|.*/OpenSwiftUI/||; s|.*/openswiftui-stage/||' | head -${1:-60}
command grep -E "^undefined|^  undefined|^real" $S/sw.txt | sort -u | head -5
