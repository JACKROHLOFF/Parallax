# laws: what macOS calls back, and what Darling doesn't

**Why.** Nine of ten recorded functions meet no missing or empty method on their way, and still most behave otherwise. A single call that answers wrongly is found by `compat/calls`; a delegate that is never asked, a notice that never comes, a method of a subclass that is passed over were found by nobody. They are what toolbars, tabs, shortcuts and settings windows live on.

**What.** A border recording holds every callback inside the system's call that made it. Over 527 open recordings of genuine macOS 27.3.1 that gives rules of the system which no single app shows: "while it does `[NSWindow setToolbar:]` it asks `toolbarDefaultItemIdentifiers:`, then `toolbar:itemForItemIdentifier:willBeInsertedIntoToolbar:`". `laws.tsv` has 1,151 of them in 247 calls, each seen in at least three apps, with how often it came and at which place.

| | Time | Needs |
|---|---|---|
| `python3 laws.py mine` | 17 s | the recordings (the lists in `BLIND` stay closed) |
| `python3 laws.py world [WORD]` | 3 s | `../bare`, no Darling, no app: `world.m` does what apps do, 140 calls, and every class of it reports when it is called |
| `python3 laws.py check RECORDING...` | seconds | recordings of real apps in Darling (`SEAM=20 farm.py run`) |
| `python3 laws.py show WORD` | at once | |

**How to read `world`.** A line is a suspicion, not a fault. First look at the scene: does `world.m` bring about what the apps had (a second window, a view that is dirty)? Then at the recordings, whether the app's class could have been called. Then write the smallest program and repair. `hasKeyAppearance`, `invalidateRestorableState` and the like are inner methods that Chromium takes over: only worth it when something depends on them.

**What it has found in its first hour**

- `-[NSMenu performKeyEquivalent:]` never filled a menu before it looked for a key, so shortcuts in Electron's apps went by old states. The source had it as an observed rule that macOS never does; the program behind that rule had a delegate that answers for itself, and there it is true.
- After a panel with the keyboard had gone and only panels were left, no window had the keyboard, and the application gave up being active for good.

**What it can't see.** Callbacks that come later from the run loop; which object was called (the recorder doesn't write it: "self" is told by the class); what a place did after it had spoken its number of times.
