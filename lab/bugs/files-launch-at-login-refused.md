---
title: "Open at login" can't be switched on: every app that asks is refused
area: files
status: new
certainty: measured
apps: 83
functions:
counted: upper bound, by imports: apps that link SMAppService; 79 of them send mainAppService
needs: an app bundle (the test makes one); a test Mac folder, because it changes login items
duplicates:
---

## Expected
`[SMAppService mainAppService]` registers the app itself to be opened at login, and `status` is then enabled (Apple's page on SMAppService, macOS 13).

## Actual
`registerAndReturnError:` always answers NO for the main app ("Darling has no login session to launch the main app at"), and `status` always says not registered. Login items inside an app, agents and daemons are handed to launchd, so only the common case is missing.

## Evidence
- `src/frameworks/ServiceManagement/SMAppService.m`: `_jobWithError:`, `status` and `unregisterAndReturnError:`, case `SMAppServiceKindMainApp`
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send): 83 link the class, 79 send `mainAppService`
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/framework-login-item.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers, it has run nowhere yet and must pass on macOS first to count. Start it with the word `really`.

## Affected
The switch "Launch at login" of menu bar apps goes back off or shows an error (hypothesis: no app was watched doing it). Among the 79: aldente, betterdisplay, bettershot, bettertouchtool, bitwarden, 1password.

## Suggested repair
Write a file for the desktop's autostart folder (freedesktop.org's Autostart specification: `~/.config/autostart/ID.desktop`) that starts the app through Darling, and read `status` from its presence. The user's own folder lies outside of Darling's, so it has to go through a helper on the Linux side.

## Test result
