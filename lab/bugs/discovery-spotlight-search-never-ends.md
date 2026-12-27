---
title: A Spotlight search never starts, and the app waits for its end for ever
area: discovery
status: confirmed
certainty: measured
apps: 1
functions: 
counted: apps that asked macOS for it while they were recorded; that they suffer from its absence is a hypothesis
needs: nothing
duplicates: files-spotlight-query-never-begins
---

## Expected
`-[NSMetadataQuery startQuery]` answers YES; NSMetadataQueryDidFinishGathering comes, also when nothing was found; `results` is a list.

## Actual
`external/foundation/src/NSMetadata.m` 167 to 220: startQuery logs STUB and answers NO, results is nil, and nothing in the source posts the notification. The C functions beside it (`frameworks/CoreServices/src/Metadata/MDQuery.c`) do run to their end. Darling's newest saved source (get_tree.sh of `claude/compat-research`, laid from base commit 7515f45f), read and not run.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `out/fixed_answers.json`, made by `fixed_answers.py`. Recordings: `farm/reference/seam-*` without the blind lists, 446 recordings. The notification: `out/waits.json`, made by `waits.py`.

## Reproduce
`tests/metadata-query-finishes.m` (Foundation alone). New: it has been compiled and run nowhere yet; an error in building it is the test's fault and no result.

## Affected
unclutter (looks for the App Store's apps) in the recordings. Few of the recorded apps got as far as a search, so 1 says little; every app with a search over the disk or iCloud files uses this class (hypothesis).

## Suggested repair
Build the class on MDQuery, which finishes with an empty list already: then no app is left waiting. Real results from the desktop's index (localsearch, Baloo) or a walk through the home folder can follow.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

Test: `tests/metadata-query-finishes.m`, built without a change and run 3 times, the same each time:

```
FAIL startQuery: 0
FAIL finished: 0
FAIL results: nil
exit 1
```

The same bug as `files-spotlight-query-never-begins`.
