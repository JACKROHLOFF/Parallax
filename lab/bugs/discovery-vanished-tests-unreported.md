---
title: A test that no longer builds disappears, and the comparison of two runs says nothing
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
`alltests.py compare A B` names a test that is in A and not in B.

## Actual
It compares only names that are in both. `cycle.py` keeps the old `ok` of a test that no longer builds (read in the code, line 141).

## Evidence
- `mac-suite/tools/alltests.py`, `differences()`
- Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `tests/test_lint_tests.py` runs the real function over made-up tables
- repair: commit 0a3582d9

## Reproduce
1. Take `alltests.py` from commit 0a3582d9.
2. Two result tables `$S/all-a.tsv` and `$S/all-b.tsv` from any run; delete one `ok` line from the second.
3. `python3 mac-suite/tools/alltests.py compare a b` names the test with `gone`. The old file says nothing.
4. `alltests.py again c a b` must not stop at the missing program.

## Affected
Each "nothing lost" that rests on `compare`, `factory/regress.sh` among them.

## Suggested repair
Commit 0a3582d9. Still open: `cycle.py`.

## Test result
2026-12-25, **confirmed**. Build: Darling c84a55145e with the 162 patches of unfinished/rebase-c84a55145e and factory/source 01 to 12, built by runtime/lab.sh (x86_64, command line half: no windows, Swift or WebKit); cloud container, 4 processors. The real `mactest_run.py` and `alltests.py` ran in it, with a stand-in for the desktop and the sandbox (no screen).

Two real runs of 41 and 10 tests, then a binary was deleted. `compare a b` with the base branch's file: 0 and 0 differences. With commit 0a3582d9 it names the three that had passed and were gone. `again c a b` runs those that still exist and doesn't stop at the missing one; the old one runs none. **The repair works.**

One thing to put right in it: tests that failed in A and are gone in B are listed under "only in B they pass".
