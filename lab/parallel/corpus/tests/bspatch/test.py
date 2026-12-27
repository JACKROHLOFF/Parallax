#!/usr/bin/env python3
"""test.py BSPATCH.C: builds bspatch and holds it against patches made here, in both forms, and against damaged ones (none may write outside its memory or hang). CC_LIBS: what links bzip2 (-lbz2)."""
import bz2, os, random, subprocess, sys, tempfile
from pathlib import Path

rng = random.Random(7)
os.environ["ASAN_OPTIONS"] = "detect_leaks=0"  # it ends right after


def number(v):
    b = bytearray(abs(v).to_bytes(8, "little"))
    b[7] |= 0x80 if v < 0 else 0
    return bytes(b)


def make(old, steps, magic):
    """STEPS: (from where in OLD, how many bytes taken over, changes in them, new bytes after)"""
    ctrl, diff, extra, new, at = b"", b"", b"", b"", 0
    for i, (start, n, changes, more) in enumerate(steps):
        piece = bytearray(old[start:start + n])
        for c in changes:
            piece[c] = (piece[c] + 77) % 256
        diff += bytes((a - b) % 256 for a, b in zip(piece, old[start:start + n]))
        extra += more
        new += bytes(piece) + more
        ctrl += number(n) + number(len(more)) + number((steps[i + 1][0] if i + 1 < len(steps) else start + n) - start - n)
    if magic == b"BSDIFF40":
        ctrl, diff, extra = bz2.compress(ctrl), bz2.compress(diff), bz2.compress(extra)
    return magic + number(len(ctrl)) + number(len(diff)) + number(len(new)) + ctrl + diff + extra, new


with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    subprocess.run([os.environ.get("CC", "cc"), "-O1", "-g", "-fsanitize=address,undefined", "-fno-sanitize-recover", "-w", "-o", t / "bspatch", sys.argv[1], *os.environ.get("CC_LIBS", "-lbz2").split()], check=True)
    good = bad = 0
    for magic in (b"BSDIFF40", b"BSDIFN40"):
        for size in (0, 1, 5000, 3000000):
            old = rng.randbytes(size)
            steps, first = [], True
            for _ in range(6):  # the first step begins at 0, as the format has it
                a = 0 if first else rng.randrange(size + 1)
                n, first = rng.randrange(size - a + 1), False
                steps.append((a, n, [rng.randrange(n) for _ in range(9)] if n else [], rng.randbytes(rng.randrange(900))))
            patch, new = make(old, steps, magic)
            (t / "old").write_bytes(old); (t / "patch").write_bytes(patch); os.chmod(t / "old", 0o751)
            subprocess.run([t / "bspatch", t / "old", t / "new", t / "patch"], check=True)
            assert (t / "new").read_bytes() == new and (t / "new").stat().st_mode & 0o777 == 0o751
            good += 1
        for _ in range(150):
            broken = bytearray(patch[:rng.choice([31, 40, 200, len(patch)])] if rng.random() < .4 else patch)
            for _ in range(3):
                broken[rng.randrange(min(len(broken), 400))] = rng.randrange(256)
            (t / "patch").write_bytes(broken)
            r = subprocess.run([t / "bspatch", t / "old", t / "new", t / "patch"], capture_output=True, text=True, timeout=20, env={**os.environ, "ASAN_OPTIONS": "allocator_may_return_null=1:detect_leaks=0"})
            assert "AddressSanitizer:" not in r.stderr and "runtime error" not in r.stderr, r.stderr[:1500]
            bad += 1
print(f"{good} patches right, {bad} damaged ones refused or harmless")
