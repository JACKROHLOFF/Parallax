---
title: Text views are never asked which marks an input method may set
area: discovery
status: new
certainty: measured
apps: 65
functions: 
counted: apps in which macOS made the call
needs: windows
duplicates:
---

## Expected
macOS asks `validAttributesForMarkedText` when a view takes the keyboard.

## Actual
Darling's own text view has it, and nothing calls it: Darling's newest saved source (get_tree.sh of `claude/compat-research`, laid from base commit 7515f45f), read and not run. macOS called it in 65 recorded apps, 56 of them at the start.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `out/waits.json`, made by `waits.py`. Recordings: `farm/reference/seam-*` without the blind lists, 446 recordings. Key `calls`; `out/gates.json`.

## Reproduce
Composing Japanese in an app with a text view of its own.

## Affected
Every app with its own text input (Chromium, Qt, SDL, wx). Whether anybody notices is open: Darling can go on without the answer, so this is low in order in spite of its reach.

## Suggested repair
Ask in NSTextInputContext activate and pass on only those marks.

## Test result
