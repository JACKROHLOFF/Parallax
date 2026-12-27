---
title: The share of functions that do the same doesn't notice lost settings, undo, menu states, titles, sizes or slowness
area: discovery
status: confirmed
certainty: measured
apps: 400
functions: 
counted: apps explored on macOS in which the faults were planted
needs: nothing
duplicates:
---

## Expected
A fault that a person sees lowers the number.

## Actual
Planted into macOS's own recordings one at a time, twelve kinds of fault were noticed in fewer than 5 % of the functions that they touch, ten of them never: settings not kept (0 of 2,709), menus that don't follow (0 of 3,429), undo (0 of 688), a window half as large (0 of 1,803), pictures gone (0 of 518), 20 times slower (0 of 13,279). Lost windows, crashes and exceptions are noticed in 96 to 100 %.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `blind_spots.py`, `out/blind_spots.json`

## Reproduce
`python3 -B blind_spots.py`, about a minute. No Darling needed.

## Affected
Whoever reads 43.8 % as "does the same".

## Suggested repair
Print a second, stricter number beside it; `blind_spots.py --gate` keeps what is noticed.

## Test result
2026-12-25, **confirmed**. Build: none needed: only the tools of `claude/discovery-audit` 89400f17.

Command: `python3 -B blind_spots.py`, once, 85 s. The same picture as reported, with slightly larger counts on today's recordings: settings not kept 0 of 2,842, menus 0 of 3,751, undo 0 of 743, a window half as large 0 of 1,984, pictures 0 of 579, 20 times slower 0 of 14,620; the four controls 96 to 100 %.
