"""needs.py FOLDER...: what the Mac programs in a folder ask of the system: libraries, symbols, Objective-C method names. As a module: needs(folder).

Reads the files' own tables (load commands, symbol table, Objective-C name lists), nothing is run and no code is looked at.
Both kinds of program are read, Apple Silicon first; what an app brings along itself is no need."""
import json, os, struct, sys
from pathlib import Path

ARM, INTEL = 0x100000C, 0x1000007
SYSTEM = ("/System/", "/usr/lib/")


class Slice:
    """One processor's half of a Mach-O file."""

    def __init__(self, data, offset, cpu):
        self.d, self.o, self.cpu = data, offset, cpu
        self.libs, self.sections, self.base, self.minos, self.id = [], {}, 0, 0, None
        self.symtab = self.trie = None
        n = struct.unpack_from("<I", data, offset + 16)[0]
        at = offset + 32
        for _ in range(n):
            cmd, size = struct.unpack_from("<II", data, at)
            if cmd in (0xC, 0x80000018, 0x8000001F, 0x80000023, 0x20):
                name = at + struct.unpack_from("<I", data, at + 8)[0]
                path = bytes(data[name:at + size]).split(b"\0")[0].decode("utf-8", "replace")
                self.libs.append((path, cmd == 0x80000018, cmd == 0x8000001F))
            elif cmd == 0xD:
                name = at + struct.unpack_from("<I", data, at + 8)[0]
                self.id = bytes(data[name:at + size]).split(b"\0")[0].decode("utf-8", "replace")
            elif cmd == 2:
                self.symtab = struct.unpack_from("<IIII", data, at + 8)
            elif cmd == 0x19:
                segment, vm = bytes(data[at + 8:at + 24]).rstrip(b"\0").decode(), struct.unpack_from("<Q", data, at + 24)[0]
                if segment == "__TEXT":
                    self.base = vm
                for i in range(struct.unpack_from("<I", data, at + 64)[0]):
                    s = at + 72 + 80 * i
                    name = bytes(data[s:s + 16]).split(b"\0")[0].decode("utf-8", "replace")
                    self.sections.setdefault(name, struct.unpack_from("<QQI", data, s + 32))
            elif cmd in (0x32, 0x24):
                self.minos = struct.unpack_from("<I", data, at + (12 if cmd == 0x32 else 8))[0]
            elif cmd in (0x22, 0x80000022):
                self.trie = struct.unpack_from("<II", data, at + 40)
            elif cmd == 0x80000033:
                self.trie = struct.unpack_from("<II", data, at + 8)
            at += size

    def undefined(self):
        """(symbol, number of the library, may be missing)"""
        if not self.symtab:
            return
        symbols, count, strings, _ = self.symtab
        for strx, kind, _, desc, value in struct.iter_unpack("<IBBHQ", self.d[self.o + symbols:self.o + symbols + 16 * count]):
            if kind & 0x0F == 1 and value == 0:
                at = self.o + strings + strx
                yield bytes(self.d[at:self.d.find(b"\0", at)]).decode("utf-8", "replace"), desc >> 8, bool(desc & 0x40)

    def exports(self):
        if not self.trie or not self.trie[1]:
            return set()
        d, found, todo = self.d[self.o + self.trie[0]:self.o + sum(self.trie)], set(), [(0, b"")]

        def uleb(at):
            value = shift = 0
            while True:
                b = d[at]
                at, value, shift = at + 1, value | (b & 127) << shift, shift + 7
                if b < 128:
                    return value, at
        while todo:
            at, name = todo.pop()
            size, at = uleb(at)
            if size:
                found.add(name.decode("utf-8", "replace"))
            at += size
            children, at = d[at], at + 1
            for _ in range(children):
                end = d.index(b"\0", at)
                child, after = uleb(end + 1)
                todo.append((child, name + bytes(d[at:end])))
                at = after
        return found

    def selectors(self):
        """Names that messages are sent with, and names that a class here has a method for (only in the newer, relative lists)."""
        if "__objc_selrefs" not in self.sections or "__objc_methname" not in self.sections:
            return set(), set()
        names, refs = self.sections["__objc_methname"], self.sections["__objc_selrefs"]
        text = self.d[self.o + names[2]:self.o + names[2] + names[1]]

        def name(raw):
            for at in (raw - names[0], (raw & 0xFFFFFFFFF) - names[0], (raw & 0xFFFFFFFFF) + self.base - names[0], (raw & 0xFFFFFFFF) + self.base - names[0]):
                if 0 <= at < names[1] and (at == 0 or text[at - 1] == 0):
                    return bytes(text[at:text.find(b"\0", at)]).decode("utf-8", "replace")
            return None
        slots = {refs[0] + 8 * i: name(raw) for i, (raw,) in enumerate(struct.iter_unpack("<Q", self.d[self.o + refs[2]:self.o + refs[2] + refs[1] // 8 * 8]))}
        own = set()
        if "__objc_methlist" in self.sections:
            vm, size, off = self.sections["__objc_methlist"]
            at = 0
            while at + 8 <= size:
                kind, count = struct.unpack_from("<II", self.d, self.o + off + at)
                if not kind & 0x80000000 or kind & 0xFFFF != 12 or at + 8 + 12 * count > size:
                    at += 4
                    continue
                for i in range(count):
                    here = at + 8 + 12 * i
                    slot, _, code = struct.unpack_from("<iii", self.d, self.o + off + here)
                    if code and (n := slots.get(vm + here + slot)):
                        own.add(n)
                at += 8 + 12 * count
                at += -at % 8
        return {n for n in slots.values() if n} - own, own


def slices(path):
    """The 64-bit halves of a file, {} if it is no Mac program."""
    with open(path, "rb") as f:
        if (head := f.read(4)) not in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf"):
            return {}
        data = head + f.read()
    found = {}
    if head == b"\xcf\xfa\xed\xfe":
        parts = [(struct.unpack_from("<I", data, 4)[0], 0)]
    else:
        wide, n = head[3] == 0xBF, struct.unpack_from(">I", data, 4)[0]
        if n > 20:
            return {}  # a Java class begins with the same four bytes
        parts = [struct.unpack_from(">I4xQ" if wide else ">I4xI", data, 8 + (32 if wide else 20) * i) for i in range(n)]
    for cpu, offset in parts:
        if cpu in (ARM, INTEL) and data[offset:offset + 4] == b"\xcf\xfa\xed\xfe":
            found[cpu] = Slice(data, offset, cpu)
    return found


def needs(folder, prefer=ARM):
    out = {"files": 0, "archs": set(), "minos": 0, "hard": {}, "weak": {}, "missing_ok": set(), "libs": set(), "sent": set(), "own": set()}
    seen = set()
    for path, folders, names in os.walk(folder):
        folders[:] = [f for f in folders if not os.path.islink(os.path.join(path, f))]
        for n in names:
            p = os.path.join(path, n)
            if os.path.islink(p) or not os.path.isfile(p) or os.path.getsize(p) < 4096:
                continue
            try:
                halves = slices(p)
                if not halves:
                    continue
                s = halves.get(prefer) or next(iter(halves.values()))
                out["files"] += 1
                out["archs"] |= {"arm64" if c == ARM else "x86_64" for c in halves}
                out["minos"] = max(out["minos"], s.minos if n == Path(folder).stem or not out["minos"] else 0)
                for lib, weak, _ in s.libs:
                    if lib.startswith(SYSTEM):
                        out["missing_ok" if weak else "libs"].add(lib)
                for name, number, weak in s.undefined():
                    lib = s.libs[number - 1] if 0 < number <= len(s.libs) else None
                    if lib and lib[0].startswith(SYSTEM):
                        out["weak" if weak or lib[1] else "hard"].setdefault(lib[0], set()).add(name)
                sent, own = s.selectors()
                out["sent"] |= sent
                out["own"] |= own
            except (struct.error, IndexError, ValueError) as e:
                print(f"  not read: {p}: {e}", file=sys.stderr)
    out["missing_ok"] -= out["libs"]
    out["sent"] -= out["own"]
    plain = lambda v: sorted(v) if isinstance(v, set) else {k: plain(w) for k, w in v.items()} if isinstance(v, dict) else v
    return plain(out)


if __name__ == "__main__":
    for folder in sys.argv[1:]:
        print(json.dumps(needs(folder)))
