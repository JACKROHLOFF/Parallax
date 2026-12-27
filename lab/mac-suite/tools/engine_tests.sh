#!/usr/bin/env bash
# engine_tests.sh [ARCH...]: the attribute engine's own public tests (OpenAttributeGraph/Tests) as Mac programs. Needs suite/testing_build.sh once.
# The tests are copied and changed in three places: Darling's headers call a new Thread optional and NSArray's count a method; the package swift-numerics is
# replaced by the one function the tests take from it; and two tests let go of a borrowed closure before they say that they are done with it, not at some time after.
. "$(dirname "$0")/env.sh"; O=$LAB/src/darling-work/src/external/OpenAttributeGraph/Tests; c=$LAB/probes/engine-tests; rm -rf "$c"; mkdir -p "$c"
cp -r "$O/OpenAttributeGraphShimsTests" "$O/OpenAttributeGraphCompatibilityTests" "$c"; rm -rf "$c/OpenAttributeGraphCompatibilityTests/OpenAttributeGraphTestsSupport"; cp -r "$O/OpenAttributeGraphTestsSupport" "$c"
grep -rlE 'thread\.start\(\)|^import (Numerics|RealModule)' "$c" | xargs sed -i -E 's/thread\.start\(\)/thread!.start()/; s/^import (Numerics|RealModule)$//; s/^( *)let thread = Thread \{/\1nonisolated(unsafe) var work: (() -> Void)? = run\n&/; s/^( *)run\(\)$/\1if RELEASES { run() }/'
sed -i 's/as? NSArray)?\.count ==/as? NSArray)?.count() ==/' "$c/OpenAttributeGraphCompatibilityTests/Graph/GraphCompatibilityTests.swift"
python3 -I - "$c"/OpenAttributeGraphShimsTests/*.swift <<'P'
import re, sys
for p in sys.argv[1:]:
    s = open(p).read()
    # inside `Thread { ... }` the closure is called through `work`, which is then emptied; elsewhere it is called as before
    def inside(m): return m.group(0).replace("if RELEASES { run() }", "work!(); work = nil")
    s = re.sub(r"Thread \{.*?finished\.signal\(\)", inside, s, flags=re.S).replace("if RELEASES { run() }", "run()")
    open(p, "w").write(s)
P
printf 'extension Double { func isApproximatelyEqual(to other: Double) -> Bool { abs(self - other) <= max(abs(self), abs(other)) * 0x1p-26 } }\n' > "$c/OpenAttributeGraphCompatibilityTests/Approximately.swift"
export FLAGS="-DOPENATTRIBUTEGRAPH -DOPENATTRIBUTEGRAPH_RELEASE_2024" LIMIT=${LIMIT:-80}
for a in ${@:-arm64 x86_64}; do for n in Shims Compatibility; do
  ( ARCHS=$a timeout 170 "$LAB/suite/swiftunit.sh" ${n}Tests $(find "$c/OpenAttributeGraph${n}Tests" "$c/OpenAttributeGraphTestsSupport" -name '*.swift') > "$S/engine-$n-$a.txt" 2>&1 ) &
done; done; wait
for a in ${@:-arm64 x86_64}; do for n in Shims Compatibility; do echo "== $n $a"; grep -v '^$' "$S/engine-$n-$a.txt" | tail -${SHOW:-25} | cut -c1-230; done; done
