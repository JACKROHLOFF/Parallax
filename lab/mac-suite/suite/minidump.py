"""minidump.py FILE...: which program crashed, why, and the crashing thread's callers (frame pointers, ARM or Intel)."""
import bisect, struct, subprocess, sys
def read(path):
    d = open(path, "rb").read(); n, at = struct.unpack_from("<II", d, 8); dirs = {}
    for i in range(n):
        t, size, rva = struct.unpack_from("<III", d, at + 12 * i); dirs.setdefault(t, (size, rva))
    def text(rva): l, = struct.unpack_from("<I", d, rva); return d[rva + 4:rva + 4 + l].decode("utf-16le", "replace")
    mods = []
    if 4 in dirs:
        size4, r = dirs[4]; c, = struct.unpack_from("<I", d, r); r += size4 - 4 - 108 * c  # some writers pad the count
        for i in range(c):
            base, size, _, _, name = struct.unpack_from("<QIIII", d, r + 4 + 108 * i); mods.append((base, size, text(name)))
    mods.sort()
    def where(a):
        i = bisect.bisect_right(mods, (a, 1 << 62, "")) - 1
        if i >= 0 and a < mods[i][0] + mods[i][1]: return f"{mods[i][2]}+{a - mods[i][0]:#x}"
        return hex(a)
    print("==", path, len(d), "bytes; first module", mods[0][2] if mods else "?")
    mem = []
    if 5 in dirs:
        r = dirs[5][1]; c, = struct.unpack_from("<I", d, r)
        for i in range(c): a, s, o = struct.unpack_from("<QII", d, r + 4 + 16 * i); mem.append((a, s, o))
    if 3 in dirs:
        size3, r = dirs[3]; c, = struct.unpack_from("<I", d, r); r += size3 - 4 - 48 * c
        for i in range(c): a, s, o = struct.unpack_from("<QII", d, r + 4 + 48 * i + 24); mem.append((a, s, o))
    def q(a):
        for m, s, o in mem:
            if m <= a <= m + s - 8: return struct.unpack_from("<Q", d, o + a - m)[0]
    if 6 not in dirs: print("no exception in it"); return
    r = dirs[6][1]; tid, _, code, flags, _, addr, np, _ = struct.unpack_from("<IIIIQQII", d, r); info = struct.unpack_from(f"<{min(np, 15)}Q", d, r + 40)
    cs, crva = struct.unpack_from("<II", d, r + 160)
    print(f"thread {tid} exception {code:#x} flags {flags:#x} at {where(addr)} info {[hex(x) for x in info]}; context {cs} bytes")
    f, = struct.unpack_from("<I", d, crva)
    if cs in (912, 796) or f & 0x400000 or f & 0x80000000:  # arm64: flags, cpsr, x0-x28, fp, lr, sp, pc
        regs = struct.unpack_from("<33Q", d, crva + 8); fp, lr, sp, pc = regs[29:33]
        print("x0-x8", [hex(x) for x in regs[:9]])
    else:
        g = struct.unpack_from("<17Q", d, crva + 120); sp, fp, pc = g[4], g[5], g[16]; lr = 0
    print("  ", where(pc)); print("  ", where(lr))
    for _ in range(40):
        a, b = q(fp) if fp else None, q(fp + 8) if fp else None
        if not b: break
        print("  ", where(b)); fp = a
for p in sys.argv[1:]:
    try: read(p)
    except Exception as e: print(p, "unreadable:", repr(e))
