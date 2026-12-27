---
title: Apps end or wait before their first window
area: lead
status: new
certainty: measured
apps: 
functions: all
counted: no recording can count it; it comes before every function
needs: windows, apps
duplicates:
---

## Expected
The app shows its first window, as macOS's recordings of the same apps do.

## Actual
In the saved runs 14 of 58 apps end and 10 stay without a window on ARM (`arm-1`); 9 and 9 of 64 on Intel (`c84a-4`). In the newest account 14 of 132 recorded apps end while they start.
Several causes, not one. Two are known by name: a deadlock below `-[NSWindow orderWindow:relativeTo:]` in four Tauri apps, for which today's source holds a repair (`_layoutAndRequestDisplay` in `NSWindow.m`), and Swift names that are missing in generated frameworks (`compat/asked/names-that-end-apps.txt`: Cadran, Willow Voice, WWDC, OnexRayse).

## Evidence
- `farm/results/arm-1.tar.xz`, `c84a-4.tar.xz`
- branch `claude/research-runtime`, `runtime/farm/HEALTH.md` (causes by stack)
- `TO_THE_MAC.md`, 25 December, 16:40 UTC (14 of 132)

## Reproduce
`farm/farm.py run TAG PARTS orcasheets spectra-app textus tine` with today's source: do four windows show? Needs windows and the apps.

## Affected
Every function of the app. Named: orcasheets, spectra-app, textus, tine, cadran, willow-voice, wwdc, onexrayse.

## Suggested repair
First see whether the Tauri repair works. Then group the rest by the thread that everything waits for, not by the top of the stack.

## Test result
