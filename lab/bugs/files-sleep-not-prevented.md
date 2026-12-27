---
title: No app can keep the computer or the screen awake
area: files
status: confirmed
certainty: measured
apps: 111
functions:
counted: upper bound, by imports: 94 link an IOPMAssertionCreate function, 33 send beginActivityWithOptions:reason:, together 111
needs: nothing
duplicates:
---

**Withdrawn as filed, 25 December 2026.** `iokitd` does keep the computer awake; the tester's build lacked it. What is left: `beginActivityWithOptions:reason:` holds nothing (read only). See `consolidation/files.md`.


## Expected
`IOPMAssertionCreateWithName` succeeds and the display or computer stays awake until the assertion is released (IOPMLib.h); an `NSProcessInfo` activity with `NSActivityIdleDisplaySleepDisabled` does the same.

## Actual
The call asks a program at the name `com.apple.PowerManagement.control`. Nothing in Darling offers that name, so it fails with `kIOReturnInternalError`. `beginActivityWithOptions:reason:` gives back a token and does nothing else.

## Evidence
- `src/external/IOKitUser/pwr_mgt.subproj/IOPMLibPrivate.c`, `_pm_connect`; `IOPMAssertions.c`, `IOPMAssertionCreateWithProperties` (`pm_connect_init` fails first)
- no plist, launchd job or server in the source names `com.apple.PowerManagement.control` (grep over all of `src`, without `configd`, whose folder could not be fetched here)
- `src/external/foundation/src/NSProcessInfo.m:518`
- AppKit's Wayland part already knows how to hold the screen awake: `src/external/cocotron/AppKit/Wayland.backend/WaylandWindow.m:1393` (`zwp_idle_inhibitor_v1`)
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/framework-sleep.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers, it has run nowhere yet and must pass on macOS first to count.

## Affected
The screen goes dark during a film, a call, a presentation or a long export, and apps that exist to prevent it (keep-awake switches) do nothing (hypothesis: what each app does with the refusal is not known). Among them vlc, obs, anydesk, bettertouchtool, aldente and the Electron apps.

## Suggested repair
A small server at that name which keeps the list of assertions and asks the desktop: `org.freedesktop.ScreenSaver.Inhibit` or logind's `Inhibit` for the computer. Then `NSProcessInfo`'s activities can take an assertion.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Test: `framework-sleep.m` (branch `claude/files-media-frameworks`), built and run 3 times, the same each time. 0xe00002c9 is kIOReturnInternalError, as the report says:

```
FAIL the display is kept awake: status 0xe00002c9, number 0, expected 0 and one
FAIL and it is listed: 0, expected 1
FAIL an NSProcessInfo activity keeps it awake too: 0 held, expected more than 0
FAILED 3
exit 1
```
