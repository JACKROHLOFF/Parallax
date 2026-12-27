---
title: CFNetworkCopyProxiesForURL says "no proxy" whatever the settings are
area: files
status: confirmed
certainty: measured
apps: 66
functions:
counted: upper bound, by imports
needs: nothing
duplicates:
---

## Expected
Given settings with an HTTP proxy, the list names that proxy; an address among the exceptions goes straight (CFProxySupport.h).

## Actual
Neither argument is looked at: the answer is always one entry `kCFProxyTypeNone`. `CFNetworkCopySystemProxySettings` always gives an empty dictionary, because nothing sets its source.

## Evidence
- `src/external/cfnetwork/src/CFProxySupport.c:20` and `:24`; `_CFNetworkSetCopySystemProxySettingsCallback` is called nowhere in the source
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/framework-proxy.c` (needs `check.h` beside it). New; its syntax is checked against Darling's headers, it has run nowhere yet and must pass on macOS first to count.

## Affected
Behind a company's or school's proxy, apps that ask this way can't reach the network. At home nothing changes.

## Suggested repair
Evaluate the dictionary: `HTTPEnable`, `HTTPSEnable`, `SOCKSEnable` with their hosts and ports, `ExceptionsList`, `ExcludeSimpleHostnames`. Then fill the system settings from the desktop's (`org.freedesktop.portal.ProxyResolver`, or `http_proxy`).

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Test: `framework-proxy.c` (branch `claude/files-media-frameworks`), question 1, built and run 3 times, the same each time:

```
FAIL an address through the proxy: type kCFProxyTypeNone, host nothing
ok an exception goes straight
```
