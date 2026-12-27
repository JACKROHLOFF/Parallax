#!/usr/bin/env python3
"""sdks.py FOLDER: which SDK were the apps built with? Reads the zipped downloads in FOLDER, nothing is run.

macOS shows an app the look and the behaviour of the system that its SDK belongs to (older.py in
compat/asked measures how much that is), so this says which of the two answers most apps need."""
import collections
import pathlib
import re
import struct
import sys
import zipfile

MAIN = re.compile(r'^(?:[^/]+/){0,3}[^/]+\.app/Contents/MacOS/[^/]+$')


def sdk(data):
    """The SDK in the build version of a Mach-O file, the ARM part of a fat one if there is one"""
    if data[:4] == b'\xca\xfe\xba\xbe':
        parts = [struct.unpack('>5I', data[8 + 20 * i:28 + 20 * i]) for i in range(struct.unpack('>I', data[4:8])[0])]
        parts.sort(key=lambda part: part[0] != 0x100000c)
        data = data[parts[0][2]:]
    if data[:4] != b'\xcf\xfa\xed\xfe':
        return None
    at = 32
    for _ in range(struct.unpack('<I', data[16:20])[0]):
        command, size = struct.unpack('<2I', data[at:at + 8])
        if command == 0x32:
            return struct.unpack('<I', data[at + 16:at + 20])[0]
        if command == 0x24:
            return struct.unpack('<I', data[at + 12:at + 16])[0]
        at += size
    return None


def main():
    found = {}
    for path in sorted(pathlib.Path(sys.argv[1]).glob('*.zip')):
        try:
            with zipfile.ZipFile(path) as archive:
                for entry in archive.infolist():
                    if MAIN.match(entry.filename) and 4096 < entry.file_size < 400 << 20 and '__MACOSX' not in entry.filename:
                        value = sdk(archive.read(entry))
                        if value:
                            found[path.stem] = value >> 16
                            break
        except (OSError, zipfile.BadZipFile, struct.error, RuntimeError, NotImplementedError, EOFError):
            continue
    count = collections.Counter(found.values())
    for major in sorted(count):
        print(f'SDK {major}: {count[major]}')
    new = sum(n for major, n in count.items() if major >= 26)
    print(f'{len(found)} apps, {new} built with 26 or newer ({100 * new / max(1, len(found)):.0f} %), {len(found) - new} older')
    if len(sys.argv) > 2:
        pathlib.Path(sys.argv[2]).write_text(''.join(f'{name}\t{major}\n' for name, major in sorted(found.items())))


if __name__ == '__main__':
    main()
