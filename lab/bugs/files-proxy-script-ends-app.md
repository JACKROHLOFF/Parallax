---
title: A proxy script ends the app: the three PAC functions stop the program on purpose
area: files
status: confirmed
certainty: measured
apps: 79
functions:
counted: upper bound, by imports: apps that link one of the three
needs: nothing
duplicates:
---

## Expected
`CFNetworkExecuteProxyAutoConfigurationURL` gives a run loop source, `...Script` too, and `CFNetworkCopyProxiesForAutoConfigurationScript` runs the script (CFProxySupport.h).

## Actual
All three are `DEBUG_BREAK(); return NULL;`, and `DEBUG_BREAK()` is `__builtin_trap()`: the program ends with an illegal instruction.

## Evidence
- `src/external/cfnetwork/src/CFProxySupport.c:34` to `:47`
- `src/external/corefoundation/macros.h:8`: `#define DEBUG_BREAK() __builtin_trap()`
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/framework-proxy.c` (needs `check.h` beside it). New; its syntax is checked against Darling's headers, it has run nowhere yet and must pass on macOS first to count. Questions 2 and 3; each runs in a child, so the crash is reported and not suffered.

## Affected
Only where a script is set in the app itself (or, once the bug above is repaired, in the system): then it crashes instead of connecting. Rare, but the end of the app.

## Suggested repair
At once: return NULL and set an error, so that apps go on without a proxy. Properly: JavaScriptCore is there to run `FindProxyForURL`.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Test: `framework-proxy.c` (branch `claude/files-media-frameworks`), questions 2 and 3, each in a child, run 3 times, the same each time. Signal 4 is an illegal instruction:

```
FAIL question 2 comes back: the program was ended by signal 4
FAIL question 3 comes back: the program was ended by signal 4
```
