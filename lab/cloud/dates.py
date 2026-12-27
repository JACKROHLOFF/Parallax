#!/usr/bin/env python3
"""dates.py SOURCE BUILT-FROM: makes a build folder that was made from one source usable for another.

ninja builds again what is newer than its result. A file of SOURCE that differs from the same file of BUILT-FROM becomes new,
whatever its date says; one that is the same gets the date it had there.
"""
import concurrent.futures
import filecmp
import os
import sys


def walk(top):
    for folder, inside, files in os.walk(top):
        inside[:] = [d for d in inside if d != ".git" and not os.path.islink(os.path.join(folder, d))]
        for name in files:
            yield os.path.relpath(os.path.join(folder, name), top)


def main():
    source, built = sys.argv[1:3]

    def one(name):
        a, b = os.path.join(source, name), os.path.join(built, name)
        if os.path.islink(a):
            return 0
        if os.path.isfile(b) and not os.path.islink(b) and filecmp.cmp(a, b, shallow=False):
            time = os.stat(b)
            os.utime(a, ns=(time.st_atime_ns, time.st_mtime_ns))
            return 0
        os.utime(a)
        return 1

    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        names = list(walk(source))
        new = sum(pool.map(one, names, chunksize=200))
    print(f"{len(names)} files, {new} differ from what the build was made from")


if __name__ == "__main__":
    main()
