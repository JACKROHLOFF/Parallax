"""Writes small Mach-O files for the tests, so that no foreign binary has to lie in the repository."""

import struct

from parallax import macho


def _text(command, name):
    body = name.encode() + b"\0"
    size = (24 + len(body) + 7) // 8 * 8
    return struct.pack("<6I", command, size, 24, 0, 0, 0) + body.ljust(size - 24, b"\0")


def _uleb(value):
    out = b""
    while True:
        byte, value = value & 0x7F, value >> 7
        out += bytes([byte | (0x80 if value else 0)])
        if not value:
            return out


def trie(names):
    """An export trie with one edge per name; a real linker shares prefixes, a reader must not care."""
    head = lambda offsets: b"\0" + bytes([len(names)]) + b"".join(n.encode() + b"\0" + _uleb(o) for n, o in zip(names, offsets))
    offsets = [0] * len(names)
    for _ in range(4):
        start = len(head(offsets))
        offsets = [start + 4 * i for i in range(len(names))]
    return head(offsets) + b"\x02\x00\x10\x00" * len(names)


def thin(libraries=(), imports=(), exports=(), install_name=None, weak_libraries=(), reexports=(), chained=False, cpu=0x01000007):
    """IMPORTS: (name, ordinal, weak). Ordinals count LIBRARIES, then WEAK_LIBRARIES, then REEXPORTS."""
    commands = [_text(macho.LC_ID_DYLIB, install_name)] if install_name else []
    commands += [_text(macho.LC_LOAD_DYLIB, n) for n in libraries] + [_text(macho.LC_LOAD_WEAK_DYLIB, n) for n in weak_libraries]
    commands += [_text(macho.LC_REEXPORT_DYLIB, n) for n in reexports]
    strings, symbols, words = b"\0", b"", b""
    for name, ordinal, weak in imports:
        symbols += struct.pack("<IBBHQ", len(strings), macho.N_EXT, 0, ordinal << 8 | (macho.N_WEAK_REF if weak else 0), 0)
        words += struct.pack("<I", ordinal | weak << 8 | len(strings) << 9)
        strings += name.encode() + b"\0"
    exported = trie(list(exports)) if exports else b""
    fixups = struct.pack("<7I", 0, 0, 28, 28 + len(words), len(imports), 1, 0) + words + strings if chained else b""
    count = len(commands) + 2 + bool(chained)
    data = 32 + sum(map(len, commands)) + 24 + 16 + (16 if chained else 0)
    at = [data, data + len(symbols), data + len(symbols) + len(strings)]
    at.append(at[2] + len(exported))
    commands.append(struct.pack("<6I", macho.LC_SYMTAB, 24, at[0], 0 if chained else len(imports), at[1], len(strings)))
    commands.append(struct.pack("<4I", macho.LC_DYLD_EXPORTS_TRIE, 16, at[2], len(exported)))
    if chained:
        commands.append(struct.pack("<4I", macho.LC_DYLD_CHAINED_FIXUPS, 16, at[3], len(fixups)))
    body = b"".join(commands)
    return struct.pack("<8I", 0xFEEDFACF, cpu, 3, 6, count, len(body), 0, 0) + body + symbols + strings + exported + fixups


def fat(*parts):
    """PARTS: (cpu, bytes)"""
    at, head, body = 4096, struct.pack(">II", 0xCAFEBABE, len(parts)), b""
    for cpu, data in parts:
        head += struct.pack(">5I", cpu, 3, at + len(body), len(data), 12)
        body += data
    return head.ljust(4096, b"\0") + body
