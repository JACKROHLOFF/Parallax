#!/usr/bin/env python3
"""Holds what our named constants contain (asked/constants.darling) against macOS (asked/constants.macos), or, before macOS has answered, lists what can't be right.

    constants.py            differences: framework, name, ours, macOS's
    constants.py here TESTRUNNER_OUTPUT   writes constants.darling from the output of the program
"""
import re
import sys
from collections import Counter
from pathlib import Path

ASKED = Path(__file__).parent / 'asked'


def read(path):
    out = {}
    for line in path.read_text(errors='replace').splitlines():
        line = re.sub(r'^(ok\s+\S+ \([^)]*\) |\s+)', '', line)
        fields = line.split('\t')
        if len(fields) == 3:
            out[tuple(fields[:2])] = fields[2]
    return out


def main():
    if sys.argv[1:2] == ['here']:
        rows = read(Path(sys.argv[2]))
        (ASKED / 'constants.darling').write_text(''.join(f'{a}\t{b}\t{v}\n' for (a, b), v in sorted(rows.items())))
        return
    ours = read(ASKED / 'constants.darling')
    theirs = ASKED / 'constants.macos'
    if not theirs.exists():
        empty = Counter(framework for (framework, _), value in ours.items() if value == 'null')
        print('macOS has not answered yet. Empty here:', ', '.join(f'{f} {n}' for f, n in empty.most_common()))
        return
    # A symbol may be exported by more than one framework
    real = {name: value for (_, name), value in read(theirs).items()}
    differ = [(f, n, v, real[n]) for (f, n), v in sorted(ours.items()) if n in real and real[n] != v and 'something else' not in (v, real[n])]
    print(f'{sum(n in real for _, n in ours)} of {len(ours)} exist on macOS, {len(differ)} hold something else')
    for row in differ:
        print('\t'.join(row))


if __name__ == '__main__':
    main()
