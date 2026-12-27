"""machread.py FILE ADDRESS...: what a 64-bit Mach-O holds at these addresses: a pointer, the text it leads to, a constant NSString or a selector. For apps' own files, not Apple's."""
import struct, sys
d = open(sys.argv[1], "rb").read()
segs, at = [], 32
for _ in range(struct.unpack_from("<I", d, 16)[0]):
    cmd, size = struct.unpack_from("<II", d, at)
    if cmd == 0x19: name = d[at + 8:at + 24].rstrip(b"\0").decode(); segs.append((name, *struct.unpack_from("<QQQQ", d, at + 24)))
    at += size
def where(a): return next((o + a - v for n, v, vs, o, fs in segs if v <= a < v + fs and n != "__PAGEZERO"), None)
def u64(a): o = where(a); return struct.unpack_from("<Q", d, o)[0] if o is not None else 0
def text(a):
    o = where(a)
    if o is None: return None
    s = d[o:o + 200].split(b"\0")[0]
    return s.decode("latin1") if len(s) > 1 and all(32 <= c < 127 for c in s) else None
def follow(p):  # chained fixups keep the target in the low 36 or 32 bits
    return [q for q in (p, p & 0xfffffffff, p & 0xffffffff) if where(q)]
for word in sys.argv[2:]:
    a = int(word, 16); found = []
    if text(a): found.append(f"text {text(a)!r}")
    for q in follow(u64(a)):
        if text(q): found.append(f"-> {text(q)!r}"); break
    for q in follow(u64(a + 16)):
        if text(q) and u64(a + 24) == len(text(q)): found.append(f"NSString {text(q)!r}"); break
    print(word, hex(u64(a)), *found)
