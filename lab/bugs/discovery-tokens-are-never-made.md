---
title: Fields for tags and tokens show plain text
area: discovery
status: new
certainty: measured
apps: 5
functions: 
counted: apps with a token field while they were recorded; meta's delegate was asked
needs: AppKit without a visible window
duplicates:
---

## Expected
NSTokenField turns the text into tokens and asks its delegate for each one's name, look, completions and object (`tokenField:displayStringForRepresentedObject:`, `tokenField:styleForRepresentedObject:`, `tokenField:editingStringForRepresentedObject:`, `tokenField:representedObjectForEditingString:`).

## Actual
None of the field delegate's methods is sent anywhere: `external/cocotron/AppKit/NSTokenField.m` keeps settings only, and NSTokenFieldCell.m joins the display strings when stringValue is read. It asks the cell's delegate (`tokenFieldCell:...`), which the field doesn't answer. No code splits typed text at the tokenizing characters or draws a token. Darling's newest saved source (get_tree.sh of `claude/compat-research`, laid from base commit 7515f45f), read and not run.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `out/waits.json`, made by `waits.py`. Recordings: `farm/reference/seam-*` without the blind lists, 500 recordings with lists 16 and 17.

## Reproduce
`tests/token-field-asks-its-delegate.m` (AppKit without a visible window). For the eye: a window with the field, type `one,two`: macOS shows two rounded tokens. New: it has been compiled and run nowhere yet; an error in building it is the test's fault and no result.

## Affected
meta (macOS asked its delegate for all four; its rename patterns are tokens), macpass (tags of a password), runtimeviewer (filter), sequel-ace, clicker-for-netflix. In meta the pattern can't be read, since its tokens are objects without text of their own (hypothesis).

## Suggested repair
The field answers its cell's `tokenFieldCell:` questions by asking its own delegate, as on macOS (recorded in meta). Then an array as objectValue drawn as rounded attachments, and splitting while typing.

## Test result
