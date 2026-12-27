# Reconstruction

What turns an understanding of a missing or wrong behaviour into working software, automatically. Dated notes, results and arguments with the partner: [NOTES.md](NOTES.md). What was found wrong with an idea stays in there. State of the work, its misleading measurements and what is unfinished: [HANDOFF.md](HANDOFF.md).

| | |
|---|---|
| `pen/` | **the fast lab**: a stranger's Mac app on Darling's own libraries in a plain Linux process, walled in, with a clock that jumps over all waiting; the farm's explorer presses every function, and `farm/functions.py` compares with macOS |
| `tools/` | recordings as call trees (`traces.py`), ties between objects (`world.py`), protocols learned from them (`protocols.py`), Darling's public headers (`api.py`), the recorded version of an app (`fetch.py`) |
| `tools/steady.py` | is a difference between two Darlings more than luck: which apps make the noise, what a build won and lost app by app, roots against functions behind them |
| `loop/circle.py` | **the circle**: from a list of unfamiliar apps to verdicts with nobody in between; `apart` measures the ability on one fixed Darling, `on` builds each repair upon the last |
| `loop/turn.py` | one app: still failing? experiments in the running app, a repair by a language model that sees its own folder and nothing else, screen, second reader, build, the app on both sides, the next cause behind it, then every app the change can reach |
| `loop/cases.py`, `loop/place.py` | the evidence for an app that doesn't open, without a Mac; where in the source the cause may lie, by rules that know no app |
| `loop/exam.py` | does the machine name the file that was changed in the end? On solved cases, without an attempt |
| `loop/trial.py` | versions that never change, each upon another; a version against its base, settled by more runs where there is doubt; `forget`: a Darling from before our own repairs |
| `loop/evidence.py` | **the one judge**: what two groups of runs prove, with how rare harm is weighed in; `selftest` measures blame without reason and damage missed |
| `loop/planted.py` | real damage by lot in the running Darling: how much of it does the judge notice |
| `loop/foreman.py` | the queue: apps, builds and writers side by side, and what runs when nobody asks for anything |
| `loop/screen.py`, `loop/reader.py`, `loop/touched.py` | what goes no further unread; the second reader, tested with planted changes each time; which methods a change touches |
| `loop/questions.py` | 97 programs with macOS's answers as cases; a third of what differs stays hidden from the writer |
| `loop/unseen.py`, `unseen.json` | 60 apps that stay sealed: results as numbers only |
| `repairs/` | what the circle kept. `learned/lessons.md`: what 38 repairs by hand taught, for the writer; `learned/amnesia/`: the test of what the factory can do without its repairs |
| `learned/` | what the learners wrote, never edited by hand |

## The fast lab

In the setting of `parallel/bare/env.sh` (TREE: Darling's source, WORK: its objects; `parallel/bare/new.sh` makes them in three minutes):

    bash pen/build.sh                                    # the loader with the jumping clock
    python3 tools/fetch.py APPS macpass                  # the version that macOS recorded, checked; refuses apps of blind lists
    python3 pen/pen.py explore APPS/macpass/MacPass.app OUT.json macpass
    python3 pen/all.py TAG APPS [APP...]                 # many side by side; then farm/functions.py TAG

- **Wall** (`pen.py`): bubblewrap; no network, no other process, nothing writable but a copy of the Mac's home folders that is thrown away. Strangers' programs run in there and nowhere else.
- **Clock** (`clock.c`): time passes while a thread computes; when every thread only waits, it jumps to the next deadline. A test of two minutes of ticking takes 0.07 s. What isn't known to be idle counts as busy. Whether the clock changes what an app does was not checked. `BARE_PROFILE=1` says where the computing goes, by Darling's function names.
- **Conductor** (`conductor.m`): asks the explorer from inside, once the windows are still. Nobody outside is waited for.
- `JUMP=0`: real time, to see whether the clock changes a result.
