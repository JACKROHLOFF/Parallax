"""meta.py: reads the Objective-C tables of a built 64-bit library itself, all of them: classes with both kinds of methods, what they inherit from and take up, their variables, and the categories, also on
classes of other libraries. (llvm-objdump leaves out most metaclasses where addresses are kept in fixup chains.) The layouts are those of the open source objc4 (objc-runtime-new.h) and dyld (fixup-chains.h).

  python3 meta.py LIBRARY ARCH [CLASS...]"""
import bisect, collections, re, struct, sys
from pathlib import Path

CPU = {"arm64": 0x100000c, "x86_64": 0x1000007}
# Bodies that do nothing: on x86, with or without a frame, what puts zeros or one small number where a result is expected; on ARM, the same instructions as numbers
X86 = {"nothing": re.compile(rb"(?:\x55\x48\x89\xe5)?(?:\x5d)?\xc3", re.S),
       "zero": re.compile(rb"(?:\x55\x48\x89\xe5)?(?:\x31\xc0|\x0f\x57\xc0|\x0f\x57\xc9|\x66\x0f\xef\xc0|\x31\xd2|\x45?\x31[\xc0\xd2])+(?:\x5d)?\xc3", re.S),
       "constant": re.compile(rb"(?:\x55\x48\x89\xe5)?(?:\xb8....|\xb0.)(?:\x5d)?\xc3", re.S)}
ZEROS = {0x52800000, 0xd2800000, 0x2a1f03e0, 0xaa1f03e0, 0xaa1f03e1, 0xd2800001, 0x2f00e400, 0x2f00e401, 0x2f00e402, 0x2f00e403, 0x9e6703e0, 0x9e6703e1, 0x9e6703e2, 0x9e6703e3, 0x1e2703e0}
TELL = {"_objc_msgSend", "_sel_getName", "_NSStringFromSelector", "_NSStringFromClass", "_object_getClass", "_objc_opt_class", "_object_getClassName", "_NSLog"}  # all that a method calls that only says it isn't written


def uleb(b, at):
    out = shift = 0
    while True:
        x = b[at]; at += 1
        out |= (x & 0x7f) << shift; shift += 7
        if not x & 0x80: return out, at


def sleb(b, at):
    out = shift = 0
    while True:
        x = b[at]; at += 1
        out |= (x & 0x7f) << shift; shift += 7
        if not x & 0x80: return (out - (1 << shift) if x & 0x40 else out), at


class Image:
    def __init__(self, path, arch):
        b, self.start = Path(path).read_bytes(), 0  # start: where in the file this processor's part begins
        if b[:4] in (b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf"):
            wide = b[3] == 0xbf
            for k in range(struct.unpack(">I", b[4:8])[0]):
                x = struct.unpack(">IIQQII", b[8 + 32 * k:40 + 32 * k]) if wide else struct.unpack(">5I", b[8 + 20 * k:28 + 20 * k])
                if x[0] == CPU[arch]: b, self.start = b[x[2]:x[2] + x[3]], x[2]; break
            else: b = b""
        self.arm = arch == "arm64"
        self.b, self.segments, self.sections, self.bound, self.imports, self.format, self.base = b, [], collections.defaultdict(list), {}, [], None, 0
        if b[:4] != b"\xcf\xfa\xed\xfe" or struct.unpack("<I", b[4:8])[0] != CPU[arch]: self.b = b""; return
        begin = None
        q, chained, info, self.functions, self.names = 32, None, None, [], None
        for _ in range(struct.unpack("<I", b[16:20])[0]):
            cmd, size = struct.unpack("<II", b[q:q + 8])
            if cmd == 0x19:  # LC_SEGMENT_64
                name = b[q + 8:q + 24].rstrip(b"\0").decode()
                vm, _, off, length = struct.unpack("<4Q", b[q + 24:q + 56])
                self.segments.append((vm, off, length))
                if name == "__TEXT": self.base = vm
                for k in range(struct.unpack("<I", b[q + 64:q + 68])[0]):
                    s = q + 72 + 80 * k
                    at, long = struct.unpack("<QQ", b[s + 32:s + 48])
                    self.sections[b[s:s + 16].rstrip(b"\0").decode()].append((at, long))
            elif cmd == 0x80000034: chained = struct.unpack("<II", b[q + 8:q + 16])
            elif cmd == 0x26: begin = struct.unpack("<II", b[q + 8:q + 16])
            elif cmd in (0x22, 0x80000022): info = struct.unpack("<10I", b[q + 8:q + 48])
            q += size
        if begin:  # where each function starts
            at, vm = begin[0], self.base
            while at < sum(begin) and b[at]: n, at = uleb(b, at); vm += n; self.functions.append(vm)
        if chained: self.chains(*chained)
        elif info:
            for off, size in (info[2:4], info[4:6], info[6:8]): self.binds(b[off:off + size])

    def chains(self, off, size):
        b = self.b[off:off + size]
        _, starts, imports, symbols, count, kind, _ = struct.unpack("<7I", b[:28])
        for k in range(count):
            if kind == 3: x = struct.unpack("<Q", b[imports + 16 * k:imports + 16 * k + 8])[0]; at = x >> 32
            else: x = struct.unpack("<I", b[imports + (4 if kind == 1 else 8) * k:imports + (4 if kind == 1 else 8) * k + 4])[0]; at = x >> 9
            self.imports.append(b[symbols + at:b.index(b"\0", symbols + at)].decode())
        for k in range(struct.unpack("<I", b[starts:starts + 4])[0]):
            if to := struct.unpack("<I", b[starts + 4 + 4 * k:starts + 8 + 4 * k])[0]: self.format = struct.unpack("<H", b[starts + to + 6:starts + to + 8])[0]

    def binds(self, b):
        at, segment, off, name, step = 0, 0, 0, "", 8
        while at < len(b):
            op, x = b[at] & 0xf0, b[at] & 0xf; at += 1
            if op == 0x20 or op == 0x60 and False: _, at = uleb(b, at)
            elif op == 0x40: end = b.index(b"\0", at); name = b[at:end].decode(); at = end + 1
            elif op == 0x60: _, at = sleb(b, at)
            elif op == 0x70: segment = x; off, at = uleb(b, at)
            elif op == 0x80: n, at = uleb(b, at); off = off + n & (1 << 64) - 1
            elif op in (0x90, 0xa0, 0xb0, 0xc0):
                n = skip = 0; times = 1
                if op == 0xa0: skip, at = uleb(b, at)
                elif op == 0xb0: skip = x * 8
                elif op == 0xc0: times, at = uleb(b, at); skip, at = uleb(b, at)
                for _ in range(times):
                    if segment < len(self.segments): self.bound[self.segments[segment][0] + off] = name
                    off = off + step + skip & (1 << 64) - 1

    def at(self, vm):
        for start, off, length in self.segments:
            if start <= vm < start + length: return off + vm - start
        return None

    def pointer(self, vm):
        """(address, None) or (None, symbol) or (0, None)"""
        o = self.at(vm)
        if o is None: return 0, None
        raw = struct.unpack("<Q", self.b[o:o + 8])[0]
        if self.format is None: return (0, self.bound[vm]) if vm in self.bound else (raw & 0x7ffffffffffff, None)
        if not raw: return 0, None
        if self.format in (2, 6): return (0, self.imports[raw & 0xffffff]) if raw >> 63 else ((raw & 0xfffffffff) + (self.base if self.format == 6 else 0), None)
        bind, auth = raw >> 62 & 1, raw >> 63  # arm64e and its kin
        if bind: return 0, self.imports[raw & (0xffffff if self.format == 12 else 0xffff)]
        return ((raw & 0xffffffff) + self.base if auth else (raw & 0x7ffffffffff) + (self.base if self.format in (9, 12) else 0)), None

    def text(self, vm):
        o = self.at(vm)
        return "" if o is None else self.b[o:self.b.index(b"\0", o)].decode("utf-8", "replace")

    def methods(self, vm, does=None):
        """{selector: types}; does: gets {selector: how it does nothing} of those that do nothing"""
        o, out = self.at(vm) if vm else None, {}
        if o is None: return out
        flags, count = struct.unpack("<II", self.b[o:o + 8])
        for k in range(count):
            if flags >> 31:
                at = vm + 8 + 12 * k; p = self.at(at); name, types, imp = struct.unpack("<3i", self.b[p:p + 12])
                sel, imp = self.text(at + name if flags >> 30 & 1 else self.pointer(at + name)[0]), at + 8 + imp
                out[sel] = self.text(at + 4 + types)
            else:
                at = vm + 8 + (flags & 0xfffc) * k
                sel, imp = self.text(self.pointer(at)[0]), self.pointer(at + 16)[0]
                out[sel] = self.text(self.pointer(at + 8)[0])
            if does is not None and (how := self.idle(imp)): does[sel] = how
        return out

    def called(self, address):
        """The name of the function of another library that a stub in this one leads to"""
        if self.names is None:
            self.names = {}
            for at, size in self.sections.get("__stubs", ()):
                step = 12 if self.arm else 6
                for a in range(at, at + size - step + 1, step):
                    o = self.at(a)
                    if self.arm:
                        w = struct.unpack("<3I", self.b[o:o + 12])
                        page = (w[0] >> 5 & 0x7ffff) << 2 | w[0] >> 29 & 3
                        slot = (a & ~0xfff) + ((page - (1 << 21) if page >> 20 else page) << 12) + ((w[1] >> 10 & 0xfff) << 3)
                    else: slot = a + 6 + struct.unpack("<i", self.b[o + 2:o + 6])[0]
                    self.names[a] = self.pointer(slot)[1] or self.bound.get(slot)
        return self.names.get(address)

    def idle(self, imp):
        """How a method does nothing: "nothing", "zero" (gives 0, no or nil), "constant N" (always the same number), "says" (only tells the log that it isn't written); "" for one that does something"""
        o = self.at(imp) if imp else None
        if o is None: return ""
        k = bisect.bisect_right(self.functions, imp)
        size = min(self.functions[k] - imp if k < len(self.functions) else 256, 256)
        body = self.b[o:o + size]
        calls = []
        if self.arm:
            words = struct.unpack(f"<{len(body) // 4}I", body[:len(body) // 4 * 4])
            for n, w in enumerate(words):
                if w == 0xd65f03c0:
                    if n < 6 and all(x in ZEROS for x in words[:n]): return "zero" if n else "nothing"
                    if n == 1 and words[0] & 0x7fe0001f == 0x52800000: return f"constant {words[0] >> 5 & 0xffff}"
                    break
                if w >> 26 in (0x25, 0x05):  # bl, b
                    to = w & 0x3ffffff
                    calls.append(self.called(imp + 4 * n + 4 * (to - (1 << 26) if to >> 25 else to)))
                    if w >> 26 == 0x05: break
                if w >> 24 == 0x54 or w >> 25 & 0x3f in (0x1a, 0x1b): return ""  # it decides something
            else: return ""
        else:
            for how, x in X86.items():
                if m := x.match(body): return how if how != "constant" else f"constant {next(int.from_bytes(body[k + 1:k + (5 if body[k] == 0xb8 else 2)], 'little') for k in (0, 4) if body[k] in (0xb0, 0xb8))}"
            if len(body) > 200: return ""
            for m in re.finditer(rb"[\xe8\xe9](....)|\xff[\x15\x25](....)", body, re.S):
                to = imp + m.end() + struct.unpack("<i", m[1] or m[2])[0]
                if name := self.called(to) if m[1] else self.pointer(to)[1] or self.bound.get(to): calls.append(name)
        return "says" if "_NSLog" in calls and calls[-1] == "_NSLog" and {"_sel_getName", "_NSStringFromSelector"} & set(calls) and set(calls) <= TELL and calls.count("_objc_msgSend") < 3 else ""

    def protocols(self, vm):
        o = self.at(vm) if vm else None
        if o is None: return set()
        return {self.text(self.pointer(self.pointer(vm + 8 + 8 * k)[0] + 8)[0]) for k in range(struct.unpack("<Q", self.b[o:o + 8])[0])} - {""}

    def variables(self, vm):
        o, out = self.at(vm) if vm else None, []
        if o is None: return out
        size, count = struct.unpack("<II", self.b[o:o + 8])
        for k in range(count):
            at = vm + 8 + size * k
            out.append((self.text(self.pointer(at + 8)[0]), self.text(self.pointer(at + 16)[0])))
        return out

    def info(self, cls):  # the class_ro_t; Swift marks its classes in the lowest bits
        return self.pointer(cls + 32)[0] & 0x7ffffffffff8

    def named(self, address, symbol):
        """The class that a pointer means, here or in another library"""
        if symbol: return symbol.removeprefix("_OBJC_CLASS_$_") if symbol.startswith("_OBJC_CLASS_$_") else ""
        return self.text(self.pointer(self.info(address) + 24)[0]) if address and self.info(address) else ""

    def each(self, section):
        for at, size in self.sections.get(section, ()):
            for k in range(size // 8): yield at + 8 * k


def classes(path, arch):
    """{class: {"up", "of", "-": {selector: types}, "+": {...}, "idle": {"-": {selector: how it does nothing}, "+": {...}}, "has": [(variable, type)], "size"}}: "size" only for classes that are defined here, not for those that only get a category"""
    i, out = Image(path, arch), {}
    if not i.b: return out
    def one(name): return out.setdefault(name, {"up": "", "of": set(), "-": {}, "+": {}, "idle": {"-": {}, "+": {}}})
    for at in i.each("__objc_classlist"):
        c = i.pointer(at)[0]
        ro = i.info(c) if c else 0
        if not ro: continue
        x = one(i.text(i.pointer(ro + 24)[0]))
        x["up"], x["size"] = i.named(*i.pointer(c + 8)), struct.unpack("<I", i.b[i.at(ro + 8):i.at(ro + 8) + 4])[0]
        x["-"].update(i.methods(i.pointer(ro + 32)[0], x["idle"]["-"])); x["of"] |= i.protocols(i.pointer(ro + 40)[0]); x["has"] = i.variables(i.pointer(ro + 48)[0])
        meta = i.pointer(c)[0]
        if meta and i.info(meta): x["+"].update(i.methods(i.pointer(i.info(meta) + 32)[0], x["idle"]["+"]))
    for at in i.each("__objc_catlist"):
        c = i.pointer(at)[0]
        name = i.named(*i.pointer(c + 8)) if c else ""
        if not name: continue
        x = one(name)
        for sign, off in (("-", 16), ("+", 24)):
            does = {}
            some = i.methods(i.pointer(c + off)[0], does)
            x[sign].update(some)
            for sel in some: x["idle"][sign].pop(sel, None)  # a category's method comes before the class's own
            x["idle"][sign].update(does)
        x["of"] |= i.protocols(i.pointer(c + 32)[0])
    return {k: {**v, "of": sorted(v["of"])} for k, v in out.items()}


def places(path, arch):
    """(class, sign, selector, where in the file the pointer to its name is) of every method, in the order of the tables: of two with the same name the runtime takes the first"""
    i = Image(path, arch)
    if not i.b: return
    def each(name, sign, vm):
        o = i.at(vm) if vm else None
        if o is None: return
        flags, count = struct.unpack("<II", i.b[o:o + 8])
        if flags >> 31: raise ValueError(f"{path}: the methods of {name} are in the short form")  # names through another table, which other code uses too
        for k in range(count):
            at = vm + 8 + (flags & 0xfffc) * k
            yield name, sign, i.text(i.pointer(at)[0]), i.start + i.at(at)
    for at in i.each("__objc_classlist"):
        c = i.pointer(at)[0]; ro = i.info(c) if c else 0
        if not ro: continue
        name, meta = i.text(i.pointer(ro + 24)[0]), i.pointer(c)[0]
        yield from each(name, "-", i.pointer(ro + 32)[0])
        if meta and i.info(meta): yield from each(name, "+", i.pointer(i.info(meta) + 32)[0])
    for at in i.each("__objc_catlist"):
        c = i.pointer(at)[0]; name = i.named(*i.pointer(c + 8)) if c else ""
        if name:
            yield from each(name, "-", i.pointer(c + 16)[0])
            yield from each(name, "+", i.pointer(c + 24)[0])


if __name__ == "__main__":
    got = classes(*sys.argv[1:3])
    if not sys.argv[3:]: print(len(got), "classes,", sum(len(c["-"]) + len(c["+"]) for c in got.values()), "methods,", sum("size" in c for c in got.values()), "defined here")
    for n in sys.argv[3:]:
        c = got.get(n)
        print(n, "isn't here" if not c else f": {c['up']} <{' '.join(c['of'])}> {c.get('size', '(categories)')}")
        for s in "+-":
            for m, t in sorted((c or {s: {}})[s].items()): print(f"  {s}{m}  {t}")
        for v, t in (c or {}).get("has", ()): print(f"  {v}  {t}")
