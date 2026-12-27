#!/usr/bin/env python3
"""metrics_judge.py MACOS DARLING [MOST]: compares two answers of control-metrics where the fonts are not the same.

Widths may be a point apart (the text's own rounding); a fixed width is known only as text + N, so it is left out when
the texts differ. Everything else must be equal."""
import collections
import sys

import metrics

a, b = metrics.load(sys.argv[1]), metrics.load(sys.argv[2])
most = int(sys.argv[3]) if len(sys.argv) > 3 else 40
same, kinds, shown = 0, collections.Counter(), collections.defaultdict(list)
for key, x in a.items():
    y = b.get(key)
    if y is None:
        kinds['no answer', key[0]] += 1
        continue
    faults = []
    fixed = key[0] in ('disclosure', 'help', 'push disclosure') or x['w'] is not None and x['w'] < 0 or key[0] in ('date picker', 'circular') or x['cw'] is not None and x['cw'] < 0
    if (x['w'] is None) != (y['w'] is None) or x['w'] is not None and not fixed and abs(x['w'] - y['w']) > 1.01:
        faults.append('width %s, here %s' % (x['w'], y['w']))
    if x['h'] != y['h']:
        faults.append('height %s, here %s' % (x['h'], y['h']))
    if x['insets'] != y['insets']:
        faults.append('insets %s, here %s' % (x['insets'], y['insets']))
    if abs(x['base'] - y['base']) > .5 or abs(x['first'] - y['first']) > .5:
        faults.append('baseline %s %s, here %s %s' % (x['base'], x['first'], y['base'], y['first']))
    for w, h, name in (('cw', 'ch', 'cell'), ('fw', 'fh', 'fits')):
        if x[w] is not None and y[w] is not None and not fixed and abs(x[w] - y[w]) > 1.01 or x[h] != y[h]:
            faults.append('%s %s x %s, here %s x %s' % (name, x[w], x[h], y[w], y[h]))
    same += not faults
    for fault in faults:
        kinds[fault.split()[0], key[0]] += 1
        shown[fault.split()[0], key[0]].append('%s | %s: %s' % (key[1], key[2], fault))
print('%d of %d the same' % (same, len(a)))
for kind, n in kinds.most_common(most):
    print('%5d  %-9s %-22s %s' % (n, *kind, shown[kind][len(shown[kind]) // 2] if shown[kind] else ''))
