#!/usr/bin/env python3
"""What a run of the test group lost and won against an earlier one.

    lost.py OLD.tsv NEW.tsv

Tests that fail on genuine macOS too (mac-suite/outdated-tests.tsv) are counted apart: they describe an older macOS and are no loss.
"""
import os
import re
import sys


def results(path):
    out = {}
    for line in open(path, errors='replace'):
        cell = line.rstrip('\n').split('\t')
        if len(cell) > 1:
            out[cell[0]] = (cell[1], cell[4] if len(cell) > 4 else '')
    return out


def main():
    old, new = results(sys.argv[1]), results(sys.argv[2])
    here = os.path.dirname(os.path.abspath(__file__))
    dated = {}
    for line in open(os.path.join(here, '../mac-suite/outdated-tests.tsv')):
        cell = line.rstrip('\n').split('\t')
        if not line.startswith('#') and len(cell) > 1:
            dated[cell[0]] = cell[1]
    lost, apart, still, won, gone = [], [], [], [], []
    for name, (state, words) in sorted(new.items()):
        short = re.sub(r'^\w+--|-x86_64$', '', name)
        before = old.get(name, ('new',))[0]
        if state == 'FAIL':
            if short in dated:
                apart.append(short)
            elif before == 'FAIL':
                still.append(short)
            else:
                lost.append((short, before, words))
        elif before == 'FAIL' and state == 'ok':
            won.append(short)
    gone = [name for name in old if name not in new]
    print(f'{len(lost)} lost, {len(won)} won, {len(still)} fail as before, {len(apart)} fail on macOS too, {len(gone)} not run any more')
    for short, before, words in lost:
        fails = [part.strip() for part in words.split(' | ') if re.search(r'fail|crash|stub', part, re.I)]
        print(f'  {short} (was {before}): {(fails or [words])[0][:150]}')
    if won:
        print('won: ' + ' '.join(won))
    if gone:
        print('not run any more: ' + ' '.join(gone)[:600])


if __name__ == '__main__':
    main()
