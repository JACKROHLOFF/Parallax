# Parallax

[![tests](https://github.com/JACKROHLOFF/Parallax/actions/workflows/tests.yml/badge.svg)](https://github.com/JACKROHLOFF/Parallax/actions/workflows/tests.yml)

Parallax is a set of tools for improving [Darling](https://www.darlinghq.org), the open-source project that runs Mac software on Linux. It doesn't run Mac apps itself. Darling does that, and many apps don't work on it yet.

## Valuable now: the fast lab

**See where Darling differs from macOS, without a Mac and without building Darling.**

The fast lab runs Darling's own Foundation and AppKit as an ordinary Linux program, and holds them against what macOS answered to 33,000 calls. This is what it says about one class:

```
$ python3 -m parallax fast calls foundation NSMutableString
...
-[NSMutableString deleteCharactersInRange:]  6 of 10 calls differ
  receiver = [NSMutableString stringWithString:@"Hello World"]
  [receiver deleteCharactersInRange:NSMakeRange(2, 1000)]
    macOS    raises NSInvalidArgumentException
    Darling  ends (SIGSEGV)
...
```

So Darling crashes there, and macOS raises an ordinary exception. Repair it in Darling's source and run the same line again: seconds later you see whether macOS agrees.

| | Fast lab | Complete Darling |
|---|---|---|
| Ready for work on Foundation and AppKit | after **3 minutes** | after 16 minutes if a nightly build is installed, after about 70 if you build everything |
| What macOS answers | **33,000 calls**, recorded | you need a Mac |
| From an edit to the answer | 4 to 6 seconds | 5 to 9 seconds, once it is built |
| Does a repair do what it says? | one command, about 20 seconds | by hand |
| Kernel interface, services, a real screen | **missing** | there |

<sub>Measured on one cloud computer with 12 processors. [docs/fast.md](docs/fast.md#compared-with-a-complete-darling) says how.</sub>

**Can you trust it?** In 99 of 100 calls it gives the same answer as a complete Darling built from the same source ([33,162 calls, asked on both sides](examples/same-answers/README.md)). The rest is mostly dates and fonts, where the lab uses your computer's libraries, and file types, which it doesn't know. So try a finished repair in a complete Darling, too.

### Try it

You need Ubuntu 24.04 on an Intel or AMD computer.

```sh
git clone https://github.com/JACKROHLOFF/Parallax && cd Parallax

# Darling's source code, 8 GB. Skip this if you have it.
git clone --depth 1 --recurse-submodules --shallow-submodules --jobs 8 \
  https://github.com/darlinghq/darling ~/darling

# Once, 3 to 6 minutes. It first says what is missing on your computer.
python3 -m parallax fast setup --source ~/darling

# Where does Darling answer differently? For one class, or for all of Foundation.
python3 -m parallax fast calls foundation NSMutableString
python3 -m parallax fast calls foundation
```

Four ways to go on:

- **[Run a repair campaign](docs/fast.md#accumulate-repairs-with-an-agent).** Give a coding agent a call budget. Parallax picks repeatable failures, carries successful edits into later attempts and verifies the combined patch before handing it back for review.
- **Repair something.** [130 tests](research/differences/README.md) show a difference each, and macOS passes them all. Pick one, repair the method in `~/darling`, and run the test until it says `ok`:
  `python3 -m parallax fast run research/differences/tests/nsstring-substring-from-index-macos.m`
- **Take over a repair.** [31 small repairs](research/README.md) wait for somebody who understands them and offers them to Darling. Most can be checked with one command:
  `python3 -m parallax fast prove research/patches/document-init/change.patch`
- **Try your own program:** `python3 -m parallax fast run mine.m`. If it crashes, you get Darling's function names.

[docs/fast.md](docs/fast.md) has all commands and the limits.

## Where it stands

*December 2026, version 0.3.0*

**In short: the fast lab is useful today. The larger hope, more Mac apps that work, hasn't come true: our repairs haven't carried over to other apps.** Of the apps that we had studied, twice as many work with our repairs. Of those that nobody had looked at, hardly any more do.

| What | State | What we know |
|---|---|---|
| The fast lab | **Works** | See above. Ubuntu 24.04 on Intel or AMD only |
| Tell whether a change helped, although apps don't behave the same every time | **Works** | It found all 3 faults that we planted in a small app, and raised no alarm without one. To be sure, it needs at least 8 runs on each side |
| See what stops an app | **Partly** | It names missing functions, error messages and the place of a crash. If an app just shows nothing, it can't say why |
| [130 tests](research/differences/README.md) that macOS passes and Darling fails | **Ready to use** | Written by a program, then checked on a Mac and in a complete Darling. Nobody has judged yet which of them matter |
| [31 small repairs](research/README.md) for Darling | **Waiting for a person** | 29 pass their own test, and macOS passes it too. Darling changes daily, so some need an update first: 3 did on 28 December. None has been offered to Darling, which wants a person behind each change who understands every line |
| Let an AI repair Darling on its own | **Experiment** | It repaired [10 of 11 small cases](examples/exam/README.md) that came with a test, and rightly left the last one alone. In an earlier trial without such tests, 2 of 8 went well |
| Get apps running that nobody has studied | **Not achieved** | No more gain than chance would give, see below |
| Save a developer time | **Unknown** | We measured the computer's time, not a person's. We don't know of anybody outside the project who has used it |

[STATUS.md](STATUS.md) has the evidence behind each line, including what went wrong.

### What stands in the way

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/gain-dark.svg">
  <img src="docs/gain-light.svg" width="520" alt="Apps that work before and after the repairs. 73 apps, many of which guided the repairs: 17 before, 36 after. 51 apps that nobody had looked at: 27 before, 28 after. The same 51 in a second round: 29 before, 31 after.">
</picture>

We repaired Darling for some days and ran the same apps before and after. "Works" is a low bar here: the app starts, shows something and doesn't crash. These repairs aren't part of Darling.

- **Adding what was missing helped.** Of the 56 apps in the first group that didn't work before, 16 reported a missing library or function. Of the 37 that still don't work, 4 do.
- **What is left is harder.** Nothing is reported missing, and still the app ends, or shows an empty window or none at all. Most apps stop for a reason of their own: in one sample, 24 of 32 had a cause that no other app shared. So a repair for one app rarely helps the next.

More small repairs of this kind make Darling more correct, but we have no evidence that they get more apps running. **What should come next is open.**

One question we can't answer ourselves: does the fast lab save time for somebody who works on Darling? If you try it, [tell us](https://github.com/JACKROHLOFF/Parallax/issues/new/choose), also if it was no use.

## Does a patch restore an application action?

[Try a repair cycle](docs/cycle.md) with the Garden recordings. Here the question is whether pressing Clear brings up a confirmation again. This runs offline and creates a fresh evidence folder.

```sh
python3 -m parallax cycle --reference examples/planted/0-before.jsonl \
  --recorded examples/planted/3-after.jsonl --candidate examples/planted/3-before.jsonl \
  --folder garden-review
```

The same command can try a patch or ask a coding agent for one, build in a temporary checkout and alternate the old and new layers. This is experimental. The live loop has been exercised with stand-ins. A successful replay alone says nothing about a new repair.

## The other tools

### What stops an app? Did a change help?

You need Linux with [Darling](https://docs.darlinghq.org/build-instructions.html), Python 3.11 or newer, `xvfb`, `clang` and `lld`. We have tried this with a Darling built from source, not yet with one of its nightly builds.

> [!WARNING]
> Parallax presses every control it finds, including Delete, and Darling does not isolate apps from your files. Use a virtual machine or a separate user account with no real data. See [SECURITY.md](SECURITY.md).

```sh
# What does an app need that this Darling lacks? Starts nothing.
# (A Darling that you built yourself is in /usr/local/libexec/darling.)
python3 -m parallax survey --system /opt/darling/libexec/darling Some.app

# Open an app, try its menus and buttons, and record what happened.
# To practice, first make a small app: python3 -m parallax build examples/garden.m
python3 -m parallax run Some.app --version mine --record mine.jsonl \
  --logs logs --pictures pictures --verbose

# List what went wrong, or write up one cause for whoever repairs it.
python3 -m parallax case mine.jsonl
python3 -m parallax case mine.jsonl --logs logs --cause "missing symbol"

# Did a change help? Runs two versions of Darling in turns until the answer is clear.
python3 -m parallax trial Some.app Other.app \
  --before /opt/old/bin/darling --before-prefix ~/old \
  --after /opt/new/bin/darling --after-prefix ~/new --folder trial

# Which change broke it? Builds only the versions that it needs to look at.
python3 -m parallax bisect Some.app --source ~/darling --good v1 --bad main \
  --build ./build.sh --layer /opt/new/bin/darling --folder search

# Would a fault in this app be noticed at all? Plants some on purpose.
python3 -m parallax calibrate Some.app --folder calibration
```

### Look at a recorded example

This part needs nothing but Python 3.11 or newer. It uses the recorded runs of the 73 apps from above.

```sh
# Writes report.html, a page to look at.
python3 -m parallax report examples/before.jsonl examples/after.jsonl

# The same in words.
python3 -m parallax compare examples/before.jsonl examples/after.jsonl --limit 5
```

![The start of report.html: 17 of the apps worked at least once before, and 36 after](docs/report.png)

*The start of `report.html`. Its "Better" speaks for these 73 apps, not for others.*

## How far each command has been tried

| Command | So far |
|---|---|
| `fast setup`, `fast run`, `fast prove`, `fast calls` | Work. GitHub repeats the patches' tests each week on the newest Darling |
| `survey`, `run`, `case`, `report`, `compare`, `trial`, `calibrate` | Work, on Linux with Intel or AMD processors. `run` has never been tried on a Mac or on ARM, and `trial` only with one version of Darling, whole and damaged on purpose |
| `fast find`, `fast confirm` | New. Used for one round, on Foundation: that made the 130 tests |
| `fast failing`, `fast repair` | Experiment. A test that fails there isn't always a fault of Darling's |
| `bisect` | Right in simulation. Hasn't found a change in Darling's real history yet |
| `repair` | Experiment. Has never carried a real repair through |

## Find your way around

- [research/](research/README.md): the 31 repairs, each with what nobody has checked yet, and the 130 tests.
- [docs/architecture.md](docs/architecture.md): the parts and the file formats. [docs/evidence.md](docs/evidence.md): how Parallax decides, and how often it is wrong.
- [lab/](lab/README.md): the workshop that Parallax comes from, rough and unfinished, with about 160 bug reports, over 200 draft changes to Darling and 33,000 recorded answers of macOS.
- [CONTRIBUTING.md](CONTRIBUTING.md): tasks from an hour to a research question. Most need neither a Mac nor Darling.

## How it was made

An AI wrote most of the code and the text, directed by the project's owner. Tests and the measurements above are what checked it; nobody else has reviewed it yet. Some of what we had published turned out wrong and was corrected, and [STATUS.md](STATUS.md) says what.

---

[Apache 2.0](LICENSE). An independent project, not part of Darling and not connected with Apple. macOS is a trademark of Apple Inc.
