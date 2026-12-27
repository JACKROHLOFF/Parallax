"""objects.py: what is in a Mach-O object file, function by function, so that two builds can be compared: functions(path) gives {name: fingerprint} for code and {name: fingerprint} for data. A fingerprint holds the
bytes and what they refer to by name or by content (a string, a selector, a class), never by place, so that a new line elsewhere in the file changes nothing. Tables of selectors: methods(path) gives {"-[Class sel]"}."""
import bisect, hashlib, re, struct


class Obj:
    def __init__(self, path):
        b = self.b = open(path, "rb").read(); n = struct.unpack_from("<I", b, 16)[0]; at = 32; symoff = nsyms = stroff = 0; self.sects, self.syms = [], []
        for _ in range(n):
            cmd, size = struct.unpack_from("<II", b, at)
            if cmd == 0x19:
                count = struct.unpack_from("<I", b, at + 64)[0]
                for i in range(count):
                    s = at + 72 + 80 * i; sect = b[s:s + 16].rstrip(b"\0").decode(); seg = b[s + 16:s + 32].rstrip(b"\0").decode()
                    addr, length, off, align, reloff, nreloc, flags = struct.unpack_from("<QQIIIII", b, s + 32); self.sects.append((seg, sect, addr, length, off, reloff, nreloc, flags))
            elif cmd == 2: symoff, nsyms, stroff, _ = struct.unpack_from("<IIII", b, at + 8)
            at += size
        for i in range(nsyms):
            x, t, sect, desc, value = struct.unpack_from("<IBBHQ", b, symoff + 16 * i); e = b.index(b"\0", stroff + x); self.syms.append((b[stroff + x:e].decode("utf-8", "replace"), t, sect, value))
        self.places = {}  # section: sorted [(address, name)]
        for name, t, sect, value in self.syms:
            if not t & 0xe0 and t & 0xe == 0xe: self.places.setdefault(sect - 1, []).append((value, name))
        for v in self.places.values(): v.sort()
        self.relocs = {}; self.memo = {}

    def reloc(self, k):
        if k not in self.relocs:
            seg, sect, addr, length, off, reloff, nreloc, flags = self.sects[k]; out = []
            for i in range(nreloc):
                a, info = struct.unpack_from("<iI", self.b, reloff + 8 * i); out.append((a, info & 0xffffff, info >> 25 & 3, info >> 27 & 1, info >> 28))
            out.sort(key=lambda r: r[0]); self.relocs[k] = ([r[0] for r in out], out)
        return self.relocs[k]

    def sect_at(self, address):
        for k, s in enumerate(self.sects):
            if s[2] <= address < s[2] + max(s[3], 1): return k

    def content(self, k, address, depth):
        """What lies at this place of a data section, by content."""
        key = (k, address)
        if key in self.memo: return self.memo[key]
        self.memo[key] = "again"; seg, sect, addr, length, off, *_ = self.sects[k]
        if self.sects[k][7] & 0xff == 2 or sect in ("__cstring", "__objc_methname", "__objc_methtype", "__objc_classname"): e = self.b.find(b"\0", off + address - addr); said = "s:" + self.b[off + address - addr:e].decode("utf-8", "replace")
        elif sect == "__text": said = "code:" + self.owner(k, address)
        elif self.sects[k][7] & 0xff in (1, 12): said = "zero"
        else:
            p = self.places.get(k, []); i = bisect.bisect_right(p, (address, "\xff")); end = next((a for a, _ in p[i:] if a > address), addr + length); end = min(end, address + 4096)
            if sect == "__cfstring": end = address + 32
            elif sect in ("__objc_selrefs", "__objc_classrefs", "__objc_superrefs"): end = address + 8
            elif sect.startswith("__literal"): end = address + int(re.sub(r"\D", "", sect) or 8)
            said = self.piece(k, address, end, depth + 1) if depth < 4 else "deep"
        self.memo[key] = said; return said

    def owner(self, k, address):
        p = self.places.get(k, []); i = bisect.bisect_right(p, (address, "\xff")) - 1
        return f"{plain(p[i][1])}+{address - p[i][0]}" if i >= 0 else "?"

    def target(self, k, r, raw, depth):
        a, num, length, ext, kind = r; more = {6: 1, 7: 2, 8: 4}.get(kind, 0)
        if ext:
            name, t, sect, value = self.syms[num]
            if t & 1 or not sect: return name, raw
            return ("code:" + plain(name) if self.sects[sect - 1][1] == "__text" else self.content(sect - 1, value, depth) if private(name) else "data:" + name), raw
        to = raw + (0 if kind in (0, 5) else self.sects[k][2] + a + 4 + more)
        s = self.sect_at(to) if num == 0 or not (self.sects[num - 1][2] <= to <= self.sects[num - 1][2] + self.sects[num - 1][3]) else num - 1
        return (self.content(s, to, depth) if s is not None else "?"), 0

    def piece(self, k, start, end, depth=0):
        """Bytes and references from start to end as one text."""
        seg, sect, addr, length, off, *_ = self.sects[k]; data = bytearray(self.b[off + start - addr:off + end - addr]); places, relocs = self.reloc(k); i = bisect.bisect_left(places, start - addr); refs = []
        while i < len(places) and places[i] < end - addr:
            r = relocs[i]; at = r[0] - (start - addr); n = 1 << r[2]; raw = int.from_bytes(data[at:at + n], "little", signed=True); said, rest = self.target(k, r, raw, depth); data[at:at + n] = b"\0" * n; refs.append(f"{at}:{r[4]}:{said}:{rest}"); i += 1
        return data.hex() + "|" + "|".join(refs)


def plain(name): return re.sub(r"\.\d+$", "", name)
def private(name): return name[0] in "lL" or bool(re.match(r"_OBJC_(SELECTOR|CLASSLIST)|___block_(descriptor|literal)|__OBJC_\$_|__OBJC_(CLASS|METACLASS)_RO|_switch\.table", name))


def functions(path):
    """({function: fingerprint}, {data: (fingerprint)}, {function: names of data it refers to}, {"-[Class sel]", ...})"""
    o = Obj(path); code, data, uses, methods = {}, {}, {}, set()
    for k, p in o.places.items():
        seg, sect, addr, length, off, *_, flags = o.sects[k]
        if seg in ("__DWARF", "__LD") or sect in ("__eh_frame", "__compact_unwind"): continue
        real = [(a, n) for a, n in p if sect != "__text" or n[0] not in "lL"]
        for i, (a, name) in enumerate(real):
            end = next((x for x, _ in real[i + 1:i + 4] if x > a), addr + length); said = "zero" + str(end - a) if flags & 0xff in (1, 12) else o.piece(k, a, end); mark = hashlib.md5(said.encode("utf-8", "replace")).hexdigest()[:16]
            if sect == "__text":
                if re.match(r"[-+]\[", name): methods.add(name)
                code[name] = mark; uses[name] = set(re.findall(r":data:([^:|]+)", said))
            else: data[name] = mark
    return code, data, uses, methods


if __name__ == "__main__":
    import sys, time
    t = time.time(); c, d, u, m = functions(sys.argv[1]); print(len(c), "functions", len(d), "data", len(m), "methods", f"{time.time() - t:.2f} s")
