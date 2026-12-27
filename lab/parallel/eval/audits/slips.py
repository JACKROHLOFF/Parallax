#!/usr/bin/env python3
"""slips.py foundation|appkit: do macOS's recorded answers stand at the right calls? Asks only macOS's own recording and the declared types of the methods, nothing of Darling: an answer to a method that returns nothing says "void", one that returns an
object can't be a bare number, and so on. Prints each answer whose form can't belong to its method, runs of them, and for each run how many forms fit when the answers are moved by one line."""
import lzma, os, re, sys
from pathlib import Path
LAB = Path(__file__).resolve().parents[3]; W = os.environ.get("WORK", os.path.expanduser("~/bare-work")) + "/calls"; g = sys.argv[1]
mac = dict(l.split("\t", 1) for l in lzma.open(LAB / f"compat/calls/macos/{g}.tsv.xz", "rt", errors="replace").read().split("\n") if "\t" in l)
types = {}
for l in open(f"{W}/survey.tsv"):
    r = l.rstrip("\n").split("\t")
    if r[0] == "M": types[r[2], r[3], r[4]] = r[5].split(",")[0].strip()
rows = [l.rstrip("\n").split("\t") for l in open(f"{W}/{g}.cases")]


def fits(row, said):
    """Can this answer come from this method? None: the answer says nothing (it raised, ended, is missing)."""
    t = types.get((row[1], row[2], row[3]), "id"); said = said.split(" error: ")[0]
    if re.match(r"raises|ends|no end|absent|no class|no receiver|throws|other arguments|argument \d|doesn't", said): return None
    if t in ("v", "void"): return said == "" if row[2] == "+" else said.startswith("void ")
    if said.startswith("void ") or said == "": return False
    if t == "_Bool": return said in ("0", "1")
    if re.match(r"struct (CGRect|CGPoint|CGSize|_NSRange|NSEdgeInsets|CGAffineTransform|CATransform3D|NSDirectional)", t) and not t.endswith("*"): return said.startswith("{")
    if t in ("double", "float") or re.match(r"(unsigned |signed )?(int|long|short|char)\b", t) and "*" not in t or re.match(r"enum \w+$", t): return bool(re.fullmatch(r"-?[\d.]+(e[-+]?\d+)?|nan|-?inf", said))
    if t.endswith("*") and not t.startswith(("struct", "const", "void", "unsigned", "char", "int")) or t in ("id", "instancetype"): return not re.fullmatch(r"-?[\d.]+(e[-+]?\d+)?|\{.*", said) or t == "NSNumber *" or t == "id"
    return None


bad = [i for i, r in enumerate(rows) if fits(r, mac.get(r[0], "ends")) is False]
print(f"{g}: {len(rows)} calls, {len(bad)} answers can't belong to the method they stand at")
runs = []
for i in bad:
    if runs and i - runs[-1][-1] <= 8: runs[-1].append(i)
    else: runs.append([i])
for r in runs:
    a, b = r[0], r[-1]; print(f"  calls {rows[a][0]} to {rows[b][0]}, {len(r)} of {b - a + 1}: {rows[a][1]} {rows[a][2]}{rows[a][3]} said {mac[rows[a][0]][:50]!r}" + (f" ... {rows[b][1]} {rows[b][2]}{rows[b][3]} said {mac[rows[b][0]][:50]!r}" if b > a else ""))
    if len(r) > 3:
        for d in (0, -1, 1):   # the answer of call i stands at i + d
            f = [fits(rows[i], mac.get(rows[i + d][0], "ends")) for i in range(a, b + 1)]; print(f"     answers taken {'where they stand' if not d else 'one line ' + ('earlier' if d < 0 else 'later')}: {f.count(True)} fit, {f.count(False)} can't")
if len(sys.argv) > 3:
    for i in range(int(sys.argv[2]), int(sys.argv[3])): r = rows[i]; print(r[0], r[1], r[2] + r[3], *r[4:], types.get((r[1], r[2], r[3])), "|", mac.get(r[0], "-")[:90], "|", fits(r, mac.get(r[0], "ends")))
if os.environ.get("POWER"):   # would a slip elsewhere have been seen? every stretch of 30 calls, moved by one line
    seen = n = 0
    for a in range(0, len(rows) - 31, 10):
        wrong = sum(fits(rows[i], mac.get(rows[i - 1][0], "ends")) is False for i in range(a + 1, a + 31)); n += 1; seen += wrong >= 1
    print(f"a slip of 30 calls anywhere would show in {seen} of {n} places ({100 * seen / n:.0f} %)")
if os.environ.get("WITNESS"):  # the factory's recording, made on another day by another program: which place agrees with it?
    sys.path.insert(0, str(Path(__file__).resolve().parents[1])); import imitation; s = imitation.seen_factory(); a, b = map(int, os.environ["WITNESS"].split("-")); stand = moved = both = neither = 0
    for i in range(a, b + 1):
        r = rows[i]; there = s.get((r[1], r[3]))
        if not there or len(r) > 5: continue
        here, before = mac[r[0]] in there, mac[rows[i - 1][0]] in there; stand += here and not before; moved += before and not here; both += here and before; neither += not here and not before
    print(f"calls {a} to {b}, getters that the factory's recording knows: only the answer where it stands agrees with it {stand}, only the one a line earlier {moved}, both {both}, neither {neither}")
