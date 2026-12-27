---
title: A search with NSMetadataQuery never begins and never ends
area: files
status: confirmed
certainty: measured
apps: 10
functions:
counted: upper bound, by imports
needs: nothing
duplicates:
---

## Expected
`startQuery` answers YES and `NSMetadataQueryDidFinishGatheringNotification` comes, also when nothing is found (Apple's page on NSMetadataQuery).

## Actual
Every method of the class is a stub: the predicate isn't kept, `startQuery` answers NO and no notification comes. `MDQuery`, its sister in C, does it better: it runs, finds nothing and says that it is over.

## Evidence
- `src/external/foundation/src/NSMetadata.m:83` to `:250`; compare `src/frameworks/CoreServices/src/Metadata/MDQuery.c:190`
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)
- Read in the source: Darling `c84a55145e` with the 162 patches, `unfinished/in-work/merged.tar.xz` and `factory/source` of 25 December, 17:33 UTC. Not seen in a run

Also found by `discovery-spotlight-search-never-ends.md`: 1 of 446 recorded apps used it, and no code posts the notice that the search ended.

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/files-search.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers, it has run nowhere yet and must pass on macOS first to count.

## Affected
bettertouchtool, claude, clop, cmux, coteditor, gimp, gramps, hammerspoon, inkscape: a list of apps or files that waits for ever (hypothesis). Watching iCloud folders goes through it too.

## Suggested repair
First the honest empty answer: keep the settings, answer YES, post the start and the end from the next turn of the run loop. Then searches by name through a walk of the scopes, or the desktop's index.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Test: `files-search.m` (branch `claude/files-media-frameworks`), built and run 3 times, the same each time. `MDQuery` in C runs, so the test itself works:

```
FAIL the question is kept: nil
FAIL and where to look: 0
FAIL a search begins: NO
FAIL its end is told: not in 12 s
ok nothing found
ok an MDQuery is made
ok and runs
FAILED 4
exit 1
```
