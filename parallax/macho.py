"""A small reader for Mach-O files: which symbols a binary needs, and which it offers.

Only the documented file format is read (see <mach-o/loader.h>, <mach-o/fat.h>, <mach-o/fixup-chains.h>).
Nothing is executed or disassembled.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from pathlib import Path

CPU_NAMES = {0x01000007: "x86_64", 0x0100000C: "arm64", 7: "i386"}

LC_SYMTAB = 0x2
LC_LOAD_DYLIB = 0xC
LC_ID_DYLIB = 0xD
LC_LOAD_WEAK_DYLIB = 0x80000018
LC_REEXPORT_DYLIB = 0x8000001F
LC_LAZY_LOAD_DYLIB = 0x20
LC_LOAD_UPWARD_DYLIB = 0x80000023
LC_DYLD_INFO = 0x22
LC_DYLD_INFO_ONLY = 0x80000022
LC_DYLD_EXPORTS_TRIE = 0x80000033
LC_DYLD_CHAINED_FIXUPS = 0x80000034
LOADS = {LC_LOAD_DYLIB, LC_LOAD_WEAK_DYLIB, LC_REEXPORT_DYLIB, LC_LAZY_LOAD_DYLIB, LC_LOAD_UPWARD_DYLIB}

N_STAB, N_TYPE, N_EXT, N_UNDF = 0xE0, 0x0E, 0x01, 0x0
N_WEAK_REF = 0x0040


class NotMachO(ValueError):
    """The file isn't a Mach-O file, or it is damaged."""


@dataclass(frozen=True)
class Import:
    """A symbol that must come from another library before the program can run."""

    name: str
    library: str | None  # install name, or None where the file doesn't bind it to one library
    weak: bool = False  # the program starts without it


@dataclass
class Image:
    """What one architecture of a Mach-O file says about its neighbours."""

    arch: str
    install_name: str | None = None
    libraries: list[str] = field(default_factory=list)
    reexports: list[str] = field(default_factory=list)
    optional: set[str] = field(default_factory=set)  # libraries that the program starts without
    imports: list[Import] = field(default_factory=list)
    exports: set[str] = field(default_factory=set)


def is_macho(path: Path) -> bool:
    """Tell a Mach-O file by its first bytes. Java classes share the magic of fat files; their count gives them away."""
    try:
        with open(path, "rb") as file:
            head = file.read(8)
    except OSError:
        return False
    if head[:4] in (b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe"):
        return True
    return head[:4] in (b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf") and 0 < int.from_bytes(head[4:8], "big") < 20


BIG_ENDIAN = (b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf")


def read(path: Path) -> dict[str, Image]:
    """Read all architectures of a file: ``{"x86_64": Image, ...}``."""
    data = Path(path).read_bytes()
    try:
        # A universal file may hold slices for PowerPC, which are big-endian. They mustn't hide the others.
        return {image.arch: image for image in (_read_thin(part) for part in _slices(data) if part[:4] not in BIG_ENDIAN)}
    except (struct.error, IndexError, UnicodeDecodeError) as error:
        raise NotMachO(f"{path}: {error}") from error


def _slices(data: bytes) -> list[bytes]:
    magic = data[:4]
    if magic in (b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe"):
        return [data]
    if magic not in (b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf"):
        raise NotMachO("no Mach-O magic")
    wide = magic == b"\xca\xfe\xba\xbf"
    count = struct.unpack_from(">I", data, 4)[0]
    entry = ">IIQQII" if wide else ">IIIII"
    size = struct.calcsize(entry)
    parts = [struct.unpack_from(entry, data, 8 + i * size) for i in range(count)]
    return [data[offset : offset + length] for _, _, offset, length, *_ in parts]


def _read_thin(data: bytes) -> Image:
    is64 = data[:4] == b"\xcf\xfa\xed\xfe"
    if not is64 and data[:4] != b"\xce\xfa\xed\xfe":
        raise NotMachO("no Mach-O magic")
    _, cpu, _, _, commands, _, _ = struct.unpack_from("<7I", data, 0)
    image = Image(arch=CPU_NAMES.get(cpu, hex(cpu)))
    symtab = trie = chains = None
    at = 32 if is64 else 28
    for _ in range(commands):
        command, size = struct.unpack_from("<II", data, at)
        if size < 8:
            raise NotMachO("a load command without a size")
        if command in LOADS or command == LC_ID_DYLIB:
            start = at + struct.unpack_from("<I", data, at + 8)[0]
            name = data[start : at + size].split(b"\0", 1)[0].decode()
            if command == LC_ID_DYLIB:
                image.install_name = name
            else:
                image.libraries.append(name)
                if command == LC_LOAD_WEAK_DYLIB:
                    image.optional.add(name)
                if command == LC_REEXPORT_DYLIB:
                    image.reexports.append(name)
        elif command == LC_SYMTAB:
            symtab = struct.unpack_from("<4I", data, at + 8)
        elif command in (LC_DYLD_INFO, LC_DYLD_INFO_ONLY):
            trie = struct.unpack_from("<II", data, at + 40)
        elif command == LC_DYLD_EXPORTS_TRIE:
            trie = struct.unpack_from("<II", data, at + 8)
        elif command == LC_DYLD_CHAINED_FIXUPS:
            chains = struct.unpack_from("<II", data, at + 8)
        at += size

    from_symbols, defined = _read_symbols(data, symtab, image.libraries, is64) if symtab else ([], set())
    image.imports = _read_chained_imports(data, chains, image.libraries) if chains and chains[1] else from_symbols
    image.exports = _read_trie(data[trie[0] : trie[0] + trie[1]]) if trie and trie[1] else defined
    return image


def _library(ordinal: int, libraries: list[str]) -> str | None:
    """Ordinals count from one; zero and below mean the file itself, the main program, or a search in all libraries."""
    return libraries[ordinal - 1] if 0 < ordinal <= len(libraries) else None


def _read_symbols(data: bytes, symtab, libraries: list[str], is64: bool) -> tuple[list[Import], set[str]]:
    symbols, count, strings, strings_size = symtab
    entry = "<IBBHQ" if is64 else "<IBBHI"
    size = struct.calcsize(entry)
    needed, defined = [], set()
    for i in range(count):
        index, kind, _, description, value = struct.unpack_from(entry, data, symbols + i * size)
        if kind & N_STAB or not kind & N_EXT:
            continue
        start = strings + index
        name = data[start : data.index(b"\0", start, strings + strings_size + 1)].decode("utf-8", "replace")
        if kind & N_TYPE != N_UNDF:
            defined.add(name)
        elif value == 0:
            ordinal = description >> 8
            needed.append(Import(name, _library(ordinal if ordinal < 0xFD else 0, libraries), bool(description & N_WEAK_REF)))
    return needed, defined


def _read_chained_imports(data: bytes, chains, libraries: list[str]) -> list[Import]:
    base = chains[0]
    _, _, imports_at, symbols_at, count, kind, compressed = struct.unpack_from("<7I", data, base)
    if compressed:
        raise NotMachO("compressed symbol strings aren't supported")
    size = {1: 4, 2: 8, 3: 16}[kind]
    found = []
    for i in range(count):
        at = base + imports_at + i * size
        if kind == 3:
            word = struct.unpack_from("<Q", data, at)[0]
            ordinal, weak, name_at = word & 0xFFFF, word >> 16 & 1, word >> 32
            special = 0xFFF0
        else:
            word = struct.unpack_from("<I", data, at)[0]
            ordinal, weak, name_at = word & 0xFF, word >> 8 & 1, word >> 9
            special = 0xF0
        start = base + symbols_at + name_at
        name = data[start : data.index(b"\0", start)].decode("utf-8", "replace")
        found.append(Import(name, _library(ordinal if ordinal < special else 0, libraries), bool(weak)))
    return found


def _uleb(data: bytes, at: int) -> tuple[int, int]:
    value = shift = 0
    while True:
        byte = data[at]
        value |= (byte & 0x7F) << shift
        at, shift = at + 1, shift + 7
        if not byte & 0x80:
            return value, at


def _read_trie(trie: bytes) -> set[str]:
    names, todo, seen = set(), [(0, b"")], set()
    while todo:
        at, prefix = todo.pop()
        if at in seen:
            continue
        seen.add(at)
        size, at = _uleb(trie, at)
        if size:
            names.add(prefix.decode("utf-8", "replace"))
        at += size
        children = trie[at]
        at += 1
        for _ in range(children):
            end = trie.index(b"\0", at)
            child, after = _uleb(trie, end + 1)
            todo.append((child, prefix + trie[at:end]))
            at = after
    return names
