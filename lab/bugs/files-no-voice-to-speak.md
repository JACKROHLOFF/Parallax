---
title: Nothing can be read aloud: there is no voice, and speaking never begins
area: files
status: new
certainty: measured
apps: 65
functions:
counted: upper bound, by imports: apps that link AVSpeechSynthesizer or NSSpeechSynthesizer; 64 send a message that begins speaking
needs: nothing
duplicates:
---

## Expected
At least one voice exists; `startSpeakingString:` answers YES and the delegate hears of the end (Apple's pages on NSSpeechSynthesizer and AVSpeechSynthesizer).

## Actual
`+availableVoices` and `+speechVoices` are empty, `startSpeakingString:` and `startSpeakingString:toURL:` answer NO. The code says so openly; it is a gap, not a slip.

## Evidence
- `src/external/cocotron/AppKit/NSSpeechSynthesizer.m:85` and following
- `src/frameworks/AVFAudio/src/AVSpeechSynthesis.m`, `+speechVoices`
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run

Also found by `discovery-nothing-is-ever-spoken.md`: 6 of 446 recorded apps asked for it, and `speakUtterance:` tells the app at once that it began and ended, without a sound.

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/media-speech.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers, it has run nowhere yet and must pass on macOS first to count. It speaks into a file, so it makes no noise.

## Affected
"Speak" in web pages of Electron and Chromium apps, "Start Speaking" in the Edit menu, dictionaries and anki's cards.

## Suggested repair
**In work already:** branch `claude/darling-parallel-services` has `parallel/services/libdarlingservices/svc_speech.c`. What is left is to put it behind these two classes.

## Test result
