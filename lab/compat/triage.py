"""Summarize two alltests.py outputs without losing unpaired tests."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

ARCHES = ('arm64', 'x86_64')


def read(path, arch):
    rows = {}
    for i, line in enumerate(path.read_text().splitlines(), 1):
        fields = line.split('\t', 4)
        if len(fields) == 4 and re.match(r'\d{4}-\d\d-\d\d', fields[2]):
            # results-ARCH.tsv as cycle.py keeps it: name without the processor, status, date, build
            fields = [f'{fields[0]}-{arch}', fields[1], '', '', f'{fields[2]} {fields[3]}']
        if len(fields) == 4:
            fields.append('')
        if len(fields) != 5:
            raise ValueError(f'{path}:{i} malformed record')
        key, status, code, seconds, detail = fields
        name, _, actual = key.rpartition('-')
        if actual != arch or not name or name in rows or status not in ('ok', 'FAIL', 'NONE', 'SKIP'):
            raise ValueError(f'{path}:{i} invalid or duplicate record {key} {status}')
        rows[name] = (status, code, detail)
    if not rows:
        raise ValueError(f'{path} empty')
    return rows


def hints(name, row):
    state, code, detail = row
    if state != 'FAIL':
        return []
    out = []
    if re.search(r'\busage:', detail, re.I):
        out.append('check arguments and fixtures')
    if code == 'no end':
        out.append('timeout')
    if code == '77':
        out.append('check skip convention')
    if 'Symbol not found:' in detail:
        out.append('missing symbol')
    if re.search(r'-(?:x11|wayland)(?:-|$)', name):
        out.append('Linux backend')
    if re.search(r'-(?:spi|private|fail-loud)(?:-|$)', name):
        out.append('review nonpublic assumptions')
    if 'appkit-collection-layout-' in name or 'appkit-collection-view-compositional-layout' in name:
        out.append('collection layout')
    if name == 'foundation--nsstring-transforms-date-now':
        out.append('check ARC flags')
    if re.search(r'\b(?:time zone|Europe/|offset 0\b|NSTimeZone)', detail, re.I):
        out.append('check time zone data')
    return out


def report(a, b):
    pairs = Counter()
    counts = {arch: Counter() for arch in ARCHES}
    investigate = {}
    for name in sorted(a.keys() | b.keys()):
        rows = [t.get(name, ('absent', '', '')) for t in (a, b)]
        states = [r[0] for r in rows]
        pairs['/'.join(states)] += 1
        if states == ['ok', 'ok']:
            continue
        investigate[name] = {}
        for arch, row in zip(ARCHES, rows):
            tags = hints(name, row)
            counts[arch].update(tags)
            investigate[name][arch] = dict(status=row[0], code=row[1], hints=tags)
    return dict(order=ARCHES, pairs=pairs, overlapping_hints=counts, investigate=investigate)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arch in ARCHES:
        parser.add_argument(arch, type=Path)
    args = parser.parse_args()
    print(json.dumps(report(*(read(getattr(args, x), x) for x in ARCHES)), indent=2))
