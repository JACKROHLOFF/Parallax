#!/bin/bash
# run.sh OUT.json [TEST...]   compiles and runs the tests here and writes what each said as JSON. On a Mac, in Darling (a guest shell with clang), or on Darling's own code in a plain Linux process:
#   BARE=.../parallel/bare TREE=... WORK=... ./run.sh out.json          (parallel/bare is on branch claude/darling-parallel, see its README; no Darling is needed)
# compare.py MAC.json OTHER.json then says what differs. A test that ends with 77 was skipped, which is no pass. LIMIT=60 seconds a test, JOBS=4 side by side.
set -uo pipefail; here=$(cd "$(dirname "$0")" && pwd -P); out=${1:?OUT.json}; shift
tests=("$@"); [[ $# -gt 0 ]] || tests=($(cd "$here/tests" && ls *.m *.c)); w=$(mktemp -d /tmp/fmf-run-XXXXXX); export here w BARE=${BARE:-} LIMIT=${LIMIT:-60}
one() {
  local t=$1 n=${1%.*} s; local -a a=(); [[ $n != framework-login-item ]] || { echo "skipped: changes login items, start it by hand" > "$w/$n.txt"; echo 77 > "$w/$n.code"; return; }
  if [[ -n $BARE ]]; then FLAGS="-I$here/tests" LIMIT=$LIMIT "$BARE/run.sh" "$here/tests/$t" > "$w/$n.txt" 2> "$w/$n.err"; s=$?
  elif clang -w -fblocks -o "$w/$n" "$here/tests/$t" -framework Foundation $(grep '^//' "$here/tests/$t" | grep -oE '[-]framework [A-Za-z]+' | sort -u) 2> "$w/$n.err"; then perl -e 'alarm shift; exec @ARGV' "$LIMIT" "$w/$n" > "$w/$n.txt" 2>> "$w/$n.err"; s=$?
  else s=compile; : > "$w/$n.txt"; fi
  echo "$s" > "$w/$n.code"; echo "$n: $s, $(grep -c '^ok ' "$w/$n.txt") ok, $(grep -c '^FAIL ' "$w/$n.txt") failed"
}
export -f one; printf '%s\n' "${tests[@]}" | xargs -P "${JOBS:-4}" -I{} bash -c 'one {}'
python3 -I - "$w" "$out" <<'P'
import json, pathlib, platform, re, sys
w, out = pathlib.Path(sys.argv[1]), {}
for c in sorted(w.glob("*.code")):
    said = c.with_suffix(".txt").read_text(errors="replace").splitlines(); e = c.with_suffix(".err"); code = c.read_text().strip()
    checks = {}
    for l in said:
        if l.startswith("ok "): checks[l[3:]] = "ok"
        elif l.startswith("FAIL "): k, _, v = l[5:].partition(": "); checks[k] = v or "failed"
    r = {"exit": int(code) if code.isdigit() else code, "state": "skipped" if code == "77" else "passed" if code == "0" and checks else "failed", "checks": checks, "notes": [l for l in said if l.startswith(("note", "skipped"))]}
    if r["state"] == "failed" and e.exists(): r["stderr"] = e.read_text(errors="replace").splitlines()[-12:]
    out[c.stem] = r
pathlib.Path(sys.argv[2]).write_text(json.dumps({"system": platform.platform(), "tests": out}, indent=1, ensure_ascii=False) + "\n")
P
echo "written: $out (what each said: $w)"
