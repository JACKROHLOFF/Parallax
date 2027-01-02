# Architecture

```
applications ─┬─► survey ──► missing names, ranked by how many applications need them
              │
              └─► runner ──► runs.jsonl ─┬─► verdict ──► harmful / open / better / no difference proven
                   │    ▲                └─► case ─────► one cause, written up ──► repair (experiment)
     inside the    ▼    │ answers
     application: explorer
```

| Part | What it does | What it knows about |
|---|---|---|
| `macho.py` | reads which symbols a binary needs and offers | the file format |
| `survey.py` | holds what applications need against what an installation offers | the folders that libraries lie in |
| `runner.py` | starts an application, watches it, ends it, goes on after a death | a command |
| `screen.py` | a private X server: which windows there are, and a picture of them | libX11 |
| `inside/explore.m` | loaded into the application: tries its functions, says what changed | public AppKit methods |
| `explorer.py` | turns the explorer's answers into facts and causes | the answers |
| `build.py` | builds the explorer with a stock clang and lld | the names of four libraries |
| `causes.py` | turns a log into causes that read the same in every run | the wording of messages |
| `runs.py` | the format between running and judging | nothing |
| `verdict.py` | judges two sets of runs | nothing |
| `trial.py` | runs two versions in turns; plants damage | runner and verdict |
| `bisect.py` | finds the change that made a difference, also one that shows only sometimes | runs and git |
| `report.py` | one HTML page of everything, with pictures | runs and verdict |
| `case.py` | writes up one cause | runs |
| `repair.py` | lets an agent try, screens and judges the result | git |
| `fast.py` | runs Darling's Foundation and AppKit as a Linux process, and tries patches there: [the fast lab](fast.md) | Darling's source, `lab/parallel/bare` |
| `find.py` | writes tests from recorded answers of macOS, and has a Mac check them | `lab/compat/calls` |
| `mend.py` | hands a failing test to an agent, and judges the change with everything that the fast lab can run | the fast lab |
| `macs.py` | the ways to a Mac (a machine of ours, this one, any command), and what a Mac says that it is: [macOS in many versions](macs.md) | nothing about questions |
| `machines.py`, `inside/machine.m`, `inside/agent.c`, `inside/prepare.sh` | make virtual Macs, and give out copies of them | Apple's Virtualization framework |
| `recording.py` | puts the same questions to many Macs | `macs.py`, `lab/compat/calls` |
| `references.py` | keeps the answers, says what differs and why, judges Darling by them | nothing |
| `proving.py` | can a Mac's answers be relied on? | `recording.py` |
| `mac.py` | the commands `parallax mac ...` | all of these |

Four rules hold it together:

1. **`runs.jsonl` is the border.** Everything left of it may be replaced. A runner that uses a real mouse, compares pictures or asks a debugger writes the same format and gets the same judge.
2. **No part knows an application.**
3. **The explorer trusts little.** It runs inside of the thing that may be broken. So it writes its JSON by hand, uses its own thread to notice when the application hangs, and writes a function's name *before* trying it, so that a death has a name.
4. **Python's standard library only.** Whoever wants to help should be able to start within a minute.

## References

`references/VERSION-BUILD-KIND-PROCESSOR/`, for example `27.3.1-26C91-virtual-arm64`: one folder for each Mac that is different in a way that may matter.

- `about.json`: what the Mac said about itself (`who`), and for each suite a digest of its questions, how often they were asked, whether in a sandbox, the compiler, and the questions that weren't steady with all answers that came.
- `SUITE.tsv.xz`: a line for each question: its name or number, a tab, the answer. A program answers with `{"end": "exit 0", "out": "..."}`.

Only answers to the same questions are compared (the digest). `kind` is `virtual` or `native`. `simulated` is for tests, and never counts as a measure.

## Runs

One JSON object per line:

```json
{"app": "TextEdit", "version": "mine", "facts": {"menu File > New: goes on": true}, "causes": ["missing symbol: _foo"], "trouble": null, "complete": true}
```

- `facts`: what could be seen, and whether it held. A complete run that doesn't mention a fact says that it didn't hold.
- `complete`: false if the run was cut short. Then a fact that isn't mentioned counts as unknown, not as lost. Two exceptions: if the run mentions `X: goes on`, it tried X, and an effect `X: ...` that it doesn't mention wasn't seen; and if it mentions one fact `at the start: ...`, it looked at the start. Without them only successes of such a run would count.
- `causes`: words that are the same in every run, without addresses, times or process numbers. A cause that ends with "(in FUNCTION)" happened there.
- `trouble`: set if the run couldn't be judged at all. Such a run is listed and never counted.

## The explorer

`inside/explore.m` is a library of about 500 lines that macOS's loader, or Darling's, puts into the application (`DYLD_INSERT_LIBRARIES`). It waits for the event loop, takes down what the windows show, and then for each menu item and control: goes back to the first windows, does it, looks again, and writes the difference. It goes into windows that a function opens, one level deep. A dialog that holds the application is handled like any other window.

If the application dies, the explorer writes the signal and the calls that led there. The runner starts the application again and tells it what is done already, up to twelve times. The comment at the top of the file describes all variables and answers.

A few things follow from this design, and you should know them when you read a result:

- Each run gets an empty home folder, because applications remember their settings, and a run must not depend on the one before. What an application leaves elsewhere, in the shared folders of Darling's prefix for example, does stay.
- Functions are tried one after the other in the same process. One can change what the next one does. The order is always the same, so two versions stay comparable.
- Controls are pressed with `performClick:` and their kin. That a real mouse event reaches the button isn't tested.
- Digits are written as `#`, so that a clock isn't an effect. A wrong number goes unnoticed for the same reason.
- SwiftUI shows as the AppKit controls that it is made of, where it is made of any.

`cocoa.h` declares only what is used, from public documentation, so no Apple SDK is needed or included.

## Pictures

With `--pictures`, `run` keeps a picture of each application's windows, and `trial` always does. It is taken from the private X server once a second, and the one with the most to see is kept (the one that compresses worst). From it comes one fact, "draws something in its windows": at least one window in which more than one pixel in a hundred differs from the rest. An empty window is a common way to fail, and "opens a window" doesn't notice it.

## A Mac as the reference

The same explorer builds for both processors, and `parallax run` on a Mac uses the Mac itself. So you can record what an application does there, and hold a layer against it:

```sh
parallax run Some.app --version macos --record macos.jsonl                 # on the Mac
parallax compare macos.jsonl mine.jsonl --reference                        # anywhere
```

Expect noise: words, sizes and the names of private classes differ between versions of macOS without anything being wrong. Applications with a hardened runtime refuse foreign libraries on a Mac unless you sign a copy of them anew. This path has never been run on a Mac; see [STATUS.md](../STATUS.md).

## Adding to it

- **A cause:** a pattern in `causes.py` and a test. The hardest part is to leave out what differs from run to run.
- **A fact:** `Exploration.facts` for something the explorer can tell, `run` in `runner.py` for something visible from outside. Write it so that `true` is the good case.
- **A kind of control:** `kindOf`, `stateOf`, `usable` and `use` in `explore.m`.
- **Another layer:** a command with `{environment}` and `{executable}` in it, for `--layer`.
