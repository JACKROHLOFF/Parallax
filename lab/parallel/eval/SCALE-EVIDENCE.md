# What has to be seen before an app counts as being on a level (`lab/SCALE.md`)

The evaluation guard's part of `scale-ideas.md`, 25 December 2026. Nobody else's numbers are changed by it.

**The rule under all levels.** A level is a statement about the real app in a full Darling. Light tests and replays explain a level and tell where to look; they never lift one. Every row of the table names app and version, Darling commit, processor, desktop, date and the macOS recording it was compared with. A row without one of them is `?`.

| Level | Seen in a full Darling with the real app | How it could be read too kindly |
|---|---|---|
| 1 starts | The process lives 60 s, three starts out of three, and its log ends as on macOS (some apps end by themselves there) | "Alive" because it hangs. So it also has to answer an event in that minute |
| 2 opens | The first window or menu-bar item of the macOS recording is there within 60 s and still there a minute later | A window that isn't the app's: a crash report, a question about files, an empty frame. The window has to be the recorded one, by title or content |
| 3 looks right | Every control, text and picture of the windows it opens with, compared one by one. What counts as "the same" is taken from **two macOS runs of the same app**, not chosen by us | An average ("93 % of controls") hides the one button that is cut off. A missing or covered control fails the window, whatever the rest says |
| 4 answers | A fixed list per app, written from macOS's run before Darling's: every enabled menu command and every control of the first two windows. The share that does the same, **with its denominator**; "behind another" and "not reached" stay in the denominator | Functions the tester never reached drop out of the count. In the run `before-1`, 527 of 1,421 tried functions that do something on macOS are "behind another" or "not reached" |
| 5 one real thing | The result, read by another program, equals macOS's (bytes, or content where macOS itself differs between runs) | "No error came." A task chosen after Darling was seen doing it doesn't count |
| 6 work is safe | Save, quit, start again in a new process; the file goes to a real Mac and back | The app reads its own memory; a file that only Darling can read. Without a Mac in the loop the answer is `?` |
| 7 do my work | The task list of `bugs/scale/files.md`, in three orders | We pick what we can test: the list of what was not tried is part of the level |
| 8 to 10 | Nothing here can show them for a whole app yet | Any claim |

**Five rules for the table.**
1. `?` is counted in the same table and the same curve. "40 of 78 are on level 2" without "and 21 were not tested" isn't a result.
2. Lowest of three runs, not the best. A level that comes and goes is the lower one.
3. A level lost is looked up at the same time as the levels won; both numbers stand in one sentence.
4. When the ruler changes (a new macOS recording, a looser comparison), old and new number stand side by side for the same run.
5. A cause "holds back N apps" is a forecast. It is checked by the next full run: how many of the N rose? Report that share; a ranking nobody checked is only a list.

## Apps kept apart

- **Never opened by anybody: the lists in `farm/reference/BLIND`** (4, 8, 12, 15 recorded). They are the only apps that no repair, no law, no ranking and no agent has seen. Use one list per milestone, once: a list that has been counted is no longer blind.
- **`sealed` in the player's cut** (15 % by a hash of the name: 80 of 527 open recordings, 8 of the 78 benchmark apps): no longer used for repairs or for ranking causes, by any tool. It is weaker than blind: `laws` were mined from all open recordings, and the benchmark was run on all 78. So it can show overfitting from today on, not before.
- **`far`** (25 %, 124 apps; 18 of them in the benchmark): counts only. Whoever ranks causes takes `work` (323 apps, 52 in the benchmark) and shows that the ranking also holds in `far`: of the causes said to stop most apps in `work`, how many are among the first in `far`?
- The rule is `part()` in `parallel/player/play.py`. Everybody who reads recordings by app uses that one function; two cuts would open each other's proof.
- **The 78 benchmark apps were seen by everybody.** They measure progress, not how an unknown app will fare.
