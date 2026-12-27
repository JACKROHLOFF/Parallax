#!/usr/bin/env python3
"""lazy_offsets.py FILE-OR-FOLDER...: programs whose lazy pointers would be bound to the wrong name if each were bound at its first call.

A lazy pointer leads to a helper that pushes a number: where in the lazy binding table the name of this pointer stands. Apple's newer linker writes 0 there for some pointers, which is the entry of another one.
macOS 12 and later doesn't show it, for it binds all pointers at launch and never looks at the number. A loader that binds at the first call (dyld 2, as in Darling) calls some other function instead.
Prints for each such program how many pointers are wrong, and at the end how many of the programs. Found in FlowVision 1.8 (swift_getGenericMetadata led to JSONDecoder.decode)."""
import os, struct, sys
from pathlib import Path


def halves(d):
    if d[:4] == b"\xca\xfe\xba\xbe":
        for i in range(min(struct.unpack(">I", d[4:8])[0], 8)):
            cpu, _, at, size, _ = struct.unpack(">5I", d[8 + 20 * i:28 + 20 * i])
            yield cpu, d[at:at + size]
    elif d[:4] == b"\xcf\xfa\xed\xfe":
        yield struct.unpack("<I", d[4:8])[0], d


def uleb(d, i):
    v = s = 0
    while True:
        b = d[i]; i += 1; v |= (b & 127) << s; s += 7
        if b < 128: return v, i


def wrong(cpu, m):
    """(pointers, those whose helper names the entry of another one)"""
    o, segments, lazy, info = 32, [], [], None
    for _ in range(struct.unpack("<I", m[16:20])[0]):
        c, size = struct.unpack("<II", m[o:o + 8])
        if c == 0x19:
            vm, vs, fo, _ = struct.unpack("<4Q", m[o + 24:o + 56]); segments.append((vm, vs, fo))
            for k in range(struct.unpack("<I", m[o + 64:o + 68])[0]):
                q = o + 72 + 80 * k
                if struct.unpack("<I", m[q + 64:q + 68])[0] & 255 == 7: lazy.append(struct.unpack("<QQ", m[q + 32:q + 48]))
        if c & 0x7fffffff == 0x22: info = struct.unpack("<10I", m[o + 8:o + 48])
        o += size
    if not info or not info[7] or not lazy: return 0, 0
    at = lambda v: next((fo + v - vm for vm, vs, fo in segments if vm <= v < vm + vs), None)
    table, n, bad, other = m[info[6]:info[6] + info[7]], 0, 0, {}
    for start, size in lazy:
        for p in range(start, start + size, 8):
            h = at(struct.unpack("<Q", m[at(p):at(p) + 8])[0])
            if h is None: continue
            if cpu == 0x1000007:
                if m[h] != 0x68: continue
                number = struct.unpack("<I", m[h + 1:h + 5])[0]
            else: number = struct.unpack("<I", m[h + 8:h + 12])[0]
            if number >= len(table) or table[number] & 0xF0 != 0x70: continue
            n += 1
            if segments[table[number] & 15][0] + uleb(table, number + 1)[0] != p: other[p] = number
    if other:  # another pointer's entry does no harm when it has the same name
        i, begin, where, name, entries, own = 0, 0, 0, b"", {}, {}
        while i < len(table):
            op, start = table[i] & 0xF0, i
            if op == 0x70: begin, (skip, i) = start, uleb(table, i + 1); where = segments[table[start] & 15][0] + skip
            elif op == 0x40: end = table.index(b"\0", i); name, i = table[i + 1:end], end + 1
            elif op in (0x20, 0x60): i = uleb(table, i + 1)[1]
            else: i += 1
            if op == 0x90: entries[begin] = own[where] = name
        bad = sum(own.get(p) != entries.get(k) for p, k in other.items())
    return n, bad


def main():
    seen = found = 0
    for top in sys.argv[1:]:
        for p in [Path(top)] if Path(top).is_file() else (Path(h) / f for h, _, fs in os.walk(top) for f in fs):
            try:
                if p.is_symlink() or p.stat().st_size < 4096: continue
                with open(p, "rb") as f:
                    if f.read(4) not in (b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe"): continue
                    f.seek(0); d = f.read()
                results = [(cpu, *wrong(cpu, m)) for cpu, m in halves(d) if cpu in (0x1000007, 0x100000C)]
            except (OSError, struct.error, IndexError, TypeError): continue
            seen += any(r[1] for r in results)
            if any(r[2] for r in results):
                found += 1
                print(p, "; ".join(f"{'Intel' if c == 0x1000007 else 'Apple Silicon'}: {b} of {n} wrong" for c, n, b in results))
    print(f"{found} of {seen} programs with lazy pointers have wrong ones")


if __name__ == "__main__":
    main()
