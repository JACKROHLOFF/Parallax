# Audits: which of our numbers hold

Each with the question, the evidence (a command that repeats it) and a verdict. Light tests only; nothing here ran in a real Darling. Started 25 December 2026.

## 1. The window answers one line early (`fix-appkit-2/recording.py`): HOLDS

**Question.** The lane says that macOS's recorded answers to calls 16908 to 16998 (NSWindow) stand one line too early, and moving them makes 49 of Darling's answers right. Proven, or only a better number?

**Evidence without Darling** (`WITNESS=16908-16998 POWER=1 python3 audits/slips.py appkit`):
1. *Declared types.* A method that returns a rectangle can't answer with a colour space. Of all 33,218 recorded answers exactly 14 can't come from the method they stand at, all between 16917 and 16999. Read one line earlier, all of them fit; one line later, still fewer do.
2. *A second recording.* The factory asked the same Mac system on another day with another program. Among the getters it knows, where only one of the two places agrees with it: in the stretch, 7 for "one line earlier" and 1 for "where it stands"; in the 700 calls around it, 66 for "where it stands" and 1 against.
3. *How it came.* The list of calls is made here from open headers, and two methods were added to it by hand (`survey_open.py`, `canBeVisibleOnAllSpaces`). The Mac's own list lacked one method at 16908 and had another behind 16998 (its answer, 0, stands at a method that returns nothing). So everything between slid by one.

**No other slip.** The same two tests find none in the rest of AppKit or in Foundation. Types alone would show a slip of 30 calls in 76 % of all places in AppKit and 44 % in Foundation; with the second recording the holes get smaller, but a slip among methods that all return nothing would go unseen.

**Numbers, side by side, same tree:** 10,611 of 15,602 as recorded (68.0 %), 10,660 of 15,601 put right (68.3 %). One answer less is asked: what macOS says to `canBeVisibleOnAllSpaces` was never recorded. `lib.py` counts with the corrected recording; `AS_RECORDED=1` gives the old count, `lib.py --recording appkit OUT.tsv` writes the file for `calls.sh`.

## 2. Five panel tests, four changed (`fix-panels/correct_tests.py`)

What each change rests on, read against the recordings:

| Test | Change | macOS's word | Verdict |
|---|---|---|---|
| Colours | a segment is pressed, not set by `setSelectedSegment:` | `compat/asked/segments-select-any.macos`, mode 2 (momentary): after `selectedSegment = 2` macOS says -1. The old step can't have worked on macOS either | follows macOS |
| Colours | the sliders' last choice is forgotten first | each recorded program had its own defaults | neutral: makes it repeatable |
| Substitutions | smart quotes are off at the start, and the click on "Smart Quotes" is judged now | `panel-facts.json`: the click turned three things on in 5 of 6 programs, so they were off; six of seven programs opened with both choices off | follows macOS, and asks **more** than before |
| all four | `openURL:` is heard on the class of the shared workspace | says nothing of macOS; it only listens where Darling's object is | neutral |
| Spelling | brings a dictionary of five words, and teaches two | the recorded Mac had learned both words. **The dictionary is chosen so that the recorded guesses come out** | the panel's part follows macOS; as a statement on spelling it proves nothing |


**Run** (`python3 audits/panel_tests.py`, light test, joined tree, three times in both ages): the corrected five pass 30 of 30 runs; of the first versions Colours, Spelling and Substitutions fail 18 of 18. No step was dropped: Colours 38 steps, 31 of them judged, before and after; Fonts 38 and 27; Spelling 34 and 22; Substitutions 13 steps, 12 judged before and **13 after** (37 expectations, now 40).

## 5. What a pass in `bare/` is worth in a real Darling (`audits/carry.py`)

Joined tree here, against the runs of real Darlings that exist (full Darling, but of older trees):

| Darling's own test programs | pass here: also passed there | fail here: passed there |
|---|---|---|
| run of 25 December (Foundation and below) | 451 of 456 (98.9 %) | 43 of 60 (72 %) |
| run of 23 and 24 December, older tree | 1,907 of 1,923 (99.2 %) | 226 of 267 (85 %) |

**A pass here carries over; a failure here says little.** 231 test programs pass in a real Darling and fail here: a change that breaks one of them isn't seen by the gate. They stand by name in `blind-tests.txt` and have to be run in the lab before a merge that touches their area (most: XPC and connections, files and volumes, how controls look). Of the recorded calls that a real Darling answered like macOS on 24 December, 47 of 11,047 (Foundation) and 73 of 9,957 (AppKit) are wrong here.
Not told apart by this: faults of `bare/` and real losses of the joined tree, since the real runs are older. The first test run of the joined tree in the lab will tell them apart.

## 6. Does the player foretell a real Darling? (`audits/replays.py`): NOT FOR A WHOLE FUNCTION

**Question.** Where the player (light test) finds all messages and callbacks of a function as on macOS, does the function work in the real app?

**Evidence.** The recording marks which function the explorer was trying. 62 open apps were played (none sealed or blind) and laid beside `farm/results/before-1` (real apps, full Darling, 25 December, the joined source **without** the lanes). 349 functions of 48 apps can be compared.

| | the same as macOS in the real run |
|---|---|
| player found nothing wrong and nothing missing | 120 of 195 (62 %) |
| player found something | 89 of 154 (58 %) |
| only functions that the real run could try: clean / not clean | 120 of 166 (72 %) / 89 of 125 (71 %) |

The difference is nothing that can be told from chance (95 %: 9 points against it to 17 for it; apps drawn, not functions).

**So:** a clean replay is no evidence for level 4 to 6, and "N apps have this wrong answer" doesn't say that N apps suffer from it. A wrong answer is still a real difference from macOS and worth repairing; only the forecast is missing. What the player can't see is what stopped the real run most: 55 commands that weren't there, 344 functions behind another that failed. 423 further functions send no message to the frameworks that the recording kept.
**Careful:** the player ran on the tree with the lanes, the real run on the one without. The comparison has to be repeated with the run of the joined build with lanes: `python3 audits/replays.py FOLDER count`.
**Two faults of the player itself**, for its author: `Play.home` takes a folder without a further look for a file when its name has a dot, and then can't put files into it (copilot-for-xcode, willow-voice).
