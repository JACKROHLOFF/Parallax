---
title: A test that only prints SKIP is counted as passed
area: discovery
status: confirmed
certainty: measured
apps: 
functions: 
counted: 
needs: tests runner
duplicates:
---

## Expected
A test that didn't run its checks is reported as SKIP.

## Actual
`mac-suite/suite/mactest_run.py` looks at the exit code alone: 0 is `ok`, and 77, the other way to say skipped, is FAIL. 28 of the 1,840 passes of the last full table that kept the messages only said SKIP.

## Evidence
- `mac-suite/evidence/all-95patches-cloud-x86_64.tsv`: `awk -F'\t' '$2=="ok" && $5 ~ /^SKIP/' FILE | wc -l` prints 28
- repair: `claude/discovery-audit`, commit 0a3582d9

## Reproduce
Needs a Darling with the test runner; no Swift, ARM or app.

1. Take `mac-suite/suite/mactest_run.py` from commit 0a3582d9 into the lab's `suite/`.
2. Three small C programs in `tests/`: one prints `SKIP: nothing here` and returns 0; one returns 77; one prints `SKIP: a part`, then `PASS`, and returns 0.
3. Run them with `suite/mactest.sh`.
4. Right: SKIP, SKIP, ok. With the old file: ok, FAIL, ok.
5. If the Foundation tests build: `nsfilemanager-copypath-handler`, run as root, prints a SKIP line; it is `ok` if it prints anything else too.

## Affected
Everybody who reads the totals. Among the 28 are fullscreen, window state, scale, stale configure and pointer lock under Wayland.

## Suggested repair
Commit 0a3582d9, written, never run. `compat/regressions.py` will call these 28 `lost pass` once.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors. The real `mactest_run.py` and `alltests.py` ran in it, with a stand-in for the desktop and the sandbox (no screen).

The four programs of the steps above, three runs with each file; the same each time:

| program | base branch | commit 0a3582d9 |
|---|---|---|
| prints only SKIP, ends with 0 | ok | SKIP |
| ends with 77 | FAIL | SKIP |
| prints SKIP, then PASS | ok | ok |
| `nsfilemanager-copypath-handler` as root: only SKIP | ok | SKIP |

So the bug is real and **the repair works**. Two more of Darling's tests came out as SKIP in the same way: `appkit-quickdraw-view` (only SKIP) and `cfcopyusername-count` (77). The other 25 that only said SKIP need windows and don't start here.
