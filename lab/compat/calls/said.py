#!/usr/bin/env python3
"""said.py GROUP CLASS SELECTOR...: every answer that macOS gave to these messages, with receiver and arguments, and Darling's where it differs.
   said.py foundation NSCalendar monthSymbols    (after cloud/truth.sh; OURS=1 shows only what differs, WIDTH=90)"""
import lzma, os, sys
from pathlib import Path
here = Path(__file__).resolve().parent; sys.path.insert(0, str(here))
from generate import APPKIT_ONLY
from pools import ARGUMENTS, RECEIVERS

if len(sys.argv) < 4:
    sys.exit(__doc__)
group, cls, *selectors = sys.argv[1:]
truth, width, only = Path(os.environ["LAB"]) / "scratch/truth", int(os.environ.get("WIDTH", 90)), os.environ.get("OURS")
kinds = [k for k in ARGUMENTS if group != "foundation" or not APPKIT_ONLY.search(k + " " + " ".join(ARGUMENTS[k][:1]))]
values = [[v for v in ARGUMENTS[k] if group != "foundation" or not APPKIT_ONLY.search(v)] for k in kinds]


def answers(text):
    return dict(line.split("\t", 1) for line in text.splitlines() if "\t" in line)


mac = answers(lzma.open(here / f"macos/{group}.tsv.xz").read().decode("utf-8", "replace"))
ours = answers((truth / f"{group}-{os.environ.get('ARCH', 'x86_64')}.tsv").read_text(errors="replace"))
receivers = RECEIVERS.get(cls, [])
for line in (truth / f"{group}.cases").read_text().splitlines():
    number, of, sign, selector, receiver, *arguments = line.split("\t")
    if of != cls or selector not in selectors:
        continue
    given = [values[int(kind)][int(which)] for kind, which in (a.split(":") for a in arguments)]
    a, b = mac.get(number, "-"), ours.get(number, "-")
    if a == b and only:
        continue
    who = receivers[int(receiver)] if sign == "-" and int(receiver) < len(receivers) else cls
    try:
        print(f"{sign}{selector} | {who[:40]} | {', '.join(x[:40] for x in given)} | {a[:width]}" + ("" if a == b else f"   OURS {b[:width]}"))
    except BrokenPipeError:
        sys.exit()
