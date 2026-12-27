#!/usr/bin/env python3
"""Holds Darling's drawing of every control against macOS's: look_judge.py MACOS EVERY [MOST] [NEAR]

MACOS: the flat places as compat/asked/control-look.m says them on macOS; EVERY: the same program's answer in Darling with EVERY=1.
A place agrees when no colour part, seen on white and on black, is further off than NEAR (16 of 255)."""
import collections
import sys


def read(path):
    found = {}
    for line in open(path, errors="replace"):
        cells = line.split()
        if len(cells) == 7 and "/" in cells[0]:
            found[(cells[0], cells[1], cells[2])] = [int(c) for c in cells[3:]]
    return found


def seen(c):
    alpha = c[3]
    return [v for v in c[:3]] + [v + 255 - alpha for v in c[:3]]  # premultiplied: on black and on white


macos, ours = read(sys.argv[1]), read(sys.argv[2])
most, near = int(sys.argv[3]) if len(sys.argv) > 3 else 25, int(sys.argv[4]) if len(sys.argv) > 4 else 16
good, wrong, missing = collections.Counter(), collections.defaultdict(list), 0
for place, colour in macos.items():
    if place not in ours:
        missing += 1
        continue
    off = max(abs(a - b) for a, b in zip(seen(colour), seen(ours[place])))
    if off <= near:
        good[place[0]] += 1
    else:
        wrong[place[0]].append((place[1], place[2], colour, ours[place]))
total = sum(good.values()) + sum(map(len, wrong.values()))
clean = len({p[0] for p in macos} - set(wrong))
print(f"{sum(good.values())} of {total} places as on macOS ({100 * sum(good.values()) / max(total, 1):.1f} %), {clean} of {len({p[0] for p in macos})} pictures without a difference, {missing} not drawn")
groups = collections.defaultdict(list)
for name, places in wrong.items():
    parts = name.split("/")
    groups["/".join(parts[:2])].append((name, places))
for key, items in sorted(groups.items(), key=lambda i: -sum(len(p) for _, p in i[1]))[:most]:
    name, places = max(items, key=lambda i: len(i[1]))
    x, y, a, b = places[len(places) // 2]
    print(f"{sum(len(p) for _, p in items):5} {key:22} {len(items)} pictures, {name.split('/', 2)[-1] if name.count('/') > 1 else ''} at {x},{y}: macOS {a} ours {b}")
