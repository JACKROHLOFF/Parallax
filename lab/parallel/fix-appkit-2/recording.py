#!/usr/bin/env python3
"""recording.py OUT.tsv: macOS's recorded AppKit answers with one slip put right.

In compat/calls/macos/appkit.tsv.xz the answers of NSWindow from -canBeVisibleOnAllSpaces (call 16908) to -disableScreenUpdatesUntilFlush (16998) stand one line too early: "-center" holds what -childWindows answers (an empty array),
"-colorSpace" a rectangle, "-deviceDescription" what -disableCursorRects does. The answer of call n+1 stands at n; what -canBeVisibleOnAllSpaces answers is lost, and what stands at 16999 belongs to no call of the list. 49 calls that
Darling answers rightly counted as wrong. Use: MACOS=OUT.tsv against.py ..."""
import lzma
import sys
from pathlib import Path

FIRST, LAST = 16908, 16998
source = Path(__file__).resolve().parents[2] / "compat/calls/macos/appkit.tsv.xz"
said = dict(line.split("\t", 1) for line in lzma.open(source, "rt", encoding="utf-8", errors="replace").read().splitlines() if "\t" in line)
if said.get("16989", "").startswith("<NSScreen>"):  # still the slipped recording: -deepestScreen's answer at -dataWithPDFInsideRect:
    moved = {str(n + 1): said[str(n)] for n in range(FIRST, LAST + 1) if str(n) in said}
    for n in range(FIRST, LAST + 2):
        said.pop(str(n), None)
    said |= moved
Path(sys.argv[1]).write_text("".join(f"{n}\t{said[n]}\n" for n in sorted(said, key=int)), encoding="utf-8")
