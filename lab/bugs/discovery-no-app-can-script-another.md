---
title: ScriptingBridge never finds an app to talk to
area: discovery
status: new
certainty: measured
apps: 6
functions: 
counted: apps that asked macOS for it while they were recorded; that they suffer from its absence is a hypothesis
needs: AppKit without a visible window
duplicates:
---

## Expected
`+[SBApplication applicationWithBundleIdentifier:]` gives an object for an installed app and nil for one that isn't there.

## Actual
Every way of making an SBApplication in `frameworks/ScriptingBridge/src/SBApplication.m` returns nil, for apps that are there as well. NSAppleScript has a real implementation next to it; only this road is closed. Darling's newest saved source (get_tree.sh of `claude/compat-research`, laid from base commit 7515f45f), read and not run.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `out/fixed_answers.json`, made by `fixed_answers.py`. Recordings: `farm/reference/seam-*` without the blind lists, 446 recordings. macOS gave an object for Music, Finder, Terminal, Safari and Shortcuts Events, nil for Spotify and others that weren't installed.

## Reproduce
`tests/scripting-finds-an-app.m` (AppKit without a visible window; skips where no Finder is registered). New: it has been compiled and run nowhere yet; an error in building it is the test's fault and no result.

## Affected
music-presence, volume-control and lyricsx (which song is playing), cd-to (the folder open in the Finder), vicinae (shortcuts), get-iplayer-automator (Safari's tabs). They read nil as "that app isn't installed", so nothing is reported.

## Suggested repair
First the object itself for an installed app, with isRunning and activate. Then the properties, built from the app's sdef and sent as Apple events over the road NSAppleScript already uses. For music players a bridge to MPRIS would give these apps something to talk to; that is a decision of its own.

## Test result
