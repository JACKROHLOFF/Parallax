# Status: what works, what is an experiment, what nobody has shown

Version 0.2.0, December 2026. Formats and options may still change.

## Works, and you can check it yourself

- **All of it, tested without macOS and Darling:** 88 tests, under a minute.
- **The runner and the explorer on a real Darling**, with its ordinary `darling shell` command. Every function of `garden.m` is tried, and Darling's own TextEdit gives 539 facts about 144 functions in two minutes, the same ones in both of two runs. Tried on one x86-64 computer with software rendering, with a Darling built from source; that Darling carries the research project's changes.
- **Calibration:** three of three planted breakages found, nothing found when nothing was planted. The recordings are here ([docs/evidence.md](docs/evidence.md#tried-with-real-damage)). One small application, so a check of the chain more than a measurement of its power.
- **An unmodified Darling** (its master of 27 December 2026, built from source), with TextEdit and `garden.m`. In all 4 runs TextEdit crashed after its Print panel had been opened and dismissed. The cause isn't known yet, nor whether it happens without the explorer, and Darling hasn't been told. Functions behind such a crash aren't tried: the runner stops when a restart gets no further. Darling's ready-made packages haven't been tried.
- **Pictures and the report:** tried with TextEdit and `garden.m` on the same Darling, and with the 73 recorded applications.
- **The survey:** 928 libraries of a Darling and seven applications in about seven seconds.
- **The error rates of the judge and of `bisect`**, by simulation (`examples/rates.py`, `examples/search_rates.py`).

## Measured in the research project, with recordings here

- **73 applications on two versions of Darling**, some days of work apart: 17 worked at least once before, 36 after. Many of them had shown what to repair, so this is no evidence for applications that nobody has looked at. [examples/README.md](examples/README.md) says that in full, and what "worked" means, which is little.

## Measured in the research project, not reproducible from here

- With 40 comparisons of real runs, the judge never called the same Darling harmful, and of 40 functions that were really lost for good it found all 40.
- **Autonomous repair is weak.** A language model was given 8 cases. It wrote 6 changes and twice said that it couldn't tell. Two of the six did what they were made for without a loss that we know of; a third needed help by hand. One was wrong, one was withdrawn after it gave a wrong answer to a question it hadn't seen, one uncovered a crash behind the one it repaired. None made an unfamiliar application work.
- Nearly all of the progress above came from people and language models working with such tools side by side, not from a loop that ran by itself.

## Experiments

- **`parallax bisect`.** Tested in simulation and on a small git history with a program that fails two times out of three. It hasn't found a change in Darling's own history yet.
- **`parallax repair`.** Its screen, its git work and its verdicts are tested with stand-ins. This public version has never carried a real repair through.
- **`survey` for ranking work.** It says what is missing, not what matters: many missing names are never called.

## Not shown

- **Anything on a Mac.** The explorer builds for macOS, and `run` knows how to start it there, but nobody has done it. The recordings of Macs that the research project has were made by another recorder.
- **arm64:** the explorer builds, and has never run.
- **That applications which nobody has looked at gain as much. In our measurement they don't.** 60 other applications were kept sealed: nobody read why one fails. The same two versions ran on them, twice each. Of the 51 that could be judged, 27 and 29 worked before, 28 and 31 after. In the first pair of rounds three were won and two lost, in the second three and one: no more than chance gives. (These applications also had a better start, so the two sets can't be compared directly.)
- That repairing the most shared cause helps other applications more than chance would. In our samples most applications stopped for a cause of their own (24 of 32 in one round, 5 of 7 in another).
- That any of this makes a person faster. We believe it does and never measured the time without it.

## What the research project has and this doesn't

The project that Parallax comes from is a laboratory of about 50,000 lines tied to one machine. What was worth having for others was written anew here. What stays there, and why:

| Part | Why it isn't here |
|---|---|
| recordings of some 600 applications on macOS | they hold text of other people's applications and need a review one by one; their format is the older recorder's |
| a sandbox, a build farm, a queue | they are bound to its machine; a virtual machine and `trial` do it for one person |
| "which functions of the layer does each application enter?" | it needs a build of Darling with extra instruments; it would tell which applications a change can touch, and is the first thing to bring over |
| the repairer's instructions and history | not good enough yet, see above |

## How it was made

Most of the code and the text was written by a language model, directed by the project's owner, and checked by tests and by the measurements above. Nobody else has reviewed it yet. Read it with that in mind; it is short enough to be read.
