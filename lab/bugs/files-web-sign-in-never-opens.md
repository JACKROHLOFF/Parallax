---
title: Signing in through a web page never begins (ASWebAuthenticationSession)
area: files
status: new
certainty: measured
apps: 12
functions:
counted: upper bound, by imports: apps that link the class
needs: a session with windows
duplicates:
---

## Expected
`start` answers YES and opens the page in the browser or a sheet; the handler gets the address the site leads back to, or an error when the person calls it off (Apple's page on ASWebAuthenticationSession).

## Actual
`canStart` and `start` always answer NO, and the handler is thrown away when the session is made.

## Evidence
- `factory/objc/written/AuthenticationServices.tar.xz`, `src/ASWebAuthenticationSession.m`: `canStart`, `start`, both `init` methods
- Darling's own `src/frameworks/AuthenticationServices/src/ASWebAuthenticationSession.m` holds no more than the class
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/framework-web-sign-in.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers, it has run nowhere yet and must pass on macOS first to count.

## Affected
"Sign in with the browser" in claude, slack, cmux, kiro, antigravity-ide, tinycast, microsoft-edge and anydesk (hypothesis: some fall back on opening the page themselves, which works).

## Suggested repair
Keep the handler. On `start`, open the address in the Linux browser, take the scheme `callbackURLScheme` for this app for as long as the session lasts (the way a link with an app's own scheme reaches it already), and give the address that comes back to the handler. `cancel` tells it `ASWebAuthenticationSessionErrorCodeCanceledLogin` (1). An https callback can't be caught this way and should fail with an error.

## Test result
