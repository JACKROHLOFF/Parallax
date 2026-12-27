#!/usr/bin/env python3
"""unkept.py PARTS SRC [--all]: messages that Darling's own libraries send and that no built library answers. An app that gets there ends with "unrecognized selector". A join of two branches that keeps the call
and drops the method leaves just that, and no compiler says a word when a header still promises the method.

PARTS: a folder with built libraries (lab: parts-whole). SRC: the source they were built from, to leave out what is only sent after asking respondsToSelector:, and to say where it is sent.
Reads the libraries' own tables (Mach-O, 64 bits): the selectors sent, the methods of classes, categories and protocols. Seconds, nothing is run.
Prints: the selector, the libraries that send it, and the places in the source. --all: also those that are asked for first or that only a protocol promises (a delegate answers those)."""
import collections, os, re, struct, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path


class Image:
    def __init__(self, data):
        self.d, self.segments, self.sections = data, [], {}
        at = 32
        for _ in range(struct.unpack_from("<I", data, 16)[0]):
            kind, size = struct.unpack_from("<II", data, at)
            if kind == 0x19:
                vm, length, off, flen = struct.unpack_from("<QQQQ", data, at + 24); self.segments.append((vm, off, flen))
                for k in range(struct.unpack_from("<I", data, at + 64)[0]):
                    s = at + 72 + 80 * k
                    self.sections.setdefault(data[s:s + 16].rstrip(b"\0").decode(), []).append(struct.unpack_from("<QQI", data, s + 32))
            at += size
        self.base = min((vm for vm, _, n in self.segments if n), default=0)

    def off(self, a):
        for vm, off, n in self.segments:
            if vm <= a < vm + n: return a - vm + off
        return None

    def pointer(self, a):
        """a pointer in the file: plain, or a link of the chained kind (its lower 36 bits are the place)"""
        o = self.off(a)
        if o is None: return 0
        v = struct.unpack_from("<Q", self.d, o)[0]
        if self.off(v) is not None: return v
        if v >> 63: return 0  # filled in from another library
        for w in (v & 0xFFFFFFFFF, (v & 0xFFFFFFFFF) + self.base):
            if w and self.off(w) is not None: return w
        return 0

    def text(self, a):
        o = self.off(a) if a else None
        return self.d[o:self.d.index(b"\0", o)].decode(errors="replace") if o is not None else ""

    def pointers(self, name):
        for vm, n, _ in self.sections.get(name, []):
            for a in range(vm, vm + n - 7, 8): yield self.pointer(a)

    def methods(self, a):
        o = self.off(a) if a else None
        if o is None: return
        flags, n = struct.unpack_from("<II", self.d, o); size = flags & 0xFFFC
        if n > 100000: return
        for k in range(n):
            e = a + 8 + k * size
            if flags & 0x80000000:  # places counted from here, by way of the selector's own reference
                ref = e + struct.unpack_from("<i", self.d, self.off(e))[0]; yield self.text(ref) if flags & 0x40000000 else self.text(self.pointer(ref))
            else: yield self.text(self.pointer(e))


def read(path):
    data = Path(path).read_bytes()
    if data[:4] != b"\xcf\xfa\xed\xfe":
        if data[:4] != b"\xca\xfe\xba\xbe": return None
        n = struct.unpack_from(">I", data, 4)[0]; slices = [struct.unpack_from(">IIIII", data, 8 + 20 * k) for k in range(n)]
        whole = next((s for s in slices if s[0] == 0x01000007), slices[-1]); data = data[whole[2]:whole[2] + whole[3]]
        if data[:4] != b"\xcf\xfa\xed\xfe": return None
    m = Image(data); sent = {m.text(p) for p in m.pointers("__objc_selrefs")}; has, promised = set(), set()
    for c in m.pointers("__objc_classlist"):
        for k in (c, m.pointer(c)):  # the class and its class of class
            ro = m.pointer(k + 32) & ~7 if k else 0
            if ro: has.update(m.methods(m.pointer(ro + 32)))
    for name in ("__objc_catlist", "__objc_catlist2"):
        for c in m.pointers(name):
            if c: has.update(m.methods(m.pointer(c + 16))); has.update(m.methods(m.pointer(c + 24)))
    for p in m.pointers("__objc_protolist"):
        for k in range(4):
            if p: promised.update(m.methods(m.pointer(p + 24 + 8 * k)))
    return str(path), sent, has, promised


OTHERS = re.compile(r"[dD]elegate|[dD]ata[sS]ource|respondsTo|NSSelectorFromString|\bowner\b")  # the app's own objects answer those


def main(parts, src, everything=False):
    files = [p for p in Path(parts).rglob("*") if p.is_file() and not p.is_symlink() and p.stat().st_size > 4096 and p.open("rb").read(4) in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe")]
    with ProcessPoolExecutor(int(os.environ.get("JOBS", "3"))) as pool: got = [r for r in pool.map(read, files, chunksize=8) if r]
    has, promised, by = set(), set(), collections.defaultdict(set)
    for path, sent, h, p in got:
        has |= h; promised |= p
        for s in sent: by[s].add(Path(path).name)
    open_ = {s: w for s, w in by.items() if s and s not in has and (everything or s not in promised)}
    print(f"{len(got)} libraries, {len(by)} selectors sent, {len(has)} implemented; {len(open_)} sent and implemented nowhere", file=sys.stderr)
    # where the source sends it: the first part of the selector with its colon, in a message
    first = {s: s.split(":")[0] + (":" if ":" in s else "") for s in open_}
    words = sorted({f for f in first.values() if len(f) > 3})
    Path("/tmp/unkept.words").write_text("\n".join(words))
    r = subprocess.run(["grep", "-rnFw", "-f", "/tmp/unkept.words", "--include=*.m", "--include=*.mm", str(src)], capture_output=True, text=True, errors="replace").stdout.split("\n")
    places, asked = collections.defaultdict(list), set()
    for line in r:
        m = re.match(r"([^:]+):(\d+):(.*)", line)
        if not m or "/tests/" in m[1] or "/test/" in m[1]: continue
        for w in re.findall(r"[A-Za-z_]\w*:?", m[3]):
            places[w].append((str(Path(m[1]).relative_to(src)), m[2], m[3].strip()))
        for s in re.findall(r"@selector\(\s*([\w:]+)\s*\)", m[3]): asked.add(s)
    for s, w in sorted(open_.items(), key=lambda x: (-len(x[1]), x[0])):
        if s in asked and not everything: continue
        at = [p for p in places.get(first[s], []) if not p[2].startswith(("//", "*", "- (", "+ (", "/*")) and "[" in p[2] and not (OTHERS.search(p[2]) and not everything)][:3]
        if not at and not everything: continue
        print(f"{s:58} {', '.join(sorted(w)[:3]):40} " + "; ".join(f"{a}:{b}" for a, b, _ in at))


if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], "--all" in sys.argv)
