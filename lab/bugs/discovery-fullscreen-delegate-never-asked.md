---
title: A window's delegate isn't asked for the size and the options of its full screen
area: discovery
status: new
certainty: measured
apps: 21
functions: 
counted: apps in which macOS made the call
needs: windows
duplicates:
---

## Expected
`window:willUseFullScreenContentSize:` and `window:willUseFullScreenPresentationOptions:` are called on the way.

## Actual
No source names either: Darling's newest saved source (get_tree.sh of `claude/compat-research`, laid from base commit 7515f45f), read and not run. macOS called them in 21 recorded apps.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `out/waits.json`, made by `waits.py`. Recordings: `farm/reference/seam-*` without the blind lists, 446 recordings. Key `calls`; `out/gates.json` too.

## Reproduce
A delegate that logs both, then toggleFullScreen:.

## Affected
blobby-volley2, devilutionx, dosbox-staging-app, electron-fiddle, fs-uae-emulator, icon-shelf, jasper-app, kyokan-bob, luanti, marathon-2, marathon-infinity, nota, openmtp, pile, plezy, telegram-a, twake, vamiga, wordpresscom, xemu, yandex-music-unofficial

## Suggested repair
Ask both in toggleFullScreen: and use the answers.

## Test result
