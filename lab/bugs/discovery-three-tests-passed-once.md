---
title: Three tests passed on 23 December and fail in the committed table
area: discovery
status: new
certainty: measured
apps: 
functions: 
counted: 
needs: Foundation for one, windows and Metal for two
duplicates:
---

## Expected
They pass, or are known to be wrong themselves.

## Actual
`appkit-workspace-launch-and-handlers`, `quartzcore-metal-drawable-slot-reuse` and `secure-coding-conformance` are `ok` in the table of the 95 patches and FAIL in `compat/results-x86_64.tsv`.

Since then the Mac session ran failing tests on macOS 27.3: for the last two it says MIXED, so a part of their checks fails on macOS too. The first isn't judged. `secure-coding-conformance` had also failed in two runs of 23 December with another build ("NSTimeZone does not decode with secure coding"), so it goes to and fro between builds.

## Evidence
- `mac-suite/evidence/all-95patches-cloud-x86_64.tsv`, lines 1108, 1583, 1958
- `compat/results-x86_64.tsv`, lines 1237, 1749, 2291
- `mac-suite/outdated-tests.tsv`, lines 69 and 73
- `mac-suite/evidence/guest-tests-2026-12-23/all-ca1x86.tsv`, line 1962

## Reproduce
`secure-coding-conformance` needs Foundation only: build `src/external/foundation/tests/secure-coding-conformance.m` and run it three times; write down which class fails. The other two need AppKit with windows and Metal.

## Affected
Apps that read their archives with secure coding, if NSTimeZone still fails.

## Suggested repair
For NSTimeZone: look whether `+supportsSecureCoding` and the allowed classes of its data agree. A guess.

## Test result
2026-12-25, **new**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors.

`secure-coding-conformance` alone so far: 6 runs, all `PASS: secure coding conformance`; not reproduced for this one. The other two need windows and Metal and are still open.
