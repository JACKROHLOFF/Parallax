---
title: The border recordings hold no call of a C function, in any list
area: discovery
status: new
certainty: measured
apps: 446
functions: 
counted: recordings
needs: the Mac
duplicates:
---

## Expected
`seam/` writes down C functions too (`f` lines); it was built for that.

## Actual
In the 446 open recordings there are messages and calls into the app, and not one `f` or `w` line. `seam.m` says nothing when the file that SEAM_FUNCTIONS names can't be read.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `health.py`, the line `border_c`; `findings/gates.json`, coverage-1

## Reproduce
`python3 -B health.py`. No Darling needed. The cause (that `functions.tsv` isn't beside `mac_look.py` on the Mac) is a hypothesis: `ls` there settles it.

## Affected
Everything that is learned from the recordings is blind for CoreGraphics, CoreText, Security, IOKit and the rest of C.

## Suggested repair
Look for the file on the Mac; let `seam.m` end loudly and `reference.py` refuse a recording without `f` lines. More lists are being recorded without them now.

## Test result
