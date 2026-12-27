# Eight patches in a Darling that was built and started

Darling `375a89756` of 27 December 2026 with darling-xnu `607cfe513`, darling-cocotron `ba30c3cdb` and darling-foundation `a544423e6`, built for x86_64 and i386. One unchanged build, one with each patch alone, and one with all of them. The compared libraries (`evidence/darling/libraries.sha256`) differ from the unchanged build only where the patch touches them.

| | Patch | without it | with it alone | with all |
|---|---|---|---|---|
| 1 | [signal-thread-port](../patches/signal-thread-port/README.md), x86_64 and i386 | fails 5 of 5 | passes 5 of 5 | passes 5 of 5 |
| 2 | [**thread-exit**](../patches/thread-exit/README.md), x86_64 | fails 5 of 5 | **crashes in 3 of 40** | **crashes in 5 of 40** |
| 2 | **thread-exit**, i386 | fails 5 of 5 | **fails 5 of 5, and does harm** | **the same** |
| 3 | [sysv-shared-memory](../patches/sysv-shared-memory/README.md), x86_64 and i386 | fails 5 of 5 | passes 5 of 5 | passes 5 of 5 |
| 4 | [document-init](../patches/document-init/README.md), x86_64 | fails 5 of 5 | passes 5 of 5 | passes 5 of 5 |
| 5 | [menu-during-action](../patches/menu-during-action/README.md), x86_64 | fails 5 of 5 | passes 5 of 5 | passes 5 of 5 |
| 6 | [script-first-line](../patches/script-first-line/README.md), a test on Linux, one run | 5 of 8 new cases fail | passes | not run |
| 7 | [versioned-model](../patches/versioned-model/README.md), x86_64 | fails 5 of 5 | passes 5 of 5 | passes 5 of 5 |
| 9 | [unreadable-pattern](../patches/unreadable-pattern/README.md), x86_64 | fails 5 of 5 | passes 5 of 5 | passes 5 of 5 |

`python3 research/whole-darling/verify/check.py` compares these numbers with the recorded runs.

**Darling's own kernel tests:** 147 programs, three runs each, in the unchanged build and in the one with all patches. 144 end the same way in every run. The other three failed once each. One of them, `fork-stress`, was repeated 60 times in five builds at once: it fails in 10 runs of the unchanged build, and in 12, 9, 7 and 10 with number 1, 2, 3 and all. That is a fault of Darling under load, not of a patch. `posix-spawn-binpref` and `first-wait-during-fork` failed only in the unchanged build.

## On macOS

macOS 27.3 (26C62). The tests of 1 to 5, 7 and 9 pass 5 of 5 times on arm64 and as x86-64 under Rosetta, and the four first lines of number 6 are read as expected (`evidence/macos-27.3.txt`).

Of 20 other patches in this folder, 12 passed there at first (one run, arm64) and 8 didn't (`evidence/macos-other-20`). Each of the 8 was then looked into on the same Mac:

- **In 6 the test was wrong and the repair right.** The tests were corrected.
- **In `text-storage-answers`** a line of Darling's own test is wrong about macOS, which the patch doesn't touch. The patch now has a test of its own.
- **In `table-keys-after-edit` a part of the repair was wrong**, what Escape does. It was taken out. One check of its test still fails on macOS.

The corrected tests, all but the last, pass 5 of 5 times on arm64 and as x86-64 under Rosetta (`evidence/macos-corrected/results.tsv`). The page of each patch says what was found.

## Limits

One virtual machine and one Mac. No arm64 build of Darling. Numbers 4, 5, 7 and 9 weren't tried on i386. AppKit, Core Data and Foundation weren't tested more widely, so a side effect there would not have been seen.

## To repeat it

`verify/build-variants.sh`, then `run-tests.sh` and `regression.sh`; each names what it needs at its head. Number 7 also needs `Model.momd` in the work folder, made on a Mac with `xcrun momc` from Darling's `tests/coredata-compiled-model`. `verify/mac.sh` is for a Mac. After the runs, only the way in which the scripts find the patches was changed, for this folder; they were not run again since.
