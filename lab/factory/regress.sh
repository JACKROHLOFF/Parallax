#!/bin/bash
# regress.sh TAG [PART...]: do Darling's own tests (2,750 of them) still pass with what the factory wrote? Runs them on a copy of the parts without it and on one with it, and says what differs.
# The run without it is kept as "plain" and only made again with PLAIN=1. PART: cocotron foundation corefoundation if none is given.
# Then blame.py finds the methods to blame (BLAME=0: not); OUT=1: they go into objc/out.tsv, and the factory leaves them out from then on.
export LAB=${LAB:-/srv/lab}; source "$LAB/cloud-env.sh"; export R BUILD=${BUILD:-$LAB/builds/all95-lab} JOBS=${JOBS:-6}
tag=$1; shift; cd "$LAB" || exit 1; tool="$R/lab/mac-suite/tools/alltests.py"
rm -rf "$LAB/parts-$tag"; cp -a --reflink=auto "${PARTS:-$LAB/parts-dev}" "$LAB/parts-$tag"  # the parts may change while the tests run
if [[ -n ${PLAIN:-} || ! -s scratch/all-plain.tsv ]]; then
  [[ -d $LAB/parts-plain && -z ${PLAIN:-} ]] || bash "$(dirname "$0")/plain.sh" "$LAB/parts-plain"
  MACLAB_PARTS=$LAB/parts-plain "$R/lab/cloud/as-lab.sh" python3 "$tool" run plain "$@" > scratch/regress-plain.log 2>&1; tail -1 scratch/regress-plain.log
fi
MACLAB_PARTS=$LAB/parts-$tag "$R/lab/cloud/as-lab.sh" python3 "$tool" run "$tag" "$@" > "scratch/regress-$tag.log" 2>&1; tail -1 "scratch/regress-$tag.log"
"$R/lab/cloud/as-lab.sh" python3 "$tool" compare plain "$tag" | tee "scratch/regress-$tag.txt" | head -80
[[ ${BLAME:-1} == 0 ]] || "$R/lab/cloud/as-lab.sh" env PARTS="$LAB/parts-$tag" python3 -B "$R/lab/factory/blame.py" from "$tag" 2>&1 | tee "scratch/blame-$tag.txt"
[[ -z ${OUT:-} ]] || python3 -B "$R/lab/factory/blame.py" out
rm -rf "$LAB/parts-$tag"
