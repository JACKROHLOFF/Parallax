#!/usr/bin/env bash
# build.sh SOURCE-CHECKOUT OUT-FOLDER [official]: build that checkout's Darling and lab. Activates nothing.
# It builds the checkout as it is first. Only when that stops at the known /bin/chmod step does it try again with
# the path fix in darling.nix, and says so in OUT-FOLDER/condition: that package is a separate experimental condition.
# One job, three cores, and it cancels itself when free memory drops below 5 GB.
set -euo pipefail
src=$(realpath "$1"); out=$(realpath -m "$2"); here=$(cd "$(dirname "$0")" && pwd)
nixpkgs=${MACLAB_NIXPKGS:-$(jq -r .pinned_nixpkgs /etc/maclab-store/runtime.json)}
floor_kb=$(( ${MACLAB_MIN_FREE_GB:-5} * 1024 * 1024 ))
[[ $(git -C "$src" status --porcelain | wc -l) == 0 ]] || { echo "INVALID: $src has local changes" >&2; exit 3; }
mkdir -p "$out"
git -C "$src" rev-parse HEAD > "$out/revision"
echo "$nixpkgs" > "$out/nixpkgs"
(cd "$src/desktop-config/nixos/darling/patches" && sha256sum -- *.patch) > "$out/patches.sha256"
run_build() { # NAME PATHFIX
  local name=$1 free job
  echo "building $name (path fix: $2) $(date +%T)"
  nice -n 19 nix build --impure -L --max-jobs 1 --cores 3 --file "$here/darling.nix" --argstr src "$src" \
    --argstr nixpkgs "$nixpkgs" --argstr pathFix "$2" --out-link "$out/$name" "$name" > "$out/$name-$2.log" 2>&1 &
  job=$!
  while kill -0 "$job" 2>/dev/null; do
    free=$(awk '/^MemAvailable/{print $2}' /proc/meminfo)
    if (( free < floor_kb )); then
      echo "BLOCKED: free memory fell to $((free / 1024)) MB, build cancelled" | tee "$out/blocked" >&2
      kill "$job"; wait "$job" || true; exit 4
    fi
    sleep 2
  done
  wait "$job"
}
if [[ ${3:-} == official ]]; then
  run_build official no || { echo "FAILED: official" >&2; exit 1; }
  run_build lab no
  ln -sfn "$(readlink -f "$out/official")" "$out/darling"
  echo "official build, none of our fixes" > "$out/condition"
  : > "$out/patches.sha256"
  echo "done $(date +%T)"; exit 0
fi
run_build lab no || { echo "FAILED: lab" >&2; exit 1; }
if [[ ${MACLAB_SKIP_AS_IS:-} != 1 ]] && run_build darling no; then
  echo "as it is" > "$out/condition"
elif [[ ${MACLAB_SKIP_AS_IS:-} == 1 ]] || grep -qE "FAILED: .*build-mig|'fontconfig/fontconfig.h' file not found" "$out/darling-no.log"; then
  echo "FAIL: the checkout's own package doesn't build here (it needs files outside Nix's sealed build). Trying with the path fix."
  run_build darling yes || { echo "FAILED: darling, see $out/darling-yes.log" >&2; exit 1; }
  echo "path fix" > "$out/condition"
else
  echo "FAILED: darling, see $out/darling-no.log" >&2; exit 1
fi
nix path-info --derivation "$out/darling" > "$out/darling.drv" 2>/dev/null || true
readlink -f "$out/darling"
cp "$(readlink -f "$out/darling")/ourdesktop.json" "$out/ourdesktop.json"
echo "done $(date +%T)"
