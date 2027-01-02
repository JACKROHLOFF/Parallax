# Status: what works, what is an experiment, what nobody has shown

Version 0.3.0, December 2026. Formats and options may still change.

## Works, and you can check it yourself

- **All of it, tested without macOS and Darling**, in under a minute: `python3 -m unittest`. The tests also pass on a Mac.
- **The runner and the explorer on a real Darling**, with its ordinary `darling shell` command. Every function of `garden.m` is tried, and Darling's own TextEdit gives 539 facts about 144 functions in two minutes, the same ones in both of two runs. Tried on one x86-64 computer with software rendering, with a Darling built from source; that Darling carries the research project's changes.
- **Calibration:** three of three planted breakages found, nothing found when nothing was planted. The recordings are here ([docs/evidence.md](docs/evidence.md#tried-with-real-damage)). One small application, so a check of the chain more than a measurement of its power. `trial` has only been used in this way so far: one version against itself, whole and damaged, never two versions of Darling.
- **An unmodified Darling** (its master of 27 December 2026, built from source), with TextEdit and `garden.m`. In all 4 runs TextEdit crashed after its Print panel had been opened and dismissed. The likely cause is in [a report of the lab](lab/bugs/ui-text-view-keeps-its-first-text.md): its small test program ends the same way in the fast lab with that day's Darling, and passes with the draft patch named there. Whether the patch also helps TextEdit in a whole Darling wasn't checked. Darling hasn't been told. Functions behind such a crash aren't tried: the runner stops when a restart gets no further. Darling's nightly builds haven't been tried.
- **Pictures and the report:** tried with TextEdit and `garden.m` on the same Darling, and with the 73 recorded applications.
- **The survey:** 928 libraries of a Darling and seven applications in about seven seconds.
- **The error rates of the judge and of `bisect`**, by simulation (`examples/rates.py`, `examples/search_rates.py`).

## Measured in the research project, with recordings here

- **73 applications on two versions of Darling**, some days of work apart: 17 worked at least once before, 36 after. Many of them had shown what to repair, so this is no evidence for applications that nobody has looked at. [examples/README.md](examples/README.md) says that in full, and what "worked" means, which is little.
- **What was missing is mostly gone, and the rest is harder.** Of the 56 applications that never worked before, 16 reported a missing library or function; of the 37 that never worked after, 4 did. The most common entries after are "an empty window" (9 applications) and "lives and shows nothing" (8): what one sees, not why.

## Measured in the research project, not reproducible from here

- With 40 comparisons of real runs, the judge never called the same Darling harmful, and of 40 functions that were really lost for good it found all 40.
- **Autonomous repair was weak where nobody had found out yet what macOS does.** A language model was given 8 cases. It wrote 6 changes and twice said that it couldn't tell. Two of the six did what they were made for without a loss that we know of; a third needed help by hand. One was wrong, one was withdrawn after it gave a wrong answer to a question it hadn't seen, one uncovered a crash behind the one it repaired. None made an unfamiliar application work.
- Nearly all of the progress above came from people and language models working with such tools side by side, not from a loop that ran by itself.

## Experiments

- **`parallax bisect`.** Tested in simulation and on a small git history with a program that fails two times out of three. It hasn't found a change in Darling's own history yet.
- **`parallax repair`.** Its screen, its git work and its verdicts are tested with stand-ins. This public version has never carried a real repair through.
- **`parallax fast repair`**: from a failing test of Darling's own to a judged change, with nobody in between. On Darling's real source five stand-ins for an agent all got the right verdict, among them one that repaired the test and broke something else ([recordings](examples/repair-trial/README.md)). Then a language model had [an exam](examples/exam/README.md), closed off from the answers: it repaired 8 of 8 small repairs of Darling's own that had been taken back and drawn by lot, and 2 of 3 open cases, without a measured loss. The third it declined, and rightly. One of the two open repairs Darling had made itself that day, the other is [in the research area](research/patches/shown-key-view-loop/README.md). **These were easy cases**: each had a test that already says what macOS does. A change that passes its test costs 5 to 11 minutes of checking on 12 processors.
- **Most of Darling's tests that fail in the fast lab aren't faults of Darling's.** Of 305 on 27 December 2026, 196 pass in a whole Darling (5 of them skip some or all of their checks), 75 fail there, 2 change, and 32 weren't compiled. Many of the 75 want an argument, a server or a screen that they weren't given, and at least one, `nsxpc-endpoint-leak`, only needed more than the 30 seconds it got. So a test that fails in the lab has to fail in a whole Darling, too, before it is a case.
- **`parallax fast find`** writes tests by itself from calls that Darling answers otherwise than macOS, and `fast confirm` has a Mac check them. The first round, for Foundation, left [130 tests](research/differences/README.md) that macOS passes and a whole Darling fails. With four stand-ins for an agent on one of them, `fast repair` told a real repair from one that knew the shown answers by heart, and from one that was half done. No language model has tried such a case yet, and nobody has judged how many of the 130 matter.
- **Some recorded answers of macOS were wrong or misleading, and we had published them.** `fast confirm` found it on 27 December 2026: 48 calls of `NSDecimalNumber` were spoiled by an earlier call in the same recording, and conversions of numbers without an integer belong to the processor of the Mac that was asked. Both are now [marked](lab/compat/calls/fine.tsv) and no longer counted against Darling. There may be more: only answers that `fast confirm` has asked again are checked twice.
- **`parallax mac`** asks several versions of macOS the same questions, in virtual machines that it makes itself or on native Macs, and says which differences come from the version ([docs/macs.md](docs/macs.md)). Written on Linux in January 2027. What can run there was run there: the program inside of the machines, the one that holds them (on Darling's Foundation, with a played framework), every step of the making with played commands, and the comparing, with planted differences that all came out with the right cause. **No machine has been made with it and no Mac has been asked yet.** The page lists what only a Mac can show.
- **`survey` for ranking work.** It says what is missing, not what matters: many missing names are never called.

## Not shown

- **The explorer on a Mac.** It builds for macOS, and `run` knows how to start it there, but nobody has done it. Only `fast confirm` has run on a Mac. The recordings of Macs that the research project has were made by another recorder.
- **arm64:** the explorer builds, and has never run.
- **That applications which nobody has looked at gain as much. In our measurement they don't.** 60 other applications were kept sealed: nobody read why one fails. The same two versions ran on them, twice each. Of the 51 that could be judged, 27 and 29 worked before, 28 and 31 after. In the first pair of rounds three were won and two lost, in the second three and one: no more than chance gives. (These applications also had a better start, so the two sets can't be compared directly.)
- That repairing the most shared cause helps other applications more than chance would. In our samples most applications stopped for a cause of their own (24 of 32 in one round, 5 of 7 in another).
- That any of this makes a person faster. We believe it does and never measured the time without it. We don't know of anybody outside the project who has used it.

## The lab

The project that Parallax comes from is a laboratory of its own, many times larger. Since 27 December 2026 most of it is in [lab/](lab/README.md), as it is: unfinished, hardly tested, bound to the computers it was made on. Nothing in Parallax depends on it, and what this page says about Parallax doesn't hold for it.

One part became a command: `parallax fast` runs Darling's Foundation and AppKit as an ordinary Linux process ([docs/fast.md](docs/fast.md)). With an unmodified Darling it is ready in 3 to 6 minutes. An edit shows after 4 to 6 seconds, which is about as quick as in a complete build that is at hand ([measured side by side](docs/fast.md#compared-with-a-complete-darling)): what it saves is the build and the Mac. Asked the same 33,162 calls, it gave the same answer as a complete Darling in 99 of 100 ([both sides' answers](examples/same-answers/README.md)). x86-64 and Ubuntu 24.04 only.

All 222 draft patches of the lab were tried with it on that Darling. 22 are proven by their own test, 147 no longer fit, and the rest is listed in [lab/PATCHES.md](lab/PATCHES.md).

## The research area

[research/](research/README.md) has 31 patches for Darling: 25 proven in the fast lab, 1 that passes its own test there but not on macOS, 3 in a Darling that was built and started, 1 by a test on Linux. One, `thread-exit`, was called proven and isn't: repeated runs showed that it still crashes at times. Proven means that the patch's own test fails without it and passes with it. On macOS 27.3 the tests of 30 pass. At first 8 failed there: in 6 the test was wrong, in 1 an older test of Darling's, and in 1, `table-keys-after-edit`, a part of the repair, which was taken out; one check of its test still fails there. Darling has repaired two of the 31 itself since. It changes daily: on 28 December three others (`old-accessibility-answers`, `tagged-dates`, `text-storage-answers`) no longer fitted the newest version. What they repair is still wrong there for the two whose test was run again. No Darling developer has reviewed them, and none has been offered to Darling from here.

Recordings of other people's applications on macOS stay private, and so do the frameworks that a program wrote and a few other parts. [lab/README.md](lab/README.md#what-isnt-here-and-why) lists them with the reasons.

## How it was made

Most of the code and the text was written by a language model, directed by the project's owner, and checked by tests and by the measurements above. Nobody else has reviewed it yet. Read it with that in mind; it is short enough to be read.
