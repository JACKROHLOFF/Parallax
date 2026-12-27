"""methods.py ROOT[:OVERLAY] APP...: the Objective-C methods apps call that neither they nor this Darling implement, most wanted first.
ROOT is $DARLING/opt; APP an unpacked .app folder. Apple Silicon halves. Reads files only. A name listed here can also be one the app
only asks about (respondsToSelector:) or gets from a library it brings under another name; look before writing anything."""
import os, re, struct, subprocess, sys, collections
from concurrent.futures import ThreadPoolExecutor
def slices(b):
    if b[:4] in (b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf"):
        wide = b[3] == 0xbf
        for i in range(struct.unpack(">I", b[4:8])[0]):
            c, _, o, n = struct.unpack(">IIQQ", b[8 + 32 * i:32 + 32 * i]) if wide else struct.unpack(">IIII", b[8 + 20 * i:24 + 20 * i])
            if c == 0x100000c: return b[o:o + n]
        return b""
    return b if b[:4] == b"\xcf\xfa\xed\xfe" and struct.unpack("<I", b[4:8])[0] == 0x100000c else b""
class Macho:
    def __init__(self, path):
        self.b = b = slices(open(path, "rb").read()); self.segs, self.sects, self.fmt, self.base = [], {}, None, 0
        if not b: return
        at = 32
        for _ in range(struct.unpack("<I", b[16:20])[0]):
            cmd, size = struct.unpack("<II", b[at:at + 8])
            if cmd == 0x19:
                name = b[at + 8:at + 24].rstrip(b"\0"); va, vs, fo, fs = struct.unpack("<QQQQ", b[at + 24:at + 56]); self.segs.append((va, vs, fo, fs))
                if name == b"__TEXT": self.base = va
                for i in range(struct.unpack("<I", b[at + 64:at + 68])[0]):
                    s = at + 72 + 80 * i; a, n, o = struct.unpack("<QQI", b[s + 32:s + 52]); self.sects.setdefault(b[s:s + 16].rstrip(b"\0").decode(), []).append((a, n, o))
            elif cmd == 0x80000034:
                o = struct.unpack("<I", b[at + 8:at + 12])[0]; st = o + struct.unpack("<I", b[o + 4:o + 8])[0]
                for i in range(struct.unpack("<I", b[st:st + 4])[0]):
                    so = struct.unpack("<I", b[st + 4 + 4 * i:st + 8 + 4 * i])[0]
                    if so: self.fmt = struct.unpack("<H", b[st + so + 6:st + so + 8])[0]
            at += size
    def off(self, va):
        for a, n, o, f in self.segs:
            if a <= va < a + f: return va - a + o
    def ptr(self, va):
        o = self.off(va)
        if o is None: return 0
        v = struct.unpack("<Q", self.b[o:o + 8])[0]
        if self.fmt is None: return v
        if v >> 63: return 0
        v &= 0xfffffffff
        return v + self.base if self.fmt == 6 else v
    def text(self, va):
        o = self.off(va) if va else None
        return self.b[o:self.b.index(b"\0", o)].decode("utf-8", "replace") if o is not None else ""
    def u32(self, va):
        o = self.off(va); return struct.unpack("<I", self.b[o:o + 4])[0] if o is not None else 0
    def methods(self, va, out):
        if not va or self.off(va) is None: return
        flags, n = self.u32(va), self.u32(va + 4)
        for i in range(min(n, 20000)):
            if flags & 0x80000000:
                e = va + 8 + 12 * i; d = struct.unpack("<i", struct.pack("<I", self.u32(e)))[0]; out.add(self.text(self.ptr(e + d)))
            else: out.add(self.text(self.ptr(va + 8 + (flags & 0xfffc) * i)))
    def defined(self):
        out = set()
        for a, n, _ in self.sects.get("__objc_classlist", []) + self.sects.get("__objc_nlclslist", []):
            for i in range(n // 8):
                c = self.ptr(a + 8 * i)
                for k in (c, self.ptr(c) if c else 0):
                    if k: ro = self.ptr(k + 32) & ~7; self.methods(self.ptr(ro + 32) if ro else 0, out)
        for a, n, _ in self.sects.get("__objc_catlist", []) + self.sects.get("__objc_nlcatlist", []):
            for i in range(n // 8):
                c = self.ptr(a + 8 * i)
                if c: self.methods(self.ptr(c + 16), out); self.methods(self.ptr(c + 24), out)
        return out
    def used(self): return {self.text(self.ptr(a + 8 * i)) for a, n, _ in self.sects.get("__objc_selrefs", []) for i in range(n // 8)}
def machos(top):
    for d, ds, fs in os.walk(top):
        ds[:] = [x for x in ds if x not in ("Headers", "Resources") or top.endswith(".app")]
        for f in fs:
            p = os.path.join(d, f)
            if os.path.islink(p) or not os.path.isfile(p): continue
            try:
                with open(p, "rb") as h: m = h.read(4)
            except OSError: continue
            if m in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf"): yield p
def safe(p, what):
    try: return getattr(Macho(p), what)()
    except (struct.error, ValueError, IndexError, RecursionError): return set()
if __name__ == "__main__":
    ours = set(); roots = sys.argv[1].split(":")
    for r in roots:
        for p in machos(r): ours |= safe(p, "defined")
    print(len(ours), "method names in Darling"); wanted = collections.defaultdict(set); where = {}
    for app in sys.argv[2:]:
        files = list(machos(app)); own = set().union(*(safe(p, "defined") for p in files)); name = os.path.basename(app)[:-4]
        for p in files:
            for s in safe(p, "used") - own - ours:
                if s: wanted[s].add(name); where.setdefault((s, name), os.path.basename(p))
    for s, a in sorted(wanted.items(), key=lambda x: (-len(x[1]), x[0])): print(len(a), s, " ".join(f"{n}({where[s, n]})" if where[s, n] != n else n for n in sorted(a)))
