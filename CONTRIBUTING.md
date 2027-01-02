# Taking part

Reports, doubts and measurements are as welcome as code. If a number in this repository looks wrong to you, that is the best kind of issue.

## Set up

```sh
python3 -m unittest                # under a minute
python3 examples/check.py          # the numbers in the documents, from the recordings
```

There is nothing to install. The tests make their own Mach-O files, and a stand-in takes the place of an application with the explorer in it, so neither macOS nor Darling is needed for most work. With `clang` and `lld` installed they also build the explorer. If you have Darling, `examples/garden.m` is a small application to try things on.

## Good places to start

**An hour**
- Pick a patch in [research/](research/README.md), read it and try to prove it wrong. If you have a Mac, run its test there, too.
- Pick one of the 130 tests in [research/differences/](research/differences/README.md) and say whether what it shows matters to a real application. Nobody has judged that yet.
- Pick a report in [lab/bugs](lab/bugs/README.md) and see whether it still happens on the newest Darling.
- `causes.py`: run an application that fails, and add a pattern for a message that isn't recognized yet.
- `survey.py`: show the readable form of Swift names (`swift-demangle`, if it is there).
- Run `survey` or `run` on an application that you use, and report what surprised you.
- **Run the explorer on a Mac and tell us what happens.** Nobody has yet.
- **Make a macOS machine with `parallax mac make` and tell us what `parallax mac prove` says.** Nobody has yet, either: [docs/macs.md](docs/macs.md).

**A weekend**
- Take a folder of [lab/](lab/README.md) further.
- Bring one of the drafts that no longer fit ([lab/PATCHES.md](lab/PATCHES.md)) to the newest Darling and prove it with `parallax fast prove`.
- Adopt a patch from [research/](research/README.md) and take it to Darling under your own name.
- When an application dies in a window that the explorer opened again, go on with the next function instead of stopping.
- The explorer: context menus, drag and drop, text typed as key events, a second level of windows.
- Real mouse and key events from outside (XTest) as another way to press things, and a list of what differs.
- Does a window say that the application can't run? That needs a rule, and would close a real hole.
- `bisect` for two guilty changes instead of one.
- Wayland.

**Research**
- Judge facts that share a cause together instead of one by one.
- When is a difference from macOS a fault, and when only a difference? A rule for this would make every Mac a reference.
- From a crash to the gap behind it. The innermost calls are often far away from the reason.
- Does repairing the most shared cause help *unfamiliar* applications more than repairing a random one? Nobody knows. An experiment that says no would be a real result.

## Rules

- **No special cases for applications**, here or in what you suggest to Darling.
- **Never report success for something that wasn't done or wasn't seen.**
- **Nothing from Apple goes in here**: no binaries, headers, disassembly, or excerpts of documentation. Asking a public function on a Mac what it does is fine; write down the question, the answer and the version.
- **No personal data in logs and recordings.** They hold window texts and paths. Read them before you attach them.
- A change to the judge comes with its error rates before and after (`examples/rates.py`), a change to the explorer with a `calibrate` run.
- Four spaces, lines up to about 200 characters, and comments that say why, not what.
- If a language model wrote part of a change, say so. You answer for it and explain it in your own words.

By contributing you agree that your work is licensed under [Apache 2.0](LICENSE).

Repairs of Darling itself belong to [Darling](https://github.com/darlinghq/darling), under its rules.
