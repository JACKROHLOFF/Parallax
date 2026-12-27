#!/usr/bin/env python3
"""stack_size.py PROGRAM SIZE: what Apple's linker does for -stack_size (LLVM's knows the word and does nothing): the size of the main thread's stack in LC_MAIN. For programs of one architecture"""
import struct, sys
from pathlib import Path

path, size = Path(sys.argv[1]), int(sys.argv[2], 0)
data = bytearray(path.read_bytes())
if struct.unpack_from("<I", data)[0] != 0xFEEDFACF:
    sys.exit(f"{path}: not a 64-bit program of one architecture")
at = 32
for _ in range(struct.unpack_from("<I", data, 16)[0]):
    command, length = struct.unpack_from("<II", data, at)
    if command == 0x80000028:
        struct.pack_into("<Q", data, at + 16, size)
        path.write_bytes(data)
        sys.exit()
    at += length
sys.exit(f"{path}: no LC_MAIN")
