---
title: Text is never read aloud, and apps are told it was
area: discovery
status: new
certainty: measured
apps: 6
functions: 
counted: apps that asked macOS for it while they were recorded; that they suffer from its absence is a hypothesis
needs: nothing
duplicates: files-no-voice-to-speak
---

## Expected
macOS has 180 voices on the recording machine; `speakUtterance:` calls didFinish when the sentence has been said, `startSpeakingString:` answers YES.

## Actual
`frameworks/AVFAudio/src/AVSpeechSynthesis.m`: `speechVoices` is empty, `voiceWithLanguage:` and `voiceWithIdentifier:` are nil, and `_drain` calls didStart and didFinish at once with no sound. `external/cocotron/AppKit/NSSpeechSynthesizer.m` 145: `startSpeakingString:` answers NO. Darling's newest saved source (get_tree.sh of `claude/compat-research`, laid from base commit 7515f45f), read and not run.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `out/fixed_answers.json`, made by `fixed_answers.py`. Recordings: `farm/reference/seam-*` without the blind lists, 446 recordings.

## Reproduce
`tests/speaking-takes-time.m` (no window, no loudspeaker needed: it measures time, not sound). New: it has been compiled and run nowhere yet; an error in building it is the test's fault and no result.

## Affected
ghostex, mindmac and paperback list the voices; nethlink, parsify and telegram-a make an NSSpeechSynthesizer, parsify spoke with it. An app that reads aloud runs through its whole text in a moment, a voice menu is empty (hypothesis).

## Suggested repair
Speak through the desktop's speech-dispatcher where there is one, with its voices as the list and its end-of-message event as didFinish. Without one, `speechVoices` stays empty; didCancel would then be more honest than didFinish.

## Test result
