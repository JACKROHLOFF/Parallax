# finish: the open pieces of the four repair lanes, on the joined tree

State of 26 December 2026, 00:10 UTC: every patch judged alone and the whole set together (REJECT: two old tests, by 03 and 16) (`CONSOLIDATION.md`); stopped for the consolidation. Base: the joined tree of `claude/lead-integration` 0a504095, frozen; the gate there refuses the known-bad patch (2 tests lost) as it has to. Everything here is **light test** at most; nothing ran in a real Darling.

`patches/` apply in the order of their numbers with `git apply`. One cause each; the head says what macOS answers and what is checked. **The verdict of each, with Darling's own tests, is in `verdicts/NUMBER.txt`** (each pushed as it comes); no file there: not judged yet. `29` is new: a reply to `applicationShouldTerminate:` that nobody waits for no longer ends the program.
`27` as merged by the lead from 734b59e0 lost three right answers and was rejected; the version here is repaired.

## The two tests that broke in the joined tree
Neither was broken by a lane's patch or by two of them together. Both come from `tools/clashes.patch`, which settles files that upstream and we had both written:

| Test | Cause | Repair |
|---|---|---|
| `number-formatter-format` | `-setFormat:` was taken from upstream (one part: no negative pattern), `-negativeFormat` from us (no negative pattern: say the positive one). Each is right with its own other half | `01`; the test passes |
| `nssecureunarchivefromdatatransformer` | the class is upstream's, which raises for what it refuses; the test was our older one, which expected nil there. That was a guess of ours | `02` changes the test only, by macOS's answers; it passes. The evaluation guard has said yes (`eval/readings.tsv`) |

## The rest: answers that become macOS's (work + near + far of the gate's cut), none lost

| Patches | From | Answers |
|---|---|---|
| 03 to 09 | `fix-foundation/wip/07`, seven causes in one patch | 1, 4, 11, 47, 32, 1, none asked |
| 10 to 13 | `fix-panels/wip/07` (two causes), `08`, `09` | none asked, none asked, none asked, 1 |
| 14 to 21 | `fix-appkit-2/wip/07`, eight causes; it didn't compile | 24, 6, 4, 6, 5, 33, 9, 13 |
| 23, 24 | number formats: prefixes and suffixes, spelled-out formatters | 68, 144 |
| 25, 26 | floats as integers; values that are never nil | 18, 7 |
| 27, 28 | names of the ISO 8601 calendar; calendar search never raises | not measured |

`wip/22-colours-keep-their-space`: `fix-appkit-1/wip/04`, cause found: a pixel of a bitmap and a point of a gradient put the device's numbers under the name of calibrated colours. The seven tests it broke are as on the base again, 49 answers more, none lost. One check of its own test still fails (`redColor` from an old NSArchiver archive): the numbers of Generic RGB can't hold it, and what macOS does there is one question for the Mac (in the patch's head). It also changes a line of `appkit-color-cgcolor.m`, which the guard has to confirm.
`wip/form-cell-title` is dropped: the lead's patch 06 repairs forms made in code.

## Dropped, and why
- `initWithDataRepresentation:nil` (of `fix-foundation/wip/07`): only calls with nonsense tell a difference.
- `hasAmbiguousLayout`, `exerciseAmbiguityInLayout`, `candidateListTouchBarItem` (of `fix-appkit-2/wip/07`): fixed answers, no rule.

## Seen and not begun
- NSPopUpButton: the selected tag is -1 without a selection. NSPasteboardItem: a type name without a dot is refused. NSPathControl: editable from the start, its lists are empty and not nil.
- NSCalendar can't match a weekday ordinal, a week of the month or a year for week of year, and raises.

## A measured base from another computer
`measured.pickle` alone is not enough: the gate asks a doubtful test again on the base, and without the base's compiled test programs that second asking fails too, so **a test that a patch breaks is not reported as lost** (seen with a patch that empties `-setFormat:`: REJECT on the full base, NOTHING on one without the programs). With the programs beside it (`root/Users/bare/bin` and `tests` of the base's `work`, 9 MB packed) both bases say the same.

## Tools
`tools/split.py` cuts a patch by files and hunks. `show.py` makes the gate's JSON readable, `few.py` and `q.py` list wrong answers and macOS's answers (work part only). `order.txt`: which candidate became which patch.
