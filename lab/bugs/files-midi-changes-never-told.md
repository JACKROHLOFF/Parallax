---
title: An app never hears that a MIDI keyboard was plugged in or taken out
area: files
status: new
certainty: measured
apps: 66
functions:
counted: upper bound, by imports
needs: nothing
duplicates:
---

## Expected
The notify function or block of `MIDIClientCreate...` is called when devices or endpoints come and go (MIDIServices.h).

## Actual
Both are taken and dropped: `MIDIClientCreate` and `MIDIClientCreateWithBlock` don't keep them, and nothing in the framework sends a `kMIDIMsg...`.

## Evidence
- `src/frameworks/CoreMIDI/src/MIDIObjects.m:140` to `:146`
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/media-midi-changes.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers, it has run nowhere yet and must pass on macOS first to count. Whether macOS tells a client about another client in the same program is what its first run on a Mac has to show.

## Affected
Most of the 66 are Electron and Chromium apps (Web MIDI), where few people meet it. A music app has to be started again after plugging in.

## Suggested repair
Keep the block with the client; send `kMIDIMsgSetupChanged` and `ObjectAdded`/`ObjectRemoved` where objects are made and removed, and from ALSA's sequencer announcements for real devices, if the framework reads devices there (not checked).

## Test result
