#!/usr/bin/env python3
"""ledger.py: what the work brings, in numbers over time, so that an investment in tools or in the platform can be judged by its effect.
ledger.py add MEASURE VALUE [NOTE...]   one line more (the tools do this themselves: swbuild.py, fullrun.sh, demand.py's caller, apps.sh)
ledger.py show [MEASURE...]             first, best and last value of each measure
The lines are in ledger.tsv beside this file: time (UTC), measure, value, note. Measures end in what they count: "apps" and "tests" should grow, "seconds" and "names" shrink."""
import datetime, sys
from pathlib import Path

BOOK = Path(__file__).with_name("ledger.tsv")


def rows():
    return [line.split("\t") for line in BOOK.read_text().splitlines() if line] if BOOK.exists() else []


def add(measure, value, note=""):
    float(value)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")
    with BOOK.open("a") as book:
        book.write("\t".join([stamp, measure, str(value), " ".join(note.split())]) + "\n")


def show(wanted):
    book = {}
    for stamp, measure, value, note in rows():
        if not wanted or any(w in measure for w in wanted):
            book.setdefault(measure, []).append((stamp, float(value), note))
    for measure, lines in sorted(book.items()):
        lines.sort()
        shrinks = measure.endswith(("seconds", "names", "failed"))
        values = [v for _, v, _ in lines]
        first, last, best = values[0], values[-1], (min if shrinks else max)(values)
        worse = last > first if shrinks else last < first
        change = "" if len(lines) == 1 else "worse than at first" if worse else "same" if last == first else "better"
        print(f"{measure:46} {first:8g} -> {last:8g}  best {best:8g}  {len(lines):3} times  {change}  {lines[-1][2][:70]}")


if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[1] == "add":
        add(sys.argv[2], sys.argv[3], " ".join(sys.argv[4:]))
    elif len(sys.argv) > 1 and sys.argv[1] == "show":
        show(sys.argv[2:])
    else:
        sys.exit(__doc__)
