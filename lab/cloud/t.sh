#!/bin/bash
# t.sh FILE...: run tests on the 95-patch package with $MACLAB_PARTS ($LAB/parts, or parts-dev, or parts-new) laid over (PLAIN=1: without)
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB" || exit 1
export BUILD=$LAB/builds/all95-lab LIMIT=${LIMIT:-60}; [[ -n ${PLAIN:-} ]] || export MACLAB_PARTS=${MACLAB_PARTS:-$(ls -d "$LAB"/{parts,parts-dev,parts-new} 2>/dev/null | head -1)}
f=(); for name; do [[ -n $name ]] || { echo "NO SUCH TEST: an empty name"; exit 1; }; t=$name; [[ -e $t ]] || t=$(for e in .m .c .swift "*"; do ls "$LAB"/src/darling-work/src/external/{cocotron,foundation,corefoundation,cfnetwork,libdispatch,xnu/darling,swift/overlays}/tests/"$t"$e "$LAB"/src/darling-work/tests/{,src/}"$t"$e 2>/dev/null; done | head -1); if [[ -n $t ]]; then f+=("$t"); else echo "NO SUCH TEST $name"; fi; done
[[ ${#f[@]} != 0 ]] || exit 1
swift=(); other=(); for t in "${f[@]}"; do if [[ $t == *.swift ]]; then swift+=("$t"); else other+=("$t"); fi; done
bad=0
[[ ${#other[@]} == 0 ]] || timeout $((LIMIT + 40 + 3 * ${#other[@]})) "$R/lab/cloud/as-lab.sh" suite/mactest.sh "${other[@]}" 2>&1 || bad=$?
[[ ${#swift[@]} == 0 ]] || timeout $((LIMIT + 60 + 20 * ${#swift[@]})) "$R/lab/cloud/as-lab.sh" suite/swifttest.sh "${swift[@]}" 2>&1 || bad=$?  # by hand it lacks the sandbox's memory limit
exit "$bad"
