---
title: The computer's own sound can't be recorded, and no app can join sound devices
area: files
status: new
certainty: measured
apps: 53
functions:
counted: upper bound, by imports: 53 link AudioHardwareCreateAggregateDevice, 51 of them AudioHardwareCreateProcessTap too
needs: a speaker
duplicates:
---

## Expected
`AudioHardwareCreateAggregateDevice` makes a device of several others; with a tap (`AudioHardwareCreateProcessTap`, macOS 14.2) in it, an app hears what others play (AudioHardware.h, AudioHardwareTapping.h).

## Actual
The first returns `unimpErr` with device 0, the second `kAudioHardwareUnsupportedOperationError`. Both say so honestly.

## Evidence
- `src/CoreAudio/CoreAudio/AudioHardware.cpp:467`
- `src/CoreAudio/CoreAudio/AudioHardwareTapping.m:27`
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/media-aggregate-device.c` (needs `check.h` beside it). New; its syntax is checked against Darling's headers, it has run nowhere yet and must pass on macOS first to count. Without a speaker it ends with 77, which is no pass. The tap has no test, because macOS asks the person first.

## Affected
"Share sound" when sharing a screen in slack, claude and the browsers, recorders of meetings, betterdisplay's volume (hypothesis: read from what the calls are for, not seen).

## Suggested repair
PulseAudio and PipeWire have the sound of each output as a source of its own (its monitor). A tap of everything can be a recording stream on it, and an aggregate device with only that tap in it, which is how the calls are used together, needs no real joining of devices.

## Test result
