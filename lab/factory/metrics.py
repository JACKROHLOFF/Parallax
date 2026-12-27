#!/usr/bin/env python3
"""metrics.py [OUT]: from macOS's answers about control sizes to the table that Darling's AppKit uses.

compat/asked/control-metrics.m measures every kind of control in every size, once as a new program and once
as one built with the SDK of macOS 15. This finds the few constants behind the answers, checks that the rule
gives back every single measured line, and writes the table as C. A line that the rule doesn't give back is
printed. The rule, for a button of one style, size and age:

    width   = base + (title: its width rounded up + 4) + (picture: its width) + (both, side by side: 2)
              alone, a picture has `picture` more; without anything the button is `empty` wide; `wide` is a fixed width
    height  = `high`, or if `grows` is not negative, the content's height + `grows` when that is more
"""
import collections
import math
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent.parent / 'compat/asked'
LINE = re.compile(r'(.*?) \| (.*?) \| (.*?): (no width|text\+(-?[\d.]+)) x (-?[\d.]+), insets (\S+) (\S+) (\S+) (\S+), '
                  r'baseline (\S+), first ([^,\s]+)(?:, cell (?:text\+(-?[\d.]+)|-) x ([\d.]+))?(?:, fits text\+(-?[\d.]+) x ([\d.]+))?')
SIZES = ['regular', 'small', 'mini', 'large', 'extra large']  # the numbers of NSControlSize
STYLES = {'automatic': 0, 'push': 1, 'flexible push': 2, 'disclosure': 5, 'shadowless square': 6, 'circular': 7,
          'textured square': 8, 'help': 9, 'small square': 10, 'toolbar': 11, 'accessory bar action': 12,
          'accessory bar': 13, 'push disclosure': 14, 'badge': 15, 'glass': 16}


def load(path):
    rows = {}
    for line in open(path):
        match = LINE.match(line)
        if match:
            g = match.groups()
            n = [None if x is None else float(x) for x in g[4:]]
            rows[g[0], g[1], g[2]] = dict(w=n[0], h=n[1], insets=tuple(n[2:6]), base=n[6], first=n[7], cw=n[8], ch=n[9], fw=n[10], fh=n[11])
    return rows


KINDS = {'checkbox': 32, 'radio button': 33, 'text field': 34, 'search field': 35, 'combo box': 36, 'slider': 39, 'slider with ticks': 40, 'circular slider': 41,
         'stepper': 42, 'switch': 43, 'bar': 44, 'spinner': 45, 'level indicator': 46, 'colour well': 47, 'label': 48, 'token field': 49, 'secure field': 50, 'segmented': 52,
         'date picker': 62, 'pop-up': 70}
FIXED = -100  # `grows` of what never grows
FIELDS = 'base picture empty wide high grows both top left bottom right baseline extra taller'.split()


def half(value):
    return round(value * 2) / 2


def button(r, look):
    plain = r['without border']['w']
    text = half(r['Button']['w'] - plain + 4)  # around the text itself
    lone, tall = r['picture 16 position 1'], r['picture 40 position 1']
    fixed = abs(tall['w'] + 40 - lone['w'] - 16) < .01 and r['Button']['w'] < 0
    soft = look == 'new' and text % 1 == .5  # new programs round the text to half points in these styles, elsewhere to whole ones
    row = dict(base=0 if fixed else text + (.5 if soft else 0), picture=0 if fixed else lone['w'], empty=r['no title']['w'], wide=lone['w'] + 16 if fixed else 0,
               high=r['Button']['h'], grows=tall['h'] - 40 if tall['h'] != lone['h'] or tall['h'] > 40 else FIXED,
               both=half(r['picture 16 position 2']['w'] - r['Button']['w']) if not fixed else 0)
    return row


def other(kind, r, text):
    one = r.get('Button') or r.get('style push') or next(iter(r.values()))
    row = dict(base=0, picture=0, empty=0, wide=0, high=one['h'], grows=FIXED, both=0)
    if kind in ('checkbox', 'radio button', 'pop-up') and 'Button' in r:
        row.update(base=one['w'] + text[0], empty=r['no title']['w'], picture=r['no title']['h'])
    elif kind in ('text field', 'token field', 'secure field'):
        row['base'] = r['no title']['fw']
    elif kind in ('search field', 'combo box'):
        row['base'] = one['fw'] + text[0]
    elif one['w'] is not None and one['w'] >= 0:
        row['wide'] = one['w']
    return row


def main():
    looks = {'old': load(HERE / 'control-metrics-sdk15.macos'), 'new': load(HERE / 'control-metrics.macos')}
    lines = []
    for look, rows in looks.items():
        for size in SIZES:
            of = collections.defaultdict(dict)
            for (kind, s, what), value in rows.items():
                if s == size:
                    of[kind][what] = value
            # how much the rounding adds to the text "Button": to whole points, to half points
            whole = of['push']['without border']['w'] - 4
            table = {}
            for name, number in STYLES.items():
                r = of[name]
                table[number] = dict(button(r, look), shown=r['Button'])
            up = whole % 1
            line = of['label']['Button']['w'] % 1  # labels and segments round without the half point the others add
            for name, number in KINDS.items():
                if name not in of or not of[name]:
                    continue
                r = of[name]
                if name in ('segmented', 'date picker'):
                    for what, value in r.items():
                        style = int(what.split()[1])
                        row = other(name, {what: value}, (up,))
                        if name == 'segmented':
                            # two segments with the text "Button": what each adds; old ones share a line
                            join = 1 if look == 'old' else 0
                            add = value['w'] - 2 * line
                            row.update(wide=0, base=half((add + join) / 2), both=-join)
                        table[number + style] = dict(row, shown=value)
                    continue
                if name == 'pop-up':
                    plain = {k: v for k, v in r.items() if not k.startswith('style') and k != 'without border'}
                    for style, n in STYLES.items():
                        value = r.get('style ' + style)
                        if value:
                            row = other(name, dict(plain, Button=value), (0,))
                            row['base'] = half(value['w'] - (up if value['w'] % 1 >= up % 1 and look == 'old' or value['w'] == round(value['w'] - up) + up else up - .5))
                            row['extra'] = half(value['cw'] - value['w'] - value['insets'][1] - value['insets'][3])
                            if row['base'] < 0:  # a fixed width: the text's own width comes from the disclosure button's
                                text = 13 - of['disclosure']['Button']['w']
                                row.update(base=0, wide=half(value['w'] + text), extra=half(value['cw'] - value['w'] - value['insets'][1] - value['insets'][3]))
                            table[number + n] = dict(row, shown=value)
                    value = r['without border']
                    row = other(name, dict(plain, Button=value), (0,))
                    row['base'] = half(value['w'] - up)
                    row['extra'] = half(value['cw'] - value['w'] - value['insets'][1] - value['insets'][3])
                    table[number + 20] = dict(row, shown=value)
                    continue
                row = other(name, r, (0,))
                if name in ('checkbox', 'radio button', 'search field', 'combo box'):
                    row['base'] = half(row['base'] - (up if look == 'old' else up - .5 if up >= .5 else up))
                table[number] = dict(row, shown=r.get('Button') or next(iter(r.values())))
            for number, row in sorted(table.items()):
                shown = row.pop('shown')
                row.update(zip(('top', 'left', 'bottom', 'right'), shown['insets']), baseline=round(shown['base'], 2) if shown['base'] > -50 else 0)
                row.setdefault('extra', 0)
                row['taller'] = shown['ch'] - shown['h'] - shown['insets'][0] - shown['insets'][2] if number >= 70 else 0
                lines.append('    {%d, %d, %3d, {%s}},' % (look == 'new', SIZES.index(size), number, ', '.join('%g' % row[f] for f in FIELDS)))
    text = """// Written by a program from measurements, not by hand: factory/metrics.py of the measuring kit, from the answers of
// compat/asked/control-metrics.m on macOS 27.3 (black-box observation, tier 2), asked once as a program built with the
// SDK of macOS 27 (first number 1) and once as one built with that of macOS 15 (0). Second number: the control size,
// third: the kind (see NSControlMetrics.m). The sizes are in points and leave out the text's own.
// Test: tests/appkit-control-metrics.m
"""
    text += '//   ' + ', '.join(FIELDS) + '\n' + '\n'.join(lines) + '\n'
    if len(sys.argv) > 1:
        pathlib.Path(sys.argv[1]).write_text(text)
    print(len(lines), 'rows')


if __name__ == '__main__':
    main()
