"""Fail if a new alltests.py run loses coverage or a previous pass."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from triage import ARCHES, read


def assess(before, after):
    changes = {}
    counts = Counter()
    for key in sorted(before.keys() | after.keys()):
        old = before.get(key, ('absent',))[0]
        new = after.get(key, ('absent',))[0]
        if new == 'absent':
            kind = 'missing test'
        elif new == 'NONE':
            kind = 'no result'
        elif new == 'SKIP':  # it needs something beside it (a driver, a fixture): no loss unless it passed without
            kind = 'lost pass' if old == 'ok' else 'set aside'
        elif new == 'FAIL':
            kind = {'ok': 'lost pass', 'FAIL': 'still failing',
                    'absent': 'new failure', 'NONE': 'previously unmeasured failure', 'SKIP': 'new failure'}[old]
        else:
            kind = {'ok': 'held', 'FAIL': 'recovered', 'absent': 'new pass',
                    'NONE': 'previously unmeasured pass', 'SKIP': 'recovered'}[old]
        counts[kind] += 1
        if kind not in ('held', 'still failing', 'set aside'):
            changes[key] = dict(previous=old, current=new, kind=kind)
    blockers = ('missing test', 'no result', 'lost pass', 'new failure', 'previously unmeasured failure')
    return dict(needs_review=any(counts[k] for k in blockers), counts=counts, changes=changes)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('arch', choices=ARCHES)
    p.add_argument('previous', type=Path)
    p.add_argument('current', type=Path)
    args = p.parse_args()
    result = assess(read(args.previous, args.arch), read(args.current, args.arch))
    print(json.dumps(result, indent=2))
    sys.exit(int(result['needs_review']))
