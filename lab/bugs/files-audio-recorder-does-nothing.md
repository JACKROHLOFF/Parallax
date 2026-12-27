---
title: AVAudioRecorder records nothing and doesn't know its own file
area: files
status: new
certainty: measured
apps: 2
functions:
counted: upper bound, by imports
needs: nothing for the test; a microphone for recording
duplicates:
---

## Expected
The recorder keeps `url` and `settings`, `record` answers YES and writes the file, `stop` tells the delegate (Apple's page on AVAudioRecorder).

## Actual
`initWithURL:settings:error:` gives an object back and sets an error at the same time, `url` and `settings` stay nil, `record` answers NO.

## Evidence
- `factory/objc/written/AVFAudio.tar.xz`, `src/AVAudioRecorder.m:61` to `:80`; Darling's own file has 35 lines
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/media-export.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers, it has run nowhere yet and must pass on macOS first to count. Its last part.

## Affected
anki (recording your own voice for a card), whatsapp (voice messages).

## Suggested repair
An `AudioQueue` input into an `ExtAudioFile`. Shares its cause with `lead-microphone-through-audio-engine`: the ways in for sound are the least built part of audio.

## Test result
