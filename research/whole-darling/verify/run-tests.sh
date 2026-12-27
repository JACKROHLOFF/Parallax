#!/bin/bash
# Runs the tests of the patches in each Darling that build-variants.sh made: all of them without any patch, each with its own patch, and all with all.
#
#   run-tests.sh SOURCE BUILD VARIANTS RESULTS [RUNS]
#
# Needs podman (with sudo), a container image with Darling's build dependencies, xvfb and Darling's skills (https://github.com/darlinghq/darling-skills),
# whose guest-cc.sh compiles for the guest. SOURCE, BUILD, VARIANTS and RESULTS have to lie below WORK, which the containers see under the same name.
#   IMAGE=localhost/fresh-test WORK=/srv/fresh SKILLS=/srv/fresh/skill run-tests.sh ...
# RESULTS gets results.tsv, one line for each run, and the output of each run.
set -eu
here=$(cd "$(dirname "$0")" && pwd); . "$here/variants.sh"
source=$(realpath "$1") build=$(realpath "$2") variants=$(realpath "$3"); mkdir -p "$4"; results=$(realpath "$4") runs=${5:-5}
image=${IMAGE:-localhost/fresh-test} work=${WORK:-/srv/fresh}
cc=${SKILLS:-$work/skill}/darling-guest-testing/scripts/guest-cc.sh

declare -A test=([1]=signal-thread-port [2]=thread-exit-resources [3]=sysv-shared-memory [4]=appkit-document-init-other-object
    [5]=appkit-menu-freed-by-its-action [7]=coredata-container-versioned-model [9]=nsstring-replace-invalid-pattern)

# the tests, from the patches; compiled once, so that each variant gets the same program
tests=$results/tests; mkdir -p "$tests"; git -C "$tests" init -q
for n in 1 2 3 4 5 7 9; do patch=$(change $n); git -C "$tests" apply --include='*/tests/*' --include='tests/*' "$patch" || true; done
compile() { # NUMBER ARCH
    local file; file=$(find "$tests" -name "${test[$1]}.[cm]"); local -a with=()
    case $1 in 4|5) with=(-framework AppKit -framework Foundation);; 7) with=(-framework CoreData -framework Foundation);; 9) with=(-framework Foundation);; esac
    sudo podman run --rm --pids-limit -1 -v "$work:$work" -e DARLING_SRC="$source" -e DARLING_BUILD="$build" -e DARLING_ROOT="$variants/without/libexec/darling" "$image" \
        bash "$cc" -a "$2" -o "$results/${test[$1]}-$2" "$file" -w "${with[@]}" -lobjc > "$results/${test[$1]}-$2.compile.log" 2>&1 || echo "number $1, $2: doesn't compile, see ${test[$1]}-$2.compile.log"
}
for n in 1 2 3 4 5 7 9; do compile $n x86_64 & done; for n in 1 2 3; do compile $n i386 & done; wait

one_variant() { # NAME NUMBERS DISPLAY
    local name=$1 numbers=$2 display=$3 c=darling-$1
    sudo podman rm -f "$c" > /dev/null 2>&1 || true
    sudo podman run -d --name "$c" --privileged --network host --pids-limit -1 --ulimit nofile=65536:65536 \
        -v "$variants/$name:/opt/darling:ro,suid" -v "$work:$work" "$image" sleep infinity > /dev/null
    sudo podman exec "$c" bash -c "useradd -m guest; mkdir -p /prefix; chown guest /prefix"
    sudo podman exec -d -u guest "$c" Xvfb ":$display" -screen 0 1280x800x24 -nolisten tcp; sleep 2
    guest() { # SECONDS PROGRAM [ARGUMENT...]
        sudo podman exec -u guest -e DPREFIX=/prefix/p -e DISPLAY=":$display" "$c" timeout -s KILL "$1" /opt/darling/bin/darling shell "${@:2}" < /dev/null
    }
    guest 120 /usr/bin/true > "$results/$name.start.log" 2>&1 || guest 120 /usr/bin/true >> "$results/$name.start.log" 2>&1 || true
    for n in $numbers; do for arch in x86_64 i386; do
        local program=$results/${test[$n]}-$arch; [ -e "$program" ] || continue
        for ((i = 1; i <= runs; i++)); do
            local log=$results/$name.${test[$n]}.$arch.$i.txt code=0; local -a argument=()
            [ "$n" = 7 ] && argument=("/Volumes/SystemRoot$work/Model.momd")
            guest 60 "/Volumes/SystemRoot$program" "${argument[@]}" > "$log" 2>&1 || code=$?
            printf '%s\t%s\t%s\t%s\t%s\n' "$name" "$n" "$arch" "$i" "$code"
        done
    done; done > "$results/$name.tsv"
    sudo podman rm -f -t 5 "$c" > /dev/null
}
display=110
for line in "${VARIANTS[@]}"; do
    IFS=: read -r name patches _ <<< "$line"
    numbers=${patches/ 6/}; [ "$name" = without ] && numbers="1 2 3 4 5 7 9"
    one_variant "$name" "$numbers" $display & display=$((display + 1))
done
wait
{ printf 'variant\tnumber\tarch\trun\texit\n'; for line in "${VARIANTS[@]}"; do cat "$results/${line%%:*}.tsv"; done; } > "$results/results.tsv"

# Which libraries did the variants differ in?
(cd "$variants" && for line in "${VARIANTS[@]}"; do sha256sum "${line%%:*}"/libexec/darling/{usr/lib/system/libsystem_kernel.dylib,System/Library/Frameworks/{AppKit.framework/Versions/C/AppKit,CoreData.framework/Versions/A/CoreData,Foundation.framework/Versions/C/Foundation}}; done) > "$results/libraries.sha256"
awk -F'\t' 'NR > 1 { all[$1 " number " $2 " " $3]++; if ($5 == 0) ok[$1 " number " $2 " " $3]++ } END { for (k in all) print k ": passed " ok[k] + 0 " of " all[k] }' "$results/results.tsv" | sort
