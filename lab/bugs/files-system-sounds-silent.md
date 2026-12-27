---
title: System sounds are never played, and the number of a sound is left unset
area: files
status: new
certainty: measured
apps: 10
functions:
counted: upper bound, by imports: apps that link one of AudioServices' play or create functions
needs: sound for hearing it; the test needs none
duplicates:
---

## Expected
`AudioServicesCreateSystemSoundID` gives each sound file a number and refuses a missing file; the completion comes when the sound has ended (AudioServices.h).

## Actual
Create says success (0) and never writes the number, so the app goes on with whatever was in its variable. Play only prints a line. The completion runs at once.

## Evidence
- `src/CoreAudio/AudioToolbox/AudioServices.cpp:29`, `:49`, `:55`
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/media-system-sound.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers, it has run nowhere yet and must pass on macOS first to count.

## Affected
1password, coteditor, iterm2, keka, kitty, raycast, textmate, vorssaint, whatsapp: clicks, bells, "done" sounds.

## Suggested repair
`NSSound` plays files through the Audio Toolbox already (`src/external/cocotron/AppKit/NSSound.m`): the same with a table of numbers.

## Test result
