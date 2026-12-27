---
title: An ordered set made from a list in which something comes twice gives wrong places or crashes
area: runtime
status: confirmed
certainty: measured
apps:
functions:
counted: nobody counted
needs: nothing
duplicates:
---

## Expected
`[NSOrderedSet orderedSetWithArray:]` keeps each object once, and `indexOfObject:` gives its place in the set.

## Actual
The place in the list is kept instead. After an earlier double it points behind the end: a wrong index, or the program crashes.

## Evidence
`src/external/corefoundation/NSOrderedSet.m`, `+__new:::` of `__NSOrderedSetI`: `uniqueIndexes[bucket] = idx + 1`. Darling's authors have `uniqueCount + 1` in their source of 25 December.

## Reproduce
`parallel/system/patches/10-ordered-set-from-list-with-doubles.patch` brings the test `orderedset-from-list-with-doubles.m`: 3,000 random lists.

## Affected
Hypothesis: whoever removes doubles from a list this way, which is a common use. No app was looked at.

## Suggested repair
The same patch, one line. Not in the recipe of the one build.

## Test result
2026-12-26, **confirmed**. Real Darling, x86_64, no windows. Crashes on the joined tree + 07 + 08 and on the one build, version 2 (one run each); passes with the patch.
