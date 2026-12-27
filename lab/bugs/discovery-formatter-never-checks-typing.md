---
title: A field's formatter is never asked whether what is typed is allowed
area: discovery
status: new
certainty: measured
apps: 4
functions: 
counted: apps in which macOS made the call
needs: windows
duplicates:
---

## Expected
NSCell/NSTextField ask `isPartialStringValid:proposedSelectedRange:originalString:originalSelectedRange:errorDescription:` with each key, and take back what is refused.

## Actual
NSFormatter has the method (`external/foundation/src/NSFormatter.m:53`), AppKit never calls it: Darling's newest saved source (get_tree.sh of `claude/compat-research`, laid from base commit 7515f45f), read and not run.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `out/waits.json`, made by `waits.py`. Recordings: `farm/reference/seam-*` without the blind lists, 446 recordings. Key `calls`.

## Reproduce
A field with an NSFormatter subclass that refuses letters; type `a1`. macOS keeps `1` and tells `control:didFailToValidatePartialString:errorDescription:`.

## Affected
aegisub, paperback, shifty, visualboyadvance-m. Letters would get into fields for numbers, times and shortcuts (hypothesis).

## Suggested repair
In the field editor's change, before the text is taken.

## Test result
