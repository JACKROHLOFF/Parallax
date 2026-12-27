---
title: A setting just stored isn't seen under the app's own name until up to 30 seconds later
area: discovery
status: new
certainty: measured
apps: 
functions: 
counted: not counted; it also blinded our own recorder for every app
needs: parallel/bare
duplicates:
---

## Expected
`persistentDomainForName:` with the app's identifier shows what `setObject:forKey:` has just stored. macOS's recordings show it at once, in 168 apps.

## Actual
It shows the state of the last synchronize. The app's domain has one file and two names, "the current application" and the identifier, and `_CFPreferencesStandardDomain` (`corefoundation/CFPreferences.c`) caches each apart. The value itself isn't lost: `objectForKey:` has it, and so does the next start.

## Evidence
Joined tree, run in `parallel/bare`, not in Darling. It explains why `smoke` of 25 December shows no stored setting for MacPass where macOS shows 19.
Branch `claude/discovery-audit`, `lab/discovery-audit/repairs-joined/`.

## Reproduce
The test in the patch (`cfprefs-own-domain-by-name.m`), with and without it, in `parallel/bare` or on a Mac: every line must say `ok`.

## Affected
Apps that export, compare or reset their settings as a whole (hypothesis). **Every number about settings that was taken with the old recorder.**

## Suggested repair
Branch `claude/discovery-audit`, `lab/discovery-audit/repairs-joined/02-own-settings-seen-by-name.patch`, for the joined tree, one cause with its test inside. **Discovery holds this one**; nobody else needs to write it. Tried in bare, not yet in Darling.

## Test result
