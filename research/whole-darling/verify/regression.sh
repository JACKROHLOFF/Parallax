#!/bin/bash
# Do the patches change how Darling's own kernel tests end? Every darling/tests/*.c that compiles without a script of its own, in the unchanged Darling
# and in the one with all patches, in turns.
#
#   regression.sh SOURCE BUILD VARIANTS RESULTS [RUNS]      the same settings as run-tests.sh
#
# RESULTS gets regression.tsv: test, variant, run, exit (124 and 137: stopped after 60 seconds). A test that fails in both says nothing about the patches.
set -eu
source=$(realpath "$1") build=$(realpath "$2") variants=$(realpath "$3"); mkdir -p "$4/regression"; results=$(realpath "$4")/regression runs=${5:-3}
image=${IMAGE:-localhost/fresh-test} work=${WORK:-/srv/fresh}
cc=${SKILLS:-$work/skill}/darling-guest-testing/scripts/guest-cc.sh

# shellcheck disable=SC2016
sudo podman run --rm --pids-limit -1 -v "$work:$work" -e DARLING_SRC="$source" -e DARLING_BUILD="$build" -e DARLING_ROOT="$variants/without/libexec/darling" -e CC="$cc" -e OUT="$results" "$image" \
    bash -c 'cd "$DARLING_SRC/src/external/xnu/darling/tests"; ls *.c | grep -v -e "-host\.c$" | xargs -P 10 -I{} bash -c "timeout 60 bash \$CC -o \$OUT/\$(basename {} .c) {} -w > /dev/null 2>&1 || rm -f \$OUT/\$(basename {} .c)"'
find "$results" -maxdepth 1 -type f -size +0 ! -name '*.*' -printf '%f\n' | sort > "$results/names.txt"
echo "$(wc -l < "$results/names.txt") tests compile"

side() { # VARIANT
    local name=$1 c=darling-regression-$1
    sudo podman rm -f "$c" > /dev/null 2>&1 || true
    sudo podman run -d --name "$c" --privileged --pids-limit -1 --ulimit nofile=65536:65536 -v "$variants/$name:/opt/darling:ro,suid" -v "$work:$work" "$image" sleep infinity > /dev/null
    sudo podman exec "$c" bash -c "useradd -m guest; mkdir -p /prefix; chown guest /prefix"
    guest() { sudo podman exec -u guest -e DPREFIX=/prefix/p "$c" timeout -s KILL "$1" /opt/darling/bin/darling shell "${@:2}" < /dev/null; }
    guest 120 /usr/bin/true > /dev/null 2>&1 || true
    for ((i = 1; i <= runs; i++)); do while read -r t <&3; do
        code=0; guest 60 "/Volumes/SystemRoot$results/$t" > "$results/$t.$name.$i.txt" 2>&1 || code=$?
        printf '%s\t%s\t%s\t%s\n' "$t" "$name" "$i" "$code"
    done 3< "$results/names.txt"; done > "$results/$name.tsv"
    sudo podman rm -f -t 5 "$c" > /dev/null
}
side without & side with-all & wait
{ printf 'test\tvariant\trun\texit\n'; cat "$results/without.tsv" "$results/with-all.tsv"; } > "$results/regression.tsv"
awk -F'\t' 'NR > 1 { a[$1 "\t" $2] = a[$1 "\t" $2] " " $4; t[$1] } END { for (k in t) { w = a[k "\twithout"]; p = a[k "\twith-all"]; if (w == p) same++; else print k ": without" w ", with all" p } print same + 0 " tests end the same way in every run" }' "$results/regression.tsv"
