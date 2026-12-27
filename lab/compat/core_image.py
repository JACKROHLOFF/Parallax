"""Core Image as macOS computes it, against ours: two answers of asked/core-image-values.m.

core_image.py MACOS OURS            each filter once, the furthest from macOS first: how far the values lie apart (0-1000), which
                                    parameters have other defaults or limits, other extents; what only one side knows
core_image.py MACOS OURS FILTER     everything about one filter, line by line, the values of a few places beside each other
"""
import lzma
import math
import re
import sys


def read(path):
    pictures, keys, heads, facts = {}, {}, {}, {}
    for line in (lzma.open if path.endswith(".xz") else open)(path, "rt", errors="replace"):
        line = re.sub(r"^(ok +\S+ \(.*? s\) |     )", "", line.rstrip("\n"))  # what our own test runner puts before it
        parts = [p.strip() for p in line.split("|")]
        if line.startswith("fact "):
            facts[parts[0]] = parts[1:]
        elif line.startswith("filter "):
            heads[parts[0][7:]] = parts[1:]
        elif line.startswith("key "):
            _, name, key = parts[0].split()
            keys.setdefault(name, {})[key] = [number(p) for p in parts[1:9]]
        elif line.startswith("CI") and len(parts) > 1:
            pictures.setdefault(parts[0].split()[0], {})[parts[0]] = parts[1:]
        elif line.startswith(("ended |", "raised |")):
            facts[" ".join(parts[:2])] = parts[2:]
    return pictures, keys, heads, facts


def number(text):
    """3.14159 and 3.142 are one default"""
    try:
        return "%.3g" % float(text)
    except ValueError:
        return re.sub(r"-?\d+\.\d+", lambda m: "%.3g" % float(m.group()), text)


def places(picture):
    """Which value stands where: the program takes up to 16 x 16 points of the part of the picture around 0..64, the uppermost first"""
    extent, area, values = picture[:3]
    left, bottom, across, down = (int(n) for n in area.split())
    if extent == "infinite":
        wide, high = 64, 64
    else:
        x, y, w, h = (float(n) for n in extent.split())
        wide = math.ceil(min(x + w, 96)) - left
        high = math.ceil(min(y + h, 96)) - bottom
    values = values.split()
    return {(left + i * wide // across, bottom + high - 1 - j * high // down): values[(j * across + i) * 4:(j * across + i) * 4 + 4]
            for j in range(down) for i in range(across)}


def apart(a, b):
    """How far two pictures lie apart: the mean of all values, the largest; None if they can't be compared"""
    if len(a) < 3 or len(b) < 3:
        return None
    a, b = places(a), places(b)
    both = a.keys() & b.keys()
    far = [abs(int(x) - int(y)) for at in both for x, y in zip(a[at], b[at]) if x != "n" and y != "n"]
    if len(far) < 64 and len(far) < 4 * min(len(a), len(b)):
        return None
    return sum(far) / len(far), max(far)


def main(theirs, ours, only=None):
    (tp, tk, th, tf), (op, ok, oh, of) = read(theirs), read(ours)
    rows = []
    for name in sorted(tp):
        if only and name != only:
            continue
        notes, worst, mean = [], 0, 0
        if name not in op:
            rows.append((2000, 0, name, ["not known here"]))
            continue
        for what, a in tp[name].items():
            b = op[name].get(what)
            if b is None:
                continue
            if a[0] != b[0]:
                notes.append(f"{what[len(name):].strip() or 'plain'}: extent {a[0]}, ours {b[0]}")
            far = apart(a, b)
            if only:
                print(what, "|", a[0], "|", b[0], "|", "can't be compared" if far is None else "mean %.1f, most %d" % far)
                for side, v in (("macOS", a), ("ours ", b)):
                    if len(v) > 2:
                        print("  ", side, v[2][:200])
            if far is None:
                if a[0] != "nil" and b[0] == "nil":
                    worst = 1500
                elif a[0] != "nil":
                    mean = max(mean, 1000)  # nothing in common to compare
            elif far[0] > mean:
                mean, worst = far[0], max(worst, far[1])
        for key in sorted(set(tk.get(name, {})) | set(ok.get(name, {}))):
            a, b = tk.get(name, {}).get(key), ok.get(name, {}).get(key)
            if a != b:
                notes.append(f"{key}: " + ("not on macOS" if a is None else "missing here" if b is None else f"{' '.join(a)}, ours {' '.join(b)}"))
        if th.get(name) != oh.get(name):
            notes.append(f"named {th.get(name)}, ours {oh.get(name)}")
        rows.append((mean + (1500 if worst == 1500 else 0), worst, name, notes))
    rows.sort(key=lambda r: -r[0])
    exact = sum(1 for r in rows if r[0] < 4)
    for mean, worst, name, notes in rows:
        if mean >= 4 or notes:
            print(f"{'no picture here' if mean >= 1500 else 'mean %.1f, most %d' % (mean, worst):24} {name}")
            for n in notes if only else notes[:4]:
                print("      ", n[:260])
    print(f"{exact} of {len(rows)} filters lie within 4 of 1000 of macOS; only ours: {' '.join(sorted(set(op) - set(tp))) or 'none'}")
    if not only:
        for what in tf:
            if tf[what] != of.get(what):
                print(what, "\n   macOS", " | ".join(tf[what])[:220], "\n   ours ", " | ".join(of.get(what, ["-"]))[:220])


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(*sys.argv[1:4])
