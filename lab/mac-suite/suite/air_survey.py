#!/usr/bin/env python3
"""air_survey.py OUT ROOT...: every Metal intrinsic the compiled shaders of some apps use, with one example call each.
Finds shader libraries inside any file, disassembles them (three at a time) and compares the names with those Darling's translator knows."""
import collections, concurrent.futures, hashlib, json, mmap, pathlib, re, struct, subprocess, sys, tempfile
LAB = pathlib.Path(__file__).resolve().parent.parent
DIS = LAB / "tools/bin/llvm-dis"
def modules(path):
    with path.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as d:
        i = 0
        while (i := d.find(b"\xde\xc0\x17\x0b", i)) >= 0:
            off, size = struct.unpack("<II", d[i + 8:i + 16])
            if off < 256 and 0 < size < 64 << 20 and d[i + off:i + off + 4] == b"BC\xc0\xde":
                yield d[i + off:i + off + size]
            i += 4
def read(blob):
    r = subprocess.run([DIS, "-", "-o", "-"], input=blob, capture_output=True, timeout=60)
    found, example = collections.Counter(), {}
    for line in r.stdout.decode(errors="replace").splitlines():
        for m in re.finditer(r"@(air\.[\w.]+)\(", line):
            if not line.startswith("declare"):
                found[m[1]] += 1; example.setdefault(m[1], line.strip()[:400])
    return r.returncode, found, example
out, total, where, example, bad = pathlib.Path(sys.argv[1]), collections.Counter(), collections.defaultdict(set), {}, 0
seen, jobs = set(), []
with concurrent.futures.ThreadPoolExecutor(3) as pool:
    for root in map(pathlib.Path, sys.argv[2:]):
        for p in ([root] if root.is_file() else sorted(root.rglob("*"))):
            if p.is_symlink() or not p.is_file() or p.stat().st_size < 256: continue
            for blob in modules(p):
                h = hashlib.sha256(blob).digest()
                if h not in seen: seen.add(h); jobs.append((p.name, pool.submit(read, blob)))
    for name, job in jobs:
        code, found, ex = job.result(); bad += code != 0; total += found
        for k in found: where[k].add(name); example.setdefault(k, ex[k])
out.write_text(json.dumps({k: {"uses": n, "in": sorted(where[k]), "example": example[k]} for k, n in sorted(total.items())}, indent=1))
print(len(jobs), "shader modules,", bad, "unreadable,", len(total), "different intrinsics")
