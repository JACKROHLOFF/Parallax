---
title: Apps that listen through AVAudioEngine hear nothing: the microphone's node and taps are empty
area: lead
status: new
certainty: measured
apps: 8
functions:
counted: upper bound, surveyed apps that name installTapOnBus; the gap itself is read in the source
needs: nothing
duplicates:
---

## Expected
`-[AVAudioEngine inputNode]` gives the microphone, and the block of `installTapOnBus:bufferSize:format:block:` is called with its sound.

## Actual
`AVAudioInputNode` has no method of its own; every call on it only logs "Stub called". `installTapOnBus:bufferSize:format:block:` and its newer form with an error do the same on every node, so the block is never called. The app isn't told: it believes that it listens.

## Evidence
- `src/frameworks/AVFAudio/src/AVAudioInputNode.m` (35 lines) in the source of 25 December, 17:33 UTC
- `factory/objc/written/AVFAudio.tar.xz`: `src/AVAudioNode+AVFAudio.m`, lines 56 to 64
- `compat/demand/needs-2026-12-24.tar.xz`: 8 of the surveyed apps name `installTapOnBus`
- `farm/reference/seam-*/`: yap-app installs a tap on macOS while it is explored

## Reproduce
`tests/audio-tap-is-called.m` beside this file: the engine renders offline with a tap on its mixer. No microphone, window, Swift or app. New; not run anywhere yet, and it has to pass on macOS first to count. For the microphone itself: Darling with a sound source.

## Affected
Voice input and calls: google-gemini, grok-bot, claude, whatsapp, diri, textream, vcamapp, bettertouchtool; yap-app on macOS. The Electron and Chromium apps among them may record another way for most things (not checked).

## Suggested repair
Taps first: they need only the engine that is there. Then an input node on the Audio Queue or the HAL's input, if Darling's CoreAudio has one (not checked).

## Test result
