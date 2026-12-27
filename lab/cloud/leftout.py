#!/usr/bin/env python3
"""Our changes in folders that the build takes ready-made from the nightly build: none of them would be in the result.

    leftout.py SOURCE PURE PATTERN      (PATTERN: LEAVE in world.sh; PURE: upstream's untouched source)
"""
import collections
import os
import re
import sys

CODE = ('.c', '.m', '.mm', '.cpp', '.cc', '.h', '.swift', '.S', 'CMakeLists.txt')


def main():
    ours, pure, pattern = sys.argv[1], sys.argv[2], re.compile(sys.argv[3])
    found = collections.Counter()
    folders = [os.path.join(part, name) for part in ('external', 'frameworks', '') if os.path.isdir(os.path.join(ours, part))
               for name in os.listdir(os.path.join(ours, part))]
    # a folder is walked when it matches, or when the pattern names something inside it
    inner = {'frameworks/Carbon', 'external/mDNSResponder', 'external/sqlite'}
    for folder in sorted(set(folders) - {'external', 'frameworks'}):
        if not pattern.search(folder + '/') and folder not in inner:
            continue
        for where, _, files in os.walk(os.path.join(ours, folder)):
            for name in files:
                path = os.path.relpath(os.path.join(where, name), ours)
                if not name.endswith(CODE) or '/tests/' in path or not pattern.search(path):
                    continue
                mine, theirs = os.path.join(ours, path), os.path.join(pure, path)
                if not os.path.exists(theirs) or open(mine, 'rb').read() != open(theirs, 'rb').read():
                    found[folder] += 1
    for folder, count in sorted(found.items()):
        print(f'NOT IN THE BUILD: {count} files of ours in {folder} (LEAVE in world.sh)')
    return bool(found)


if __name__ == '__main__':
    sys.exit(main())
