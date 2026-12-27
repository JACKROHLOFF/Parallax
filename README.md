# Parallax

Parallax tests Mac apps running on Linux, finds what stops them, and measures whether a fix helped.

Status: Active, version 0.3.0. [STATUS.md](STATUS.md) lists what works, what is experimental and what is unproven.

**Pick your way in**

| You want to | Go to |
|---|---|
| find out why a Mac app doesn't run on Linux | [Run locally](#run-locally) |
| change Darling and see the effect in seconds | [The fast lab](docs/fast.md) |
| check or adopt a patch for Darling | [Research: 30 patches](research/README.md) |
| help for an hour, with or without a Mac | [CONTRIBUTING.md](CONTRIBUTING.md) |

![A report on two versions of Darling across 73 apps, shortened](docs/report.png)

## What it does

[Darling](https://www.darlinghq.org) is an open-source project that runs Mac software on Linux by rebuilding Apple's system libraries. Many apps still don't work on it. Parallax helps the people improving it answer four questions:

- **What should be fixed next?** It opens apps, tries their menus and buttons, and ranks the problems by how many apps share them.
- **Did the fix work?** It runs the old and new versions in turns, because apps don't behave the same way every time.
- **Which change broke it?** `bisect` finds the change even when the app only fails some of the time, where `git bisect` goes wrong.
- **How sure are we?** It says "open" when the evidence is too thin, and reports how likely it is that a breakage was missed.

The repository includes recorded runs of 73 apps on two versions of Darling. At least one run worked for 17 of them before and 36 after. Many of those apps had guided the fixes. On 60 apps kept aside, there was no gain that chance couldn't explain.

## How it works

Python's standard library, plus a small Objective-C library that is loaded into the app being tested.

```
apps ─┬─► survey ──► missing functions, ranked by how many apps need them
      └─► run ─────► runs.jsonl ─┬─► compare ──► better, harmful or open
                                 ├─► report ───► one page with pictures, to look at and share
                                 ├─► case ─────► one cause, written up for a fix
                                 └─► bisect ───► the change that did it
```

- **`runs.jsonl` separates running from judging.** Any tool that writes the format can use the same judge.
- **No app gets special treatment.** There are no app names or exceptions in the code.
- **It is tested with planted damage.** `calibrate` breaks a system function on purpose and checks that the change is noticed.

[docs/architecture.md](docs/architecture.md) explains each part and file format. [docs/evidence.md](docs/evidence.md) explains the judge and its error rates.

## Run locally

This part needs only Python 3.11 or newer:

```sh
git clone https://github.com/JACKROHLOFF/Parallax && cd Parallax
python3 -m unittest
python3 -m parallax compare examples/before.jsonl examples/after.jsonl --limit 5
python3 -m parallax report examples/before.jsonl examples/after.jsonl
python3 -m parallax case examples/after.jsonl --limit 10
```

`report` writes the page in the picture above, `report.html`: one file that you can open, attach or send.

To test apps yourself, install [Darling](https://docs.darlinghq.org/installing-software.html), `xvfb`, `clang` and `lld`.

> [!WARNING]
> Parallax presses every control it finds, including Delete, and Darling does not isolate apps from your files. Use a virtual machine or a separate user account with no real data. See [SECURITY.md](SECURITY.md).

```sh
# List what an app needs that this Darling lacks. Starts nothing.
python3 -m parallax survey --system /usr/libexec/darling Some.app

# Open an app, try its controls and record what happened.
python3 -m parallax run Some.app --version mine --record mine.jsonl --logs logs --pictures pictures --verbose

# Compare two builds of Darling.
python3 -m parallax trial Some.app Other.app \
  --before /opt/old/bin/darling --before-prefix ~/old \
  --after /opt/new/bin/darling --after-prefix ~/new --folder trial

# Which change broke it? Builds only the versions it needs to look at.
python3 -m parallax bisect Some.app --source ~/darling --good v1 --bad main \
  --build ./build.sh --layer /opt/new/bin/darling --folder search

# Check that a breakage in this app would be noticed.
python3 -m parallax calibrate Some.app --folder calibration

# Write up one cause for whoever fixes it.
python3 -m parallax case mine.jsonl --logs logs --cause "missing symbol"
```

`python3 -m parallax build examples/garden.m` makes a small app to practice on. `pip install .` adds a `parallax` command.

## Research: patches for Darling, open to adopt

[research/](research/README.md) has 31 small repairs for Darling, each with a test, a measured result and a list of what nobody has checked. They were written with AI. Darling wants a person behind each change who understands it and answers for it, so each patch is looking for one.

[research/differences/](research/differences/README.md) has 130 methods of Foundation that answer otherwise than macOS, each with a small test that macOS passes and Darling fails. Eleven of them end the program.

`parallax fast` checks such a patch in seconds, without building Darling:

```sh
python3 -m parallax fast setup --source ~/darling    # once, about three minutes
python3 -m parallax fast prove research/patches/document-init/change.patch
```

[docs/fast.md](docs/fast.md) says how it works and what it can't show.

## The lab: unfinished work, help wanted

[lab/](lab/README.md) holds the laboratory that Parallax comes from, published as it is. Parts of it are rough. There are about 160 bug reports, over 200 draft patches for Darling and thousands of answers of macOS to compare with.

If something in there interests you, open an issue and say which folder.

## Contributing

Most work needs neither a Mac nor Darling. [CONTRIBUTING.md](CONTRIBUTING.md) lists tasks from an hour to a research question.

- To recognize a new error message, add a pattern to `parallax/causes.py`.
- Run `python3 -m unittest` and `python3 examples/check.py` before opening a pull request.

---

[Apache 2.0](LICENSE). An independent project, not part of Darling and not connected with Apple. macOS is a trademark of Apple Inc.
