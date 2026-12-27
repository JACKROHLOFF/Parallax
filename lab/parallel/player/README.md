# player: recorded apps play on Darling's code, without the apps

`farm/reference/seam-*` holds everything that crossed the border between 527 open apps and genuine macOS 27.3.1: 3.3 million messages with arguments and answers, 353,088 calls of the system into the apps, in their order and nesting. Until now they were read. Here they are played: `player.m`, a guest program for `../bare`, says to Darling's frameworks what the app said, keeps each object under the recording's number, stands in for the app's classes, and when Darling calls such a class, does what the app did in that call and gives back what the app gave. `play.py` lays answers and callbacks beside macOS's. **No program of a stranger runs, only the lines of its recording.** Evidence level: light test.

    . ../bare/env.sh
    python3 play.py fanny            # one app, 2 seconds for its 9,100 messages: what is answered otherwise, which callbacks never came
    python3 play.py                  # the work part, then WORK/player/causes.tsv: each wrong answer and each missing callback with the number of apps behind it
    PART=far python3 play.py         # the part that no repair may be made from: numbers only
    FRESH=1 ...                      # looks again for the messages that end the program (their numbers are kept in WORK/player/APP.skip)

**What is counted.** A message whose receiver or argument the recording doesn't hold (a nib's objects, a list in memory, the arguments of a format) isn't asked and never counts as right. A callback counts as come when Darling made it inside the same message as macOS. What depends on the clock, the machine or the app's own files is left out (`OUTSIDE` in `play.py`). When Darling doesn't call, the player plays the app's part all the same, so that one fault doesn't hide the rest; that is what `SEAM_TEACH` does in Darling.
**The cut**: by a hash of the app's name, 60 % work, 25 % far, 15 % sealed. The lists that `BLIND` names stay closed.
**What it can't see**: Swift's own functions and SwiftUI, other threads than the main one, what a place in the app did after it had spoken three times in one part of the run (`SEAM_MOST`), and everything after the app's first restart.

## State at the restart, 25 Dec 2026, 22:52 UTC

- The last version (new home for each play, the app's settings, Info.plist and files from the recording; no count for network, dates and cut content; reference counts not played; loops that hang end after 2 s; `REPLAY=0` compares again without playing) was tried on fanny (95 %), iaito (75 %), macpass (84 %), clementine (76 %), keycastr (87 %), look (84 %) and drawbot (100 %). **Not run over all apps, not on the far part, not judged by the guard.**
- iaito and clementine still run out of their 25 seconds.
- `tools/`: helpers (most.py, why.py, tasks.py, outline.py, slice.py), only started, not checked further.
- Replaying a whole task (open, type, save, look at the file) is planned and not begun in code: see FINDINGS.md, 22:50 UTC.
