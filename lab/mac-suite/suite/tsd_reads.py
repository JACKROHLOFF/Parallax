"""tsd_reads.py FOLDER...: which ARM programs and libraries of an app read the thread register themselves (macOS fills it, Linux doesn't)."""
import struct, sys
from pathlib import Path
import numpy as np
def arm(data):
    if len(data) < 32: return
    magic = struct.unpack(">I", data[:4])[0]
    if magic == 0xcafebabe:
        for i in range(min(struct.unpack(">I", data[4:8])[0], 8)):
            kind, _, at, size, _ = struct.unpack(">5I", data[8 + i * 20:28 + i * 20])
            if kind == 0x100000c: return data[at:at + size]
        return
    if data[:8] == bytes.fromhex("cffaedfe0c000001"): return data
def code(d):
    at = 32
    for _ in range(struct.unpack("<I", d[16:20])[0]):
        cmd, size = struct.unpack("<II", d[at:at + 8])
        if cmd == 0x19:
            for s in range(struct.unpack("<I", d[at + 64:at + 68])[0]):
                f = struct.unpack("<16s16sQQIIIIIIII", d[at + 72 + s * 80:at + 152 + s * 80])
                if f[8] & 0x80000400: yield f[0].rstrip(b"\0").decode(), np.frombuffer(d[f[4]:f[4] + f[3] // 4 * 4], "<u4")
        at += size
for top in sys.argv[1:]:
    for f in sorted(Path(top).rglob("*")):
        if f.is_symlink() or not f.is_file() or not (d := arm(f.read_bytes())): continue
        pairs = lone = 0
        for _, w in code(d):
            at = np.flatnonzero((w & 0xffffffe0) == 0xd53bd060)
            at = at[at + 1 < len(w)]
            nxt = w[at + 1]; r = w[at] & 31
            good = ((nxt & 0xfffffc00) == 0x927df000) & ((nxt & 31) == r) & ((nxt >> 5 & 31) == r)
            pairs += int(good.sum()); lone += int((~good).sum())
        if pairs or lone: print(f"{pairs:5} pairs {lone:4} other  {'program' if d[12] == 2 else 'library'}  {f.relative_to(top)}")
