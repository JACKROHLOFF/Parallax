# An exam: can a language model repair Darling with nobody in between?

27 December 2026. [`parallax fast repair`](../../docs/fast.md#an-agent-repairs-the-lab-judges) took 11 failing tests of Darling's own, one after the other, and gave each to Claude Code (Claude Opus 5.6) once. Nobody helped, chose among answers, or tried again. The loop judged each change by running the test, all of Darling's other tests, and the recorded answers of macOS.

| | Cases | Repaired | Nothing changed |
|---|---|---|---|
| Repairs of Darling's own, taken back and drawn by lot | 8 | **8** | 0 |
| Tests that failed on that day's Darling, chosen by hand | 3 | **2** | 1, and rightly: it was no fault of Darling's |

No repair cost another test or a recorded answer that had worked. The agent took 45 to 147 seconds for a repair, and 354 for the case it declined; checking took 5 to 8 minutes each.

**Don't read this as "it can repair Darling".** These were easy cases, for reasons that the next part gives.

## What it doesn't show

- **The hard part was already done.** In each case somebody had found out what macOS does and written a test that says so, often with a comment that describes the behaviour. The model had to find the place and the change. It didn't have to find the fault, or learn how macOS behaves.
- **The changes are small.** Darling's own repairs of the eight cases have 6 to 21 changed lines, in one file each. The draw only took repairs with one new test and one or two sources that the fast lab can run: 125 of Darling's repairs since 18 December.
- **Eight cases, one attempt each, one model.** Eight of eight still allows a true rate of about 70 % for cases of this kind (95 %, one-sided).
- **Many of Darling's own repairs name a Claude model as co-author.** So it may be good at just the kind of repair that is written this way.
- **An earlier trial with harder cases went worse**: 8 cases, 6 changes, 2 of them good. See [STATUS.md](../../STATUS.md#measured-in-the-research-project-not-reproducible-from-here).
- **No application was tried.** Nothing here says that one works better.

## The eight known repairs

All of them change the same file as Darling's own repair, and remove the same cause. We read all eight pairs side by side.

| Case | Darling's own | Compared with it | Seconds |
|---|---|---|---|
| A detached view of a stack view keeps a setting | [4aaf8f21](https://github.com/darlinghq/darling-cocotron/commit/4aaf8f21) | the same code | 48 |
| Constraints on the guides of a removed view stay | [f6ff0d3a](https://github.com/darlinghq/darling-cocotron/commit/f6ff0d3a) | the same idea, a helper of another shape | 62 |
| A resizable window from a nib has no title bar | [f6503817](https://github.com/darlinghq/darling-cocotron/commit/f6503817) | the same rule at another moment: when the window is made, for old nibs, too, not when a new nib is read | 100 |
| `_newZeroingDataWithBytes:length:` does nothing | [59984ef](https://github.com/darlinghq/darling-foundation/commit/59984ef) | the same way; if memory runs out it raises, Darling's returns nil | 147 |
| A private method of `NSArrayController` is missing | [8fd8e1b8](https://github.com/darlinghq/darling-cocotron/commit/8fd8e1b8) | the same code | 62 |
| A pop-up doesn't select what is added to its menu | [92282a02](https://github.com/darlinghq/darling-cocotron/commit/92282a02) | the same rule, and an index past the end counts as no selection everywhere; Darling's does that only when a cell is decoded | 110 |
| A dying window is still in the list of windows | [c3dc1e6b](https://github.com/darlinghq/darling-cocotron/commit/c3dc1e6b) | the same code | 93 |
| `-[CALayer regionBeingDrawn]` is missing | [cb5586c5](https://github.com/darlinghq/darling-cocotron/commit/cb5586c5) | the same code: it returns NULL. The loop marked it for a person to read, since it only returns a value | 45 |

Where the two differ, macOS wasn't asked who is right.

## The three open ones

- **A program without a bundle ended at launch** (`appkit-application-main-without-nib`): repaired. Darling took the program's first class for its principal class. Afterwards we found that Darling had repaired this itself on the same day ([c0be7f95](https://github.com/darlinghq/darling-foundation/commit/c0be7f95d)), after the version we used and before the attempt, at the same place and in the same way. The agent had no network and the older source. So this was a ninth known repair, without our knowing it.
- **The fields of a shown window aren't linked for Tab** (`appkit-window-set-key-view-loop-needs-recalc`): repaired for the case that the test describes. macOS does more, as we measured afterwards. It is now [a patch to adopt](../../research/patches/shown-key-view-loop/README.md), with the difference written down.
- **Messages over NSXPC** (`nsxpc-endpoint-leak`): the agent changed nothing. It said that the lab's stand-in for Apple's message library can't deliver what the test needs, and that Darling itself may be fine. **It was right, and we weren't.** We had called this a likely fault, because the test didn't end within 30 seconds in a whole Darling. With more time it passes, 2 of 2: all 40,500 messages arrive.

## In a whole Darling

The fast lab isn't Darling. So the two repairs of open cases were built into a Darling `375a89756`, and it was started with and without them. Only the AppKit and Foundation libraries differ.

| | without | with both |
|---|---|---|
| the two tests of the cases | fail 5 of 5 | pass 5 of 5 |
| `appkit-command-line-documents`, `appkit-application-process-arguments`: the same fault, not shown to the agent | fail 5 of 5, 4 of 4 | pass 5 of 5, 4 of 4 |

Around them, 487 tests with names like window, key, bundle or document were run once on each side; 445 of them could be: 396 pass on both sides, 44 fail on both, and 5 differ. Four of the five are those above. The fifth, `coredata-detailed-errors-key`, failed once without the repairs and then passed 4 of 4 on both sides.

The eight known repairs weren't tried in a whole Darling.

## How it was closed off

- **The answer was out of reach.** The agent worked in a container with a copy of Darling's source without git history, and with no network but the model's own service. Before the exam we tried GitHub, other hosts and direct addresses from inside: none answered. During the exam it tried none. The drawn repairs are of 21 to 26 December 2026, later than what the model was trained on, as far as its maker says.
- **What it had:** its tools to read, edit and run commands, and `check`, which compiles its change and runs the one test. No memory of the attempts before.
- **We read what it did**: every command of the 11 attempts. It read source, edited, ran `check`, and nothing else.
- **The draw:** `pool.py` lists the repairs that fit, `draw.py` shuffles them with the name of Darling's version as the seed, and takes the first eight whose test fails three times of three without the repair. One was passed over since its test passed without it. The three open cases weren't drawn: they were all that was left after we had sorted the failing tests.
- **Taken back together:** the eight repairs were missing at the same time, in one version of the source.

## The files

`known/`, `open/`: each attempt with its verdict, its patch and the agent's own words. Session numbers were taken out and the usage shortened. `closed.py` is the closed box and `agent.sh` what ran in it. `run.py` went through `known.txt` and `open.txt`. The scripts have the paths of the computer they ran on. Afterwards one line of `agent.sh` was changed: it now passes on whether the agent failed.

`whole-darling/`: the recordings (test, ran or why not, exit codes, what it said) and the scripts. `macos-key-view-loop.m` and `macos-27.3-key-view-loop.txt`: what macOS does with the order of fields.

Darling `7dad90bb`, Ubuntu 24.04, 12 processors. The version without the eight repairs had 2,197 tests that pass, 318 that don't, 3 that change.
