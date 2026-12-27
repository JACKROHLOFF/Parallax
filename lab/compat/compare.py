"""Compare observations from collect.py. No missing or unstable result earns a pass."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from collect import REVIEWED, digest
from probes import CASES, ZONES, source
from triage import ARCHES


def status(record, key):
    runs = record.get('runs', [])
    if record.get('error') or len(runs) != 2:
        return 'incomplete'
    states = [r.get('status') for r in runs]
    if any(s not in ('ok', 'failed') for s in states):
        return 'incomplete'
    if states[0] != states[1] or runs[0].get('code') != runs[1].get('code'):
        return 'unstable'
    if states[0] == 'failed':
        return 'failed'
    if any(r.get('code') != '0' for r in runs):
        return 'incomplete'
    if key in CASES:
        for r in runs:
            v = r.get('values')
            if not isinstance(v, list) or len(v) != len(CASES[key]) or not all(isinstance(x, str) and x for x in v):
                return 'incomplete'
    return 'ok'


def compare(mac, darling):
    for data, side in ((mac, 'macos'), (darling, 'darling')):
        if data.get('side') != side or data.get('format') != 1 or not data.get('system'):
            raise ValueError('wrong side or missing system/version')
    if not darling.get('build'):
        raise ValueError('missing Darling build identity')
    expected = {k: digest(source(k).encode()) for k in CASES}
    expected.update({m + '--' + n: sha for n, (m, sha) in REVIEWED.items()})
    counts, findings, clusters = Counter(), [], Counter()
    for arch in ARCHES:
        for key, sha in expected.items():
            pair = (mac, darling)
            records = [d['runs'].get(arch, {}).get(key, {}) for d in pair]
            states = [status(r, key) for r in records]
            hashes = [d['tests'].get(key) for d in pair]
            info = dict(arch=arch, program=key, states=states)
            if None in hashes:
                reason = 'missing source'
            elif hashes != [sha, sha]:
                reason = 'source mismatch'
            elif 'incomplete' in states or 'unstable' in states:
                reason = 'incomplete' if 'incomplete' in states else 'unstable'
            elif 'failed' in states:
                reason = ('both failed' if states == ['failed', 'failed'] else
                          'Mac failed' if states[0] == 'failed' else 'Darling failed')
            elif key not in CASES:
                counts['test passed on both'] += 1
                continue
            else:
                for i, inputs in enumerate(CASES[key]):
                    a, b = [[run['values'][i] for run in record['runs']] for record in records]
                    if a[0] != a[1] or b[0] != b[1]:
                        kind = 'unstable case'
                    elif a[0] != b[0]:
                        kind = 'different case'
                    else:
                        counts['matching case'] += 1
                        continue
                    counts[kind] += 1
                    group = key + ('/' + ZONES[inputs[0]] if key == 'zones' else '')
                    clusters[(kind, group)] += 1
                    findings.append(dict(**info, reason=kind, index=i, inputs=inputs, macos=a, darling=b))
                continue
            counts[reason] += 1
            findings.append(dict(**info, reason=reason))
    return dict(macos=mac['system'], darling=darling['build'], counts=counts,
                groups=[dict(reason=k, group=g, observations=n) for (k, g), n in clusters.most_common()],
                findings=findings)


def save_examples(report, folder):
    folder.mkdir(parents=True, exist_ok=False)
    for item in report['findings']:
        if item['reason'] != 'different case':
            continue
        key, index = item['program'], item['index']
        p = folder / f'{key}-{index}.m'
        if not p.exists():
            p.write_text(source(key, index))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mac', type=Path)
    p.add_argument('darling', type=Path)
    p.add_argument('--examples', type=Path)
    args = p.parse_args()
    report = compare(json.loads(args.mac.read_text()), json.loads(args.darling.read_text()))
    if args.examples:
        save_examples(report, args.examples)
    report['evidence_sha256'] = [digest(p.read_bytes()) for p in (args.mac, args.darling)]
    print(json.dumps(report, indent=2))
    sys.exit(bool(report['findings']))
