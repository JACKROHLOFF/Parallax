# Discovery audit: which numbers can be trusted, and finding faults without being asked

Made on 25 December 2026 on `5413fcdb` (branch `claude/clever-clarke-vs4j2n`), in a folder of its own. On this branch four existing tools are repaired too (see Repairs); nothing else outside this folder is changed. Everything here was measured **without a Darling lab** (its two download hosts were blocked), from what is committed. So it says what the instruments can and can't notice; it says nothing new about how well Darling runs today. The blind lists 4, 8 and 12 were not opened, and `common.py` keeps every tool here out of them.

**State at the consolidation of 25 December 2026: `CONSOLIDATION.md`.** Where this page says something else (a repair that needs a run, what no Mac has checked), that page counts.

## Use it

```sh
python3 -B discover.py                    # about a minute, no lab, no Mac: asks everything and writes out/queue.json and out/queue.md
python3 -B discover.py next 10            # the first ten open items, as JSON
LAB=... python3 -B discover.py lab TAG OLD   # after a run of farm.py with the explorer; ends with 1 if a function of a real app was lost
python3 -B health.py --allow NAME,...     # are the instruments themselves in order? Before any number is written down
for t in tests/test_*.py; do python3 -B -m unittest $t & done; wait
```

Exit codes: 0 fine, 1 something got worse or an instrument is broken, 2 the question couldn't be asked (a tool failed, or the run holds no function).

| Tool | Question | Needs |
|---|---|---|
| `discover.py` | What should be done next? One list with lasting ids, new / known / gone | nothing |
| `health.py` | Do recorder, recordings, baselines and comparison still work? | nothing |
| `ratchet.py` | Which function of a real app was lost or gained between two Darlings, luck told apart; the one number with its interval | two runs |
| `blind_spots.py` | Which faults would `farm/functions.py` not notice? Plants 16 kinds into macOS's own recordings | nothing |
| `null_baseline.py` | What would an empty shell score, and how many questions say something? | nothing; answers for Darling's own score |
| `waits.py` | What do real apps wait for on macOS that nothing in Darling's source ever sends? | the source tree (`get_tree.sh`), 40 s |
| `fixed_answers.py` | Which methods always give one built-in answer where macOS gave real apps another? | the source tree and its index, 7 s |
| `gates.py` | Where do recorded apps meet a method that Darling is known to lack or to have in name only, also behind their first stop? | nothing |
| `api_coverage.py` | Which macOS methods has no recording ever touched? | nothing |
| `grade_audit.py`, `unused_facts.py` | Is a window here the window that macOS shows? What is recorded and compared by nobody? | a run |
| `lint_tests.py` | Can this test fail at all? `--gate` for new ones | test sources |

`findings/*.json` hold every finding with its numbers, the command that prints them, and the repair; `status` is `measured` or `hypothesis` (then `settle` says what would decide it).

## Find faults by themselves

Three tools that need no app, no Mac and no Darling. `TREE` is a joined tree, `BARE` is `parallel/bare` of `claude/lead-integration`, `WORK` its build folder.

| Command | What it does | Time |
|---|---|---|
| `python3 -B intent/intent.py find` | Random steps of a person in five scenes (text, form, list, settings, document), held against what they should get; each failure is made as short as it gets | 10 to 40 s |
| `python3 -B intent/intent.py plants` | Plants 18 faults that a person notices and says which are seen | 50 s |
| `python3 -B intent/intent.py score --rows 100` | The share of rows in which everything was as wanted | 5 s |
| `LAWS=FILE python3 -B detect/loop.py run TREE WRITTEN --bugs BUGS` | Every detector over the whole source; known and judged leads drop out; `out/leads.md` | 1 to 5 min, the longer for a new source |
| `python3 -B detect/loop.py sample OUT`, `judged FILE --by WHO --round N` | A sample to read, and its verdicts back into the hit rates | seconds |
| `python3 -B opponent/opponent.py DEV mac --apps DEV/farm/bench-78.txt` | Takes one kind of effect away from macOS's own recordings and counts who notices | 10 s |
| `python3 -B opponent/blind.py DEV` | How many unfamiliar apps are left; opens no recording | 1 s |

**A new detector** is one file in `detect/detectors` with one function (`detect/kit.py` shows it). **A new app** needs nothing here: its recording and its entry in `compat/demand` are found. **A new scene** is one function in `intent/intent.m` and a line in its table.

### What `intent.py` showed (measured in `parallel/bare`, not in Darling, not on macOS)

| Scene | Joined tree, 40 rows | With the repairs, 100 rows |
|---|---|---|
| text | 0 | 99 |
| form | 9 of 40 | 98 |
| list | 25 of 40 | 64 (Command-click, known) |
| settings | 27 of 40 | 100 |
| document | 0 of 40 | 94 |

The repairs are the files area's 01 to 06 and three of ours (two in `repairs-joined`; the undo manager is now the files area's `00`). The first column was taken before a few steps of the scenes were corrected and the second after, so the two are not the same rows. Without help it found the three everyday faults that the files area had found by hand (keys dead after Return, Undo that empties the text, a window without its file).

**Plants:** 18 of 18 seen. The first try saw 12: four plants sat in a place that typing never passes, one was hidden behind a known fault, one needed a copy and paste that short rows rarely make. The faults were chosen by the author of the measure, so 18 of 18 says that it isn't blind there, not that it sees everything.

**What it can't see:** sound, real drawing on a screen, the window manager, two programs beside each other, a restart, anything outside the five scenes. What the model expects is the author's reading of macOS until a Mac has run it.

### How many hits of each detector were real

Leads were read in the source by readers who had not written the detector. Round 1: 189 leads, two readers, 29 of 33 double readings alike; 57 % real. After corrections, round 2 on the joined tree: 132 other leads, one reader, 49 % real. **The corrections did not raise the rate.** Newest round of each:

| Detector | Real | Range (95 %) |
|---|---|---|
| `answer-never-written` | 1 of 1 | 21% to 100% |
| `constant-never-read` | 8 of 9 | 56% to 98% |
| `question-never-asked` | 7 of 9 | 45% to 94% |
| `failure-without-error` | 6 of 8 | 41% to 93% |
| `ends-the-program` | 6 of 8 | 41% to 93% |
| `notice-never-posted` | 6 of 9 | 35% to 88% |
| `call-missing` | 6 of 9 | 35% to 88% |
| `setting-never-read` | 5 of 9 | 27% to 81% |
| `handler-dropped` | 5 of 9 | 27% to 81% |
| `fixed-answer` | 5 of 9 | 27% to 81% |
| `field-never-released` | 5 of 9 | 27% to 81% |
| `success-without-work` | 4 of 9 | 19% to 73% |
| `never-released` | 4 of 12 | 14% to 61% |
| `flag-never-translated` | 3 of 9 | 12% to 65% |
| `super-not-there` | 1 of 6 | 3% to 56% |
| `says-so-itself` | 1 of 9 | 2% to 44% |
| `looked-up-and-dropped` | 1 of 9 | 2% to 44% |
| `always-raises` | 1 of 9 | 2% to 44% |
| `law-not-kept` | 1 of 15 | 1% to 30% |

"Real" means that the claim about the code holds, seldom that a person notices. No verdict but the ones filed as bugs rests on a run. With 9 leads each, the ranges are wide. A detector that is wrong four times in five is still run and no longer shown.

`law-not-kept` (from `parallel/laws`) was judged by its author with a small program in bare: 1 of 15, 3 open. The callbacks come when the situation is there; the world of the laws is poorer than an app. Better use: give the world more situations first.

Bugs that others found without the detectors and that a detector points at: 9 of 22 of the files area, 3 of 10 of the lead's, 11 of 38 of the runtime area, 1 of 20 of the UI area. Matched by name, some by chance.

### Which scores don't say what a user cares about

- **The share of equal functions** (`functions.py`): of the 78 apps' functions, 235 stored a setting of the person's on macOS and 47 offered Undo anew. Take all of that away and the share stays at 99.1 %. `farm/safe.py` is the second number that falls (to 16 % and 83 %). An earlier version of this page said 374: that also counted what the system keeps for its own panels. A missing window is noticed in 313 of 328. The lead's `null_test.py` found the blindness on its own. Not true: that functions count because nothing happened on both sides; those are left out of the share.
- **Opens without ending:** says nothing of the first thing a person does.
- **Tests passed:** 28 count as passed where they were skipped (repair on this branch, needs a run).
- **Speed, sound, sustained use:** in no score at all.

### The second number: the same, and saved and undoable (`farm/safe.py`)

`safe.py TAG` prints both, `safe.py planted` proves it on macOS's recordings, `farm/safe_toy.sh FOLDER` with faults in a running program under the real recorder. Measured 25 December 2026:

| Planted | First number, 78 apps | Second |
|---|---|---|
| nothing | 99.1 % | 281 of 281 |
| saves nothing | 99.1 % | 46 of 281 |
| forgets one setting in five | 99.1 % | 229 |
| saves a wrong value | 99.1 % | 51 |
| saves the value before | 99.1 % | 75 |
| forgets undo | 99.1 % | 234 |
| both sides do nothing | 0 of 1 | 0 of 0 |

The running program: first number 7 of 7 with every fault, second 4 of 4 without and 1, 1, 3 and 3 of 4 with a fault (nothing saved, a wrong value, no undo, an undo that brings nothing back).

- **First whole run, `before-1` (71 apps, joined tree, Intel):** first 518 of 1,183, second between 16 and 94 of 244. 144 fail by themselves, 16 are safe, 6 offer no Undo, 78 are "not measured" because the recorder was the old one. `safe.py again before-1` names those 78.
- **macOS against itself** (`safe.py ruler`, three apps recorded twice): 43 of 47.
- **Older runs:** arm-1, c84a-1 to 4 and base hold no functions, so they have neither number.
- **Why not measured:** in Darling the recorder saw no setting that an app had just stored. `persistentDomainForName:` answered from a second cache (bug `discovery-settings-seen-late-under-the-apps-name`). It would have read as "nothing is saved" for each. The recorder now shows first that it can see (`explore.h`, `settings seen`), and works with and without the repair.
- **For the Mac and the lab:** take new recordings with this `explore.h`, and with `EXPLORE_UNDO=1` for Undo that is really pressed. Without that, "undoable" means offered. Old recordings stay good for the rest.
- **Misses:** a new start, documents and their files, settings kept elsewhere (group, database, keychain).

### Unfamiliar apps

The 18 closed lists name 777 apps. **134 of them aren't unfamiliar**: they also stand in an open list (110), an open recording (57) or the survey that repairs were chosen by (24). 643 are left, 171 of them recorded on macOS (lists 4, 8, 12, 15). `opponent/blind.json` names the spoilt ones. Proposal:
1. Count only the 643, and take the 134 out of every blind number.
2. Open one list for one decision, written down before: the change, the number expected, what would refute it. First: list 4 (44 apps), for the joined tree against the old base.
3. Once opened, a list joins the open ones and `BLIND` loses its number. The three others that are recorded last until spring at one a month.
4. Record the 14 other lists on the Mac before anybody needs them, unopened.
5. `blind.py` before each opening: a survey or an open list can spoil more.

## Repairs on this branch

Two commits, so that they can be taken one by one. `repairs/done.json` says the same for machines, and `discover.py` takes out of the list what is done.

| Repair | File | State |
|---|---|---|
| The recording that holds most functions counts, not the last file name | `farm/against.py` | **proven here**: 1,747 functions in 43 apps are compared again |
| `regressions.py` reads the committed table | `compat/triage.py` | **proven here** |
| `alltests.py compare` names tests that vanished | `mac-suite/tools/alltests.py` | proven on made-up tables; **needs a run in Darling**. `cycle.py` still keeps an old `ok` |
| A test that only says SKIP, or ends with 77, is SKIP | `mac-suite/suite/mactest_run.py` | **needs a run in Darling**: only compiled. About 28 tests change from `ok` to SKIP once, and `regressions.py` calls them lost that time |

The first one changes what `against.py`, `functions.py` and `unlock.py` say for the usual sample of 90 apps: don't hold their new numbers against older ones; take both again.

## What was measured

| Quoted | What it leaves out | Finding |
|---|---|---|
| 20.3 % and 21.0 % of functions the same | Neither can be computed again: the runs aren't committed (one table is cut off after 15 of 34 apps). A lost setting, undo, menu state, window title, half-sized window, missing picture or 20 times the time was noticed in 0 % of the functions it touched; one in five things missing from a window in 4 %. Planted lost windows, crashes and exceptions are noticed (96 to 100 %) | `functions-*`, `gates-7` |
| 91.1 % of real apps' answers right | An empty shell that makes objects and works nothing out would get 62.5 % by the same rule; 44 % of the questions say something. After a first wrong answer the rest of a program leaves the count | `answers-real-*` |
| AppKit 63.8 %, Foundation 85.7 % | 54 % of AppKit's right answers are nil, 0 or "nothing changed". On questions that say something AppKit is somewhere between 37 and 59 %, Foundation between 75 and 99 % | `answers-appkit-calls` |
| 69 % of apps show a window | 44 of 64 that ran, 44 of 90 drawn (49 %). Showing macOS's window with no warning sign: 18 of 45 | `grades-denominator`, `grades-same-window` |
| 3,479 of Darling's tests pass | 84 % of all sources, 94 % of those that ran. 28 of 1,840 passes in the last full table only said SKIP; 11 Wayland tests wait for a variable that no script sets | `tests-*` |
| Regression check of the tests | `compat/regressions.py` couldn't read the baseline that is committed for it (repaired here): 3 tests that once passed fail in the committed table | `tests-baseline-unreadable` |
| 60 apps recorded function by function on macOS | Were hidden: a file that sorted later won, and 1,747 functions in 43 apps were compared with nothing (repaired here) | `grades-order` |
| The border recordings | 988,656 messages, not one C or Swift function, though apps link 14,363 C names. All that is learned from them is blind there | `coverage-1` |

Suspicions that were wrong: our own new tests are not weak (274 of 276 compare real values); the Core Image comparison is sound; a blank picture doesn't pass there.

## Limits

- `gates.py` says what an app will meet (0.58 of its predictions seen in run `arm-1`, 0.75 for the time of launch, recall 0.10). It does **not** say which function fails. Its lists are of 24 December. "Functions behind it" is an upper bound, never "unlocked by".
- `blind_spots.py` shows what would go unnoticed, not how often Darling has such a fault. Some of these facts were left out of the number on purpose.
- An app rate from one run moves by itself: 5 of 60 grades changed between two recordings of macOS.
- `ratchet.py` was tried on whole runs made from macOS's recordings with planted faults; no committed Darling run has functions in it.

## Make discovery faster, broader and more autonomous

1. **Commit each measured run** (`farm/results/TAG.tar.xz`, with the explorer, better with `SEAM=2`). Then every session can recompute, compare and mine it without 80 minutes of lab.
2. **Look at `functions.tsv` on the Mac** before the next list is recorded, and let `reference.py` refuse a recording without one C function. One list recorded again opens a whole layer of the system to every existing tool.
3. **Put `discover.py lab TAG OLD` at the end of every farm run**, with two runs a side, and `health.py` before each number that is written down.
4. **Give each percentage its empty shell and its count.** Choose work by the informative score.
5. **Choose apps by what they link and nobody has recorded**, and add actions instead of apps: print, drag, undo after typing, save and reopen. New methods per list fell from 3,065 to 155; printing has 4 of 171 public methods touched, drag and drop 8 of 111 (`out/api_coverage.json`).
6. **Turn each surprise into a check** in `health.py`, `blind_spots.py` or `gates.py`, so that no one finds it twice.
