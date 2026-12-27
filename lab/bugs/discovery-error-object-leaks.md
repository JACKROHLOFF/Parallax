---
title: Every NSError keeps its domain and userInfo for ever
area: discovery
status: new
certainty: measured
apps: 219
functions: 
counted: every surveyed app: Foundation makes errors itself; how much memory an app loses isn't measured
needs: parallel/bare
duplicates:
---

## Expected
An NSError that is released lets go of its domain and its userInfo.

## Actual
`corefoundation/NSError.m` copies both in `initWithDomain:code:userInfo:` and has no `dealloc`. What is in the userInfo (underlying errors, URLs, data) stays too.

## Evidence
Joined tree (`parallel/tools/combined-tree.sh`, then `lanes.sh`, of `claude/lead-integration` 0a504095), compiled and run in `parallel/bare`: Darling's own AppKit in a plain process, not in Darling and not on macOS. 0 of 100 objects in a userInfo were released; 100 of 100 with the repair. Lead by detector.
Detector: `field-never-released`, `NSError._userInfo`
Branch `claude/discovery-audit`, `lab/discovery-audit/`.

## Reproduce
The test in the patch (`nserror-releases-its-fields.m`), with and without it, in `parallel/bare` or on a Mac: every line must say `ok`.

## Affected
Programs that run long and fail often: retries, polling, file watching (hypothesis).

## Suggested repair
Branch `claude/discovery-audit`, `lab/discovery-audit/repairs-joined/01-error-releases-its-fields.patch`, for the joined tree, one cause with its test inside. **Discovery holds this one**; nobody else needs to write it. Tried in bare, not yet in Darling.

## Test result
