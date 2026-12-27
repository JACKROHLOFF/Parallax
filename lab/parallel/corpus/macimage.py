#!/usr/bin/env python3
"""macimage.py: reads what Mac software comes in, without a Mac, without mounting, without running anything: disk images (UDIF with every packing; HFS+ and APFS inside), packages (xar with cpio, pbzx, Apple Archive) and archives.

macimage.py unpack FILE FOLDER   lays the files out below FOLDER (links, modes, files that are stored compressed)
macimage.py about FILE           what it is made of, as JSON

As a module: unpack(file, folder) returns the same description. Only Python's own library, and unpress.c for Apple's packings. Written after the published descriptions of the formats
(Apple's TN1150 for HFS+, Apple File System Reference for APFS, xar's file format). Names and links in images come from strangers: nothing is written outside FOLDER, and no link is followed while writing."""
import bz2, concurrent.futures, ctypes, io, json, lzma, mmap, os, plistlib, re, shutil, stat, struct, subprocess, sys, tarfile, tempfile, unicodedata, zipfile, zlib
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _library():
    where = Path(os.environ.get("UNPRESS") or Path(tempfile.gettempdir()) / f"unpress-{os.getuid()}.so")
    source = HERE / "unpress.c"
    if not where.exists() or where.stat().st_mtime < source.stat().st_mtime:
        part = where.with_suffix(f".{os.getpid()}")
        subprocess.run([os.environ.get("CC", "cc"), "-O2", "-shared", "-fPIC", "-o", str(part), str(source)], check=True)
        part.rename(where)
    lib = ctypes.CDLL(str(where))
    for f in (lib.lzfse_unpress, lib.lzvn_unpress, lib.adc_unpress):
        f.restype, f.argtypes = ctypes.c_int64, [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_size_t]
    return lib


_LIB = None


def apple(kind, data, size):
    """KIND: lzfse, lzvn or adc. SIZE: how much comes out at most."""
    global _LIB
    _LIB = _LIB or _library()
    data, out = bytes(data), ctypes.create_string_buffer(size or 1)
    n = getattr(_LIB, kind + "_unpress")(data, len(data), out, size)
    if n < 0:
        raise ValueError(f"damaged {kind} data")
    return ctypes.string_at(out, n)


# ---- disk images ----

PACKING = {0: "zero", 1: "raw", 2: "zero", 0x80000004: "adc", 0x80000005: "zlib", 0x80000006: "bzip2", 0x80000007: "lzfse", 0x80000008: "lzma"}


def flat(data, to):
    """The plain disk of a UDIF image, written to the open file TO. Returns (first sectors of its parts, packings, has a licence to agree to)."""
    at = len(data) - 512
    if data[at:at + 4] != b"koly":
        raise ValueError("no disk image")
    fork = struct.unpack_from(">Q", data, at + 24)[0]
    xml, size = struct.unpack_from(">QQ", data, at + 216)
    if not size:
        raise ValueError("a disk image of the old kind, without a property list")
    forks = plistlib.loads(bytes(data[xml:xml + size]))["resource-fork"]
    parts, jobs, used, top = [], [], set(), 0
    for one in forks["blkx"]:
        d = one["Data"]
        first, count, base = struct.unpack_from(">QQQ", d, 8)
        parts.append(first)
        top = max(top, first + count)
        for i in range(struct.unpack_from(">I", d, 200)[0]):
            kind, _, sector, sectors, off, length = struct.unpack_from(">IIQQQQ", d, 204 + 40 * i)
            if kind in PACKING and PACKING[kind] != "zero" and sectors:
                used.add(PACKING[kind])
                jobs.append((PACKING[kind], (first + sector) * 512, sectors * 512, fork + base + off, length))
    to.truncate(top * 512)

    def one(job):
        kind, where, size, off, length = job
        raw = bytes(data[off:off + length])
        raw = raw if kind == "raw" else zlib.decompress(raw) if kind == "zlib" else bz2.decompress(raw) if kind == "bzip2" else lzma.decompress(raw) if kind == "lzma" else apple(kind, raw, size)
        os.pwrite(to.fileno(), raw[:size], where)
    with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("THREADS", "2"))) as pool:
        for _ in pool.map(one, jobs):
            pass
    return parts, sorted(used), any(k in forks for k in ("LPic", "TEXT", "RTF "))


def unhide(head, fork):
    """A file that HFS+ or APFS keeps compressed (decmpfs). HEAD: its attribute com.apple.decmpfs; FORK(): its resource fork."""
    _, kind, size = struct.unpack_from("<4sIQ", head)
    body = head[16:]
    if kind in (1, 9):
        return body[1:] if kind == 9 and len(body) > size else body
    if kind in (3, 7, 11):
        if not size:
            return b""
        if kind == 3:
            return body[1:] if body[0] & 15 == 15 else zlib.decompress(body)
        if kind == 7:
            return body[1:] if body[0] == 6 and len(body) > size else apple("lzvn", body, size)
        return body[1:] if body[0] == 0xFF else apple("lzfse", body, size)
    raw, out = fork(), []
    if kind == 4:
        at = struct.unpack_from(">I", raw)[0] + 4
        n = struct.unpack_from("<I", raw, at)[0]
        blocks = [struct.unpack_from("<II", raw, at + 4 + 8 * i) for i in range(n)]
        blocks = [raw[at + o:at + o + l] for o, l in blocks]
    elif kind in (8, 10, 12):
        n = struct.unpack_from("<I", raw)[0] // 4
        ends = struct.unpack_from(f"<{n}I", raw)
        blocks = [raw[a:b] for a, b in zip(ends, ends[1:])]
    else:
        raise ValueError(f"compressed file of kind {kind}")
    for i, b in enumerate(blocks):
        room = min(65536, size - 65536 * i)
        if kind == 4:
            out.append(b[1:] if b[0] & 15 == 15 else zlib.decompress(b))
        elif kind == 10 or len(b) == room + 1:
            out.append(b[1:])
        else:
            out.append(apple("lzvn" if kind == 8 else "lzfse", b, room))
    return b"".join(out)


class Tree:
    """What a file system holds: items[id] = (kind, mode, how to read it), names[(folder's id)] = [(name, id)]."""

    def lay(self, to, root):
        """Writes everything below ROOT to the folder TO."""
        lost, todo, seen = [], [(root, str(to))], set()
        while todo:
            folder, path = todo.pop()
            if folder in seen:
                continue
            seen.add(folder)
            os.makedirs(path, exist_ok=True)
            for name, number in self.names.get(folder, ()):
                name = name.replace("/", ":").replace("\0", "")
                if name in ("", ".", "..") or path == str(to) and name in self.SKIP:
                    continue
                at = os.path.join(path, name)
                if os.path.lexists(at):
                    continue
                try:
                    mode, read = self.item(number)
                    if stat.S_ISDIR(mode):
                        todo.append((number, at))
                    elif stat.S_ISLNK(mode):
                        os.symlink(read().split(b"\0")[0], at)
                    elif stat.S_ISREG(mode) or not stat.S_IFMT(mode):
                        with open(at, "xb") as f:
                            f.write(read())
                        os.chmod(at, mode & 0o755 | 0o600)
                except (ValueError, KeyError, OSError, struct.error, zlib.error, IndexError) as e:
                    lost.append(f"{at[len(str(to)) + 1:]}: {type(e).__name__} {e}"[:160])
        return lost


class HFS(Tree):
    SKIP = {"\0\0\0\0HFS+ Private Data".replace("\0", ""), ".HFS+ Private Directory Data\r", ".journal", ".journal_info_block", ".Trashes", ".fseventsd", "[HFS+ Private Data]"}

    def __init__(self, d, at):
        self.d, self.at = d, at
        h = at + 1024
        self.block = struct.unpack_from(">I", d, h + 40)[0]
        self.over, self.attributes, self.files, self.names, self.links = {}, {}, {}, {}, {}
        for k, v in self.leaves(self.fork(d[h + 192:h + 272], 3, 0)):
            kind, number, start = struct.unpack_from(">BxII", k)
            self.over.setdefault((number, kind), []).append((start, v[:64]))
        for k, v in self.leaves(self.fork(d[h + 352:h + 432], 8, 0)):
            number, start, n = struct.unpack_from(">2xIIH", k)
            name = k[12:12 + 2 * n].decode("utf-16-be", "replace")
            if name in ("com.apple.decmpfs",) and struct.unpack_from(">I", v)[0] == 0x10:
                self.attributes[number] = v[16:16 + struct.unpack_from(">I", v, 12)[0]]
        private = None
        for k, v in self.leaves(self.fork(d[h + 272:h + 352], 4, 0)):
            parent, n = struct.unpack_from(">IH", k)
            kind = struct.unpack_from(">H", v)[0]
            if kind not in (1, 2):
                continue
            name, number = k[6:6 + 2 * n].decode("utf-16-be", "replace"), struct.unpack_from(">I", v, 8)[0]
            self.names.setdefault(parent, []).append((name, number))
            self.files[number] = (kind, v)
            if parent == 2 and name == "\0\0\0\0HFS+ Private Data":
                private = number
        self.links = dict(self.names.get(private, ()))

    def fork(self, f, number, kind):
        size, blocks = struct.unpack_from(">Q4xI", f)
        runs, have = [], 0
        for piece in [f[16:80], *(v for _, v in sorted(self.over.get((number, kind), ())))]:
            for a, n in struct.iter_unpack(">II", piece):
                if n and have < blocks:
                    runs.append(self.d[self.at + a * self.block:self.at + (a + n) * self.block])
                    have += n
        data = b"".join(runs)
        if len(data) < size:
            raise ValueError("a file's blocks are missing")
        return data[:size]

    @staticmethod
    def leaves(tree):
        if len(tree) < 512:
            return
        node, size = struct.unpack_from(">I", tree, 24)[0], struct.unpack_from(">H", tree, 32)[0]
        while node:
            n = tree[node * size:(node + 1) * size]
            for i in range(struct.unpack_from(">H", n, 10)[0]):
                a, b = struct.unpack_from(">H", n, size - 2 * i - 2)[0], struct.unpack_from(">H", n, size - 2 * i - 4)[0]
                k = struct.unpack_from(">H", n, a)[0]
                yield n[a + 2:a + 2 + k], n[a + 2 + k + k % 2:b]
            node = struct.unpack_from(">I", n)[0]

    def item(self, number):
        kind, v = self.files[number]
        mode = struct.unpack_from(">H", v, 42)[0]
        if kind == 1:
            return stat.S_IFDIR | 0o755, None
        if v[48:56] == b"hlnkhfs+":
            number = self.links[f"iNode{struct.unpack_from('>I', v, 44)[0]}"]
            kind, v = self.files[number]
            mode = struct.unpack_from(">H", v, 42)[0]
        if v[41] & 0x20 and number in self.attributes:
            return mode, lambda: unhide(self.attributes[number], lambda: self.fork(v[168:248], number, 255))
        return mode or 0o644, lambda: self.fork(v[88:168], number, 0)


class APFS(Tree):
    SKIP = {".fseventsd", ".Trashes", ".Spotlight-V100"}

    def __init__(self, d, at):
        self.d, self.at = d, at
        self.block = struct.unpack_from("<I", d, at + 36)[0]
        top = self.read(0)
        blocks, base = struct.unpack_from("<I", top, 104)[0] & 0x7FFFFFFF, struct.unpack_from("<Q", top, 112)[0]
        for i in range(blocks if blocks < 4096 else 0):  # the newest state of the container
            b = self.read(base + i)
            if b[32:36] == b"NXSB" and struct.unpack_from("<Q", b, 16)[0] > struct.unpack_from("<Q", top, 16)[0]:
                top = b
        volumes = [v for v in struct.unpack_from("<100Q", top, 184) if v]
        where = self.map(struct.unpack_from("<Q", top, 160)[0])
        best = None
        for v in volumes:
            s = self.read(where[v])
            if s[32:36] == b"APSB" and (best is None or struct.unpack_from("<Q", s, 184)[0] > struct.unpack_from("<Q", best, 184)[0]):
                best = s
        self.folding = struct.unpack_from("<Q", best, 56)[0] & 9  # names with a hash in front
        self.where = self.map(struct.unpack_from("<Q", best, 128)[0])
        self.nodes, self.names, self.extents, self.attributes = {}, {}, {}, {}
        for k, v in self.leaves(struct.unpack_from("<Q", best, 136)[0], lambda n: self.where[n]):
            head = struct.unpack_from("<Q", k)[0]
            number, kind = head & 0x0FFFFFFFFFFFFFFF, head >> 60
            if kind == 3:
                private, flags, bsd, mode, size = struct.unpack_from("<8xQ32xQ12xI8xH2xQ", v)
                at, count = 92 + 4, struct.unpack_from("<H", v, 92)[0] if len(v) > 96 else 0
                fields, body = [struct.unpack_from("<BBH", v, at + 4 * i) for i in range(count)], at + 4 * count
                size = 0
                for x, _, n in fields:
                    if x == 8:
                        size = struct.unpack_from("<Q", v, body)[0]
                    body += n + -n % 8
                self.nodes[number] = (private, mode, size, bsd)
            elif kind == 9:
                skip = 12 if self.folding else 10
                self.names.setdefault(number, []).append((k[skip:].split(b"\0")[0].decode("utf-8", "replace"), struct.unpack_from("<Q", v)[0]))
            elif kind == 8:
                length, block = struct.unpack_from("<QQ", v)
                self.extents.setdefault(number, []).append((struct.unpack_from("<Q", k, 8)[0], length & 0xFFFFFFFFFFFFFF, block))
            elif kind == 4:
                name = k[10:].split(b"\0")[0].decode("utf-8", "replace")
                if name in ("com.apple.decmpfs", "com.apple.ResourceFork", "com.apple.fs.symlink"):
                    flags, n = struct.unpack_from("<HH", v)
                    self.attributes[number, name] = v[4:4 + n] if flags & 2 else struct.unpack_from("<QQ", v, 4)

    def read(self, number, count=1):
        a = self.at + number * self.block
        return self.d[a:a + count * self.block]

    def leaves(self, root, find, fixed=(0, 0)):
        todo = [root]
        while todo:
            n = self.read(find(todo.pop()))
            flags, level, count, toc, toclen = struct.unpack_from("<HHIHH", n, 32)
            keys, end = 56 + toc + toclen, self.block - (40 if flags & 1 else 0)
            below = []
            for i in range(count):
                if flags & 4:
                    k, v = struct.unpack_from("<HH", n, 56 + toc + 4 * i)
                    kl, vl = fixed[0], fixed[1] if not level else 8
                else:
                    k, kl, v, vl = struct.unpack_from("<HHHH", n, 56 + toc + 8 * i)
                value = n[end - v:end - v + vl]
                if level:
                    below.append(struct.unpack_from("<Q", value)[0])
                else:
                    yield n[keys + k:keys + k + kl], value
            todo += reversed(below)

    def map(self, number):
        root = struct.unpack_from("<Q", self.read(number), 48)[0]
        out = {}
        for k, v in self.leaves(root, lambda n: n, (16, 16)):
            oid, xid = struct.unpack_from("<QQ", k)
            if xid >= out.get(oid, (0, 0))[0]:
                out[oid] = (xid, struct.unpack_from("<Q", v, 8)[0])
        return {k: v for k, (_, v) in out.items()}

    def stream(self, number, size):
        out = bytearray(size)
        for start, length, block in self.extents.get(number, ()):
            if block and start < size:
                piece = self.d[self.at + block * self.block:self.at + block * self.block + min(length, size - start)]
                out[start:start + len(piece)] = piece
        return bytes(out)

    def attribute(self, number, name):
        a = self.attributes[number, name]
        return a if isinstance(a, bytes) else self.stream(*a)

    def item(self, number):
        private, mode, size, bsd = self.nodes[number]
        if stat.S_ISLNK(mode):
            return mode, lambda: self.attribute(number, "com.apple.fs.symlink")
        if bsd & 0x20 and (number, "com.apple.decmpfs") in self.attributes:
            return mode, lambda: unhide(self.attribute(number, "com.apple.decmpfs"), lambda: self.attribute(number, "com.apple.ResourceFork"))
        return mode, lambda: self.stream(private, size)


def image(file, to):
    about = {"kind": "disk image", "packing": [], "system": []}
    with open(file, "rb") as f, tempfile.TemporaryFile(dir=to) as disk, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        if data[:8] in (b"encrcdsa", b"cdsaencr"):
            raise ValueError("an encrypted disk image")
        if data[-512:-508] == b"koly":
            parts, about["packing"], about["licence"] = flat(data, disk)
            disk.flush()
            d = mmap.mmap(disk.fileno(), 0, access=mmap.ACCESS_READ)
        else:
            parts, d, about["packing"] = [], data, ["raw"]
        starts = {0, *(512 * p for p in parts)}
        if d[512:520] == b"EFI PART":
            starts |= {512 * struct.unpack_from("<Q", d, 1024 + 128 * i + 32)[0] for i in range(128)}
        if d[512:514] == b"PM":
            starts |= {512 * struct.unpack_from(">I", d, 512 + 512 * i + 8)[0] for i in range(min(63, struct.unpack_from(">I", d, 516)[0]))}
        for at in sorted(starts):
            if at + 1536 > len(d):
                continue
            system = HFS if d[at + 1024:at + 1026] in (b"H+", b"HX") else APFS if d[at + 32:at + 36] == b"NXSB" else None
            if system:
                about["system"].append(system.__name__)
                tree = system(d, at)
                about.setdefault("lost", []).extend(tree.lay(to, 2))
        if d is not data:
            d.close()
        if not about["system"]:
            raise ValueError("no HFS+ or APFS in the disk image")
    return about


# ---- packages ----

class Xar:
    """files: {path: (offset in the heap, stored length, encoding)}"""

    def __init__(self, file):
        self.f = open(file, "rb")
        magic, head, _, packed, _ = struct.unpack(">4sHHQQ", self.f.read(24))
        if magic != b"xar!":
            raise ValueError("no xar archive")
        self.f.seek(head)
        self.toc = zlib.decompress(self.f.read(packed))
        self.heap, self.files = head + packed, {}

        def walk(at, path):
            for one in at.findall("file"):
                name = path + (one.findtext("name") or "?")
                data = one.find("data")
                if data is not None:
                    style = data.find("encoding")
                    self.files[name] = (int(data.findtext("offset")), int(data.findtext("length")), style.get("style") if style is not None else "")
                walk(one, name + "/")
        walk(ET.fromstring(self.toc).find("toc"), "")

    def read(self, path, limit=None):
        off, length, style = self.files[path]
        self.f.seek(self.heap + off)
        raw = self.f.read(min(length, limit) if limit else length)
        if limit and limit < length:
            return raw
        return zlib.decompress(raw) if "gzip" in style else bz2.decompress(raw) if "bzip2" in style else lzma.decompress(raw) if "lzma" in style or "xz" in style else raw


def plain(raw):
    """A payload without its packing, and the packing's name"""
    if raw[:2] == b"\x1f\x8b":
        return zlib.decompress(raw, 47), "gzip"
    if raw[:3] == b"BZh":
        return bz2.decompress(raw), "bzip2"
    if raw[:6] == b"\xfd7zXZ\0":
        return lzma.decompress(raw), "xz"
    if raw[:3] == b"pbz" and raw[3:4] in b"xez4-":  # blocks: x xz, e LZFSE, z zlib, 4 LZ4 (not read)
        kind, size, at, out = raw[3:4], struct.unpack_from(">Q", raw, 4)[0], 12, []
        while at + 16 <= len(raw):
            full, length = struct.unpack_from(">QQ", raw, at)
            piece = raw[at + 16:at + 16 + length]
            at += 16 + length
            full = full if 0 < full <= 1 << 30 and kind != b"x" else size
            out.append(piece if length == full else lzma.decompress(piece) if kind == b"x" and piece[:6] == b"\xfd7zXZ\0" else piece if kind == b"x" else apple("lzfse", piece, full) if kind == b"e" else zlib.decompress(piece))
        return b"".join(out), "pbz" + kind.decode()
    return raw, "none"


def cpio(raw):
    """(name, mode, link's or file's bytes) of an archive in one of cpio's two text forms"""
    at, links = 0, {}
    while raw[at:at + 6] in (b"070707", b"070701", b"070702"):
        if raw[at + 5] == 0x37:
            h = raw[at:at + 76]
            node, mode, count = (h[6:18], int(h[18:24], 8), int(h[36:42], 8))
            n, size = int(h[59:65], 8), int(h[65:76], 8)
            name = raw[at + 76:at + 76 + n - 1]
            body = at + 76 + n
            at = body + size
        else:
            v = [int(raw[at + 6 + 8 * i:at + 14 + 8 * i], 16) for i in range(13)]
            node, mode, count, size, n = (v[0], v[7], v[8]), v[1], v[4], v[6], v[11]
            name = raw[at + 110:at + 110 + n - 1]
            body = at + 110 + n
            body += -body % 4
            at = body + size
            at += -at % 4
        if name == b"TRAILER!!!":
            return
        data = raw[body:body + size]
        if count > 1 and stat.S_ISREG(mode):
            data = links.setdefault(node, data) or data
        yield name.decode("utf-8", "replace"), mode, data


def apple_archive(raw):
    """(name, mode, bytes) of an Apple Archive (AA01, YAA1), which newer packages hold instead of cpio"""
    at = 0
    while raw[at:at + 4] in (b"AA01", b"YAA1"):
        size = struct.unpack_from("<H", raw, at + 4)[0]
        head, i, f, blobs = raw[at:at + size], 6, {}, []
        while i + 4 <= size:
            key, sub = head[i:i + 3].decode("ascii", "replace"), head[i + 3:i + 4]
            i += 4
            if sub in b"1248":
                n = int(sub)
                f[key] = int.from_bytes(head[i:i + n], "little"); i += n
            elif sub == b"P":
                n = struct.unpack_from("<H", head, i)[0]
                f[key] = head[i + 2:i + 2 + n]; i += 2 + n
            elif sub in b"ABC":
                n = {b"A": 2, b"B": 4, b"C": 8}[sub]
                blobs.append((key, int.from_bytes(head[i:i + n], "little"))); i += n
            elif sub in b"FGHIJ":
                i += {b"F": 4, b"G": 20, b"H": 32, b"I": 48, b"J": 64}[sub]
            elif sub in b"STU":
                i += {b"S": 8, b"T": 12, b"U": 12}[sub]
            elif sub != b"*":
                raise ValueError(f"Apple Archive: field {key}{sub}")
        at += size
        data = b""
        for key, n in blobs:
            if key == "DAT":
                data = raw[at:at + n]
            at += n
        kind = {ord("D"): stat.S_IFDIR, ord("L"): stat.S_IFLNK, ord("F"): stat.S_IFREG}.get(f.get("TYP"), 0)
        if kind:
            yield f.get("PAT", b"").decode("utf-8", "replace") or ".", kind | f.get("MOD", 0o644), f.get("LNK", b"") if kind == stat.S_IFLNK else data


def entries(raw):
    """(what a payload yields, its form)"""
    if raw[:4] in (b"AA01", b"YAA1"):
        return apple_archive(raw), "Apple Archive"
    if raw[:5] == b"07070":
        return cpio(raw), {b"7": "cpio odc"}.get(raw[5:6], "cpio newc")
    return iter(()), "unknown: " + raw[:8].hex() if raw else "empty"


def put(items, to):
    """Writes (name, mode, bytes) below TO. A name never leaves TO, not even through a link that the archive itself laid."""
    n, to = 0, os.path.realpath(to)
    for name, mode, data in items:
        parts = [p for p in name.split("/") if p not in ("", ".")]
        if ".." in parts or not parts:
            continue
        at = os.path.join(to, *parts)
        above = os.path.dirname(at)
        if os.path.realpath(above) != above:
            continue
        os.makedirs(above, exist_ok=True)
        if os.path.lexists(at):
            if stat.S_ISDIR(mode) and os.path.isdir(at) and not os.path.islink(at):
                continue
            if os.path.isdir(at) and not os.path.islink(at):
                continue
            os.unlink(at)
        if stat.S_ISDIR(mode):
            os.mkdir(at)
        elif stat.S_ISLNK(mode):
            os.symlink(data.split(b"\0")[0], at)
        elif stat.S_ISREG(mode):
            with open(at, "wb") as f:
                f.write(data)
            os.chmod(at, mode & 0o755 | 0o600)
        n += 1
    return n


def package(file, to):
    """Payloads are laid out in TO/PART/files, scripts in TO/PART/scripts; Distribution and PackageInfo as they are."""
    x, about = Xar(file), {"kind": "package", "parts": []}
    for path in x.files:
        folder, _, name = path.rpartition("/")
        if name == "Payload" or name == "Scripts":
            raw, packing = plain(x.read(path))
            items, form = entries(raw)
            n = put(items, os.path.join(to, folder.replace("/", "_") or "main", "files" if name == "Payload" else "scripts"))
            about["parts"].append({"part": folder, "what": name, "packing": packing, "form": form, "entries": n})
        elif name in ("Distribution", "PackageInfo"):
            where = Path(to) / (folder.replace("/", "_") or "main")
            where.mkdir(parents=True, exist_ok=True)
            (where / name).write_bytes(x.read(path))
    return about


# ---- everything ----

def unpack(file, to):
    """Lays the files of FILE out in the folder TO. Returns what it is made of."""
    file, to = str(file), str(to)
    os.makedirs(to, exist_ok=True)
    with open(file, "rb") as f:
        head = f.read(1032)
        f.seek(0, 2)
        end = f.tell()
        f.seek(max(0, end - 512))
        tail = f.read(4)
    if tail == b"koly" or head[:8] in (b"encrcdsa", b"cdsaencr"):
        return image(file, to)
    if head[:4] == b"xar!":
        return package(file, to)
    if head[:4] == b"PK\3\4" or zipfile.is_zipfile(file):
        def items():
            with zipfile.ZipFile(file) as z:
                for one in z.infolist():
                    mode = one.external_attr >> 16
                    if not stat.S_IFMT(mode):
                        mode |= stat.S_IFDIR if one.is_dir() else stat.S_IFREG
                    if "__MACOSX/" in one.filename:
                        continue
                    yield one.filename if one.flag_bits & 0x800 else one.filename.encode("cp437", "replace").decode("utf-8", "replace"), mode, b"" if one.is_dir() else z.read(one)
        return {"kind": "zip", "entries": put(items(), to)}
    if tarfile.is_tarfile(file):
        def items():
            with tarfile.open(file) as t:
                for one in t:
                    kind = stat.S_IFDIR if one.isdir() else stat.S_IFLNK if one.issym() else stat.S_IFREG if one.isreg() or one.islnk() else 0
                    if kind:
                        yield one.name, kind | one.mode, one.linkname.encode() if one.issym() else t.extractfile(one).read() if kind == stat.S_IFREG else b""
        return {"kind": "tar", "entries": put(items(), to)}
    with open(file, "rb") as f:
        if head[32:36] == b"NXSB" or head[1024:1026] in (b"H+", b"HX") or head[:2] == b"ER" or head[512:520] == b"EFI PART" or head[512:514] == b"PM":
            return image(file, to)
    raise ValueError("another kind of file: " + head[:8].hex())


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("unpack", "about"):
        sys.exit(__doc__)
    if sys.argv[1] == "unpack":
        print(json.dumps(unpack(sys.argv[2], sys.argv[3]), indent=1))
    else:
        with tempfile.TemporaryDirectory() as t:
            print(json.dumps(unpack(sys.argv[2], t), indent=1))
