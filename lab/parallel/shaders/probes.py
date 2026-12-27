#!/usr/bin/env python3
"""probes.py MSLC MSLC-SOURCE [BASELINE]: mslc's own tests that need neither spirv-val nor a driver: each file of tests/probes says "// EXPECT: valid" or "// EXPECT: error WORDS". Prints what does not hold; with BASELINE (another built mslc) only
what that one still did. Valid ones are also read by spvcheck.py. Options of a probe ("// ARGS: ...") are given to the compiler."""
import concurrent.futures, importlib.util, os, re, subprocess, sys, tempfile
from pathlib import Path

spec = importlib.util.spec_from_file_location("spvcheck", Path(__file__).with_name("spvcheck.py")); spv = importlib.util.module_from_spec(spec); spec.loader.exec_module(spv)
WORK = Path(tempfile.mkdtemp(prefix="probes"))


def holds(mslc, path):
    text = path.read_text(errors="replace"); expect = re.search(r"^// EXPECT: (\w+) ?(.*)$", text, re.M); args = re.search(r"^// (?:ARGS|OPTIONS|FLAGS): (.*)$", text, re.M)
    if not expect: return ""
    out = WORK / (re.sub(r"\W", "_", str(path))[-150:] + os.path.basename(mslc) + ".spv")
    try: r = subprocess.run([mslc, *(args[1].split() if args else []), "-o", str(out), str(path)], capture_output=True, text=True, errors="replace", timeout=60)
    except subprocess.TimeoutExpired: return "hangs"
    said = (r.stderr + r.stdout).strip()
    if expect[1] == "valid":
        if r.returncode: return "refused: " + said[:220]
        found = spv.check(out.read_bytes()) if out.exists() else []; out.unlink(missing_ok=True); return "WRONG " + found[0] if found else ""
    out.unlink(missing_ok=True)
    if not r.returncode: return "compiled, expected: " + expect[2][:120]
    return "" if expect[2].strip() in said or not expect[2].strip() else f"said {said[:160]!r}, expected {expect[2][:100]!r}"


def main():
    mslc, root = sys.argv[1], Path(sys.argv[2]); base = sys.argv[3] if len(sys.argv) > 3 else None; paths = sorted((root / "tests/probes").rglob("*.metal"))
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count() * 2) as pool: now = list(pool.map(lambda p: holds(mslc, p), paths))
    bad = [(p, w) for p, w in zip(paths, now) if w]
    if base: bad = [(p, w) for p, w in bad if not holds(base, p)]
    for p, w in bad: print(f"{p.relative_to(root / 'tests/probes')}: {w}")
    print(f"{len(paths)} probes, {len(bad)} do not hold" + (" that did" if base else ""))


if __name__ == "__main__": main()
