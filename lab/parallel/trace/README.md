# trace: a change is asked only against what it can change

`bare/trace.h` puts a trap on the first byte of every guest function (`BARE_TRACE=PREFIX`); the first call takes it away and writes the function down. So each of macOS's 33,218 recorded calls and each of Darling's own test programs has the exact list of Darling's functions that it runs through. It costs next to nothing: the same answers, 3 seconds more for all of Foundation.

    . ../bare/env.sh
    ./full.sh                                                   # once for a tree, and after each merge: everything, with traces, about 10 minutes; makes WORK/cover
    python3 ../bare/cc.py AppKit_obj && ./impact.py             # after a change: which functions differ in machine code, the calls and tests that run through them, gained and lost
    python3 cover.py who '-[NSBox setTitle:]'                   # what runs through a function
    python3 asking.py appkit                                    # all recorded calls in 30 s instead of 104 s (those that never end wait beside the others)

First try (light test): `fix-appkit-1/03-box-measures` differs in 8 functions of 1 file; 67 calls and 9 tests were asked instead of 33,218 and 2,800: **2.5 s for the calls, 7.3 s with the tests, instead of about 11 minutes**. The whole run beside it: 27 answers differed, 23 of them named by `impact.py`; the other 4 depend on which calls ran before them in the same process and not on the change.

| File | |
|---|---|
| `objects.py` | a Mach-O object function by function, as fingerprints that don't change when something else in the file moves; which methods came or went; which data |
| `cover.py` | the store, and `Cover()` for programs: functions of a call, calls of a function, answers here and on macOS |
| `impact.py` | the choice and the comparison; `LIST=1`, `TESTS=0`, `ACCEPT=1` |
| `asking.py` | the recorded calls, in pieces that are cut at classes and always the same |

**What it can't see**, so that the whole run stays the last word: a function that only starts to run through another change, new files, the loader itself. What runs at every start, and data that several files read, ask for the whole run by themselves (`WIDE`).

**For causes**: `Cover().calls[group][number]` against `answers` and `mac` is the table that ranks functions by how often they run in wrong answers and not in right ones.

**Found on the way**: 65 recorded calls end the program when their class is asked alone, 62 of them of NSAppleEventDescriptor and NSFileWrapper: `-[NSAppleEventDescriptor attributeDescriptorForKeyword:]` and `dealloc` go through a table that only another class's use fills. `PIECE=1` shows such calls.
