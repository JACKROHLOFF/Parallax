#!/usr/bin/env python3
"""metal_check.py OUT ROOT...: translate every compiled Metal library inside some apps with the native build of Darling's translator
(native/indium/mtl2spv, or MTL2SPV=…; cloud/air2spv.sh builds one and calls this with --apps) and let spirv-val judge the result.
Prints one line per kind of fault, also for functions that the translator leaves out and for the silent kind: a branch that asks an undefined value. Runs three at a time."""
import collections, concurrent.futures, hashlib, mmap, os, pathlib, re, struct, subprocess, sys
LAB = pathlib.Path(__file__).resolve().parent.parent
VAL = os.environ.get("SPIRV_VAL") or next(str(p) for p in pathlib.Path("/nix/store").glob("*-spirv-tools-*/bin/spirv-val"))
TOOL = os.environ.get("MTL2SPV", str(LAB / "native/indium/mtl2spv"))
env = os.environ | {"LD_LIBRARY_PATH": next(str(p.parent) for p in pathlib.Path("/nix/store").glob("*-llvm-21*-lib/lib/libLLVM*.so"))}
def libraries(path):
    with path.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as d:
        i = 0
        while (i := d.find(b"MTLB", i)) >= 0:
            if i + 88 <= len(d):
                size, table = struct.unpack("<QQ", d[i + 16:i + 32])
                if 88 <= size <= len(d) - i and 88 <= table < size: yield d[i:i + size]
            i += 4
def undefined(spv):
    """How many branches ask a value that nobody computes: valid SPIR-V, but what such a shader draws is chance, mostly nothing."""
    words = struct.unpack(f"<{len(spv) // 4}I", spv[:len(spv) // 4 * 4]); at, unknown, asked = 5, set(), []
    while at < len(words):
        code, size = words[at] & 0xffff, words[at] >> 16
        if not size: break
        if code == 1: unknown.add(words[at + 2])                  # OpUndef
        elif code in (250, 251): asked.append(words[at + 1])      # OpBranchConditional, OpSwitch
        at += size
    return sum(a in unknown for a in asked)
def check(blob, out):
    out.with_suffix(".metallib").write_bytes(blob)
    r = subprocess.run([TOOL, out.with_suffix(".metallib"), out.with_suffix(".spv")], capture_output=True, text=True, errors="replace", timeout=90, env=env)
    faults = [("translator", l.strip()) for l in (r.stderr + r.stdout).splitlines() if l.strip()]
    # "left out NAME: REASON": the library goes on without that function. The reason counts, once for each function.
    faults = [("function left out", l.split(": ", 1)[1]) if (k, l[:9]) == ("translator", "left out ") else (k, l) for k, l in faults]
    if r.returncode: faults.append(("translator exit", str(r.returncode)))
    elif out.with_suffix(".spv").stat().st_size:
        v = subprocess.run([VAL, "--target-env", "vulkan1.3", out.with_suffix(".spv")], capture_output=True, text=True, timeout=90)
        if undefined(out.with_suffix(".spv").read_bytes()): faults.append(("silent", "a branch asks an undefined value"))
        if v.returncode: faults.append(("invalid", re.sub(r"%\w+|line \d+", "_", (v.stderr + v.stdout).strip().splitlines()[0])))
    return faults
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); seen, jobs, tally, first = set(), [], collections.Counter(), {}
with concurrent.futures.ThreadPoolExecutor(3) as pool:
    for root in map(pathlib.Path, sys.argv[2:]):
        for p in ([root] if root.is_file() else sorted(root.rglob("*"))):
            if p.is_symlink() or not p.is_file() or p.stat().st_size < 256: continue
            for blob in libraries(p):
                h = hashlib.sha256(blob).hexdigest()[:10]
                if h in seen: continue
                seen.add(h); jobs.append((f"{p.stem[:24]}-{h}", pool.submit(check, blob, out / f"{p.stem[:24]}-{h}".replace(" ", "_"))))
    good = 0
    for name, job in jobs:
        faults = job.result(); good += not faults
        for f in faults: tally[f] += 1; first.setdefault(f, name)
print(len(jobs), "libraries,", good, "without a complaint")
for f, n in tally.most_common(): print(n, *f, "| first in", first[f])
