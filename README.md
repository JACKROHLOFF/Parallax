# Parallax

Parallax finds out what a macOS compatibility layer still lacks, names what stops an application, and judges fairly whether a change helped.

[Darling](https://www.darlinghq.org) runs macOS programs on Linux by reimplementing Apple's libraries: thousands of classes, tens of thousands of functions, and every application uses a different part of them. Two questions decide how fast such a project moves, and both are usually answered by feeling:

- **What should be repaired next?** Parallax starts applications, tries every menu item and control by itself, and ranks what stops them by how many share it.
- **Did the repair help, and what did it break?** Applications don't behave the same every time. Parallax runs both versions in turns until the evidence carries a verdict, and says "open" when it doesn't.

It is an independent project, not part of Darling. It works with anything that starts a macOS program with a command, a Mac included.

## Try it in a minute

You need Python 3.11 or newer, and nothing else, for this part.

```sh
git clone https://github.com/JACKROHLOFF/Parallax && cd Parallax
python3 -m unittest
python3 -m parallax compare examples/before.jsonl examples/after.jsonl --limit 5
python3 -m parallax case examples/after.jsonl --limit 10
```

The third line judges recorded runs of 73 real applications on two versions of Darling, the fourth lists what still stopped them. [examples/](examples/README.md) says where the recordings come from.

## Use it with Darling

Install [Darling](https://docs.darlinghq.org/installing-software.html), and `xvfb`, `clang` and `lld` from your distribution. The explorer is built from source on your computer; no Apple SDK is needed.

> [!WARNING]
> Parallax presses everything it finds, "Delete" included, and Darling is not a sandbox: a macOS program there reaches your files. Use a virtual machine or a user of its own, and no real data. See [SECURITY.md](SECURITY.md).

```sh
# What does an application need that this Darling doesn't have? Starts nothing, takes seconds.
python3 -m parallax survey --system /usr/libexec/darling Some.app

# Start it, try every menu item and control, write down what each one did.
python3 -m parallax run Some.app --version mine --record mine.jsonl --logs logs --verbose

# Two builds of Darling against each other, in turns, until the judge is sure.
python3 -m parallax trial Some.app Other.app --before /opt/old/bin/darling --before-prefix ~/old --after /opt/new/bin/darling --after-prefix ~/new --folder trial

# Would these applications notice a breakage at all? Darling against itself, whole and with planted damage.
python3 -m parallax calibrate Some.app --folder calibration

# Write up the most shared cause for whoever repairs it.
python3 -m parallax case mine.jsonl --logs logs --cause "missing symbol"
```

No application at hand? `python3 -m parallax build examples/garden.m` makes a small one. `pip install .` gives you the command `parallax`.

This is what a run of Darling's own TextEdit looks like (shortened):

```
TextEdit 1/2: 539 of 539 facts hold
    + menu File > Open…: shows window 'Open'
    + menu File > Open…: shows button Cancel in window 'Open'
    + menu File > Close: no longer shows window 'Untitled'
    ...
    exception NSInvalidArgumentException: (__NSCFConstantString/hasPrefix:): nil argument (in menu Edit > Complete)
    not implemented: -[NSTextView copyRuler:] unimplemented in .../NSTextView.m
```

Nobody told it what TextEdit is. The exception is a real fault in the Darling build it ran on.

## What is different here

- **"Can't tell" is an answer.** Three runs never convict: a loss is called one only when the runs carry it, and every report ends with how likely a breakage was missed. The error rates are [measured](docs/evidence.md), not promised.
- **It is tested with damage.** `calibrate` makes a method of the system do nothing and asks whether that is noticed. In the [recorded calibration](examples/README.md), three of three planted breakages were found, and nothing was reported when nothing was planted.
- **A cause that is gone counts, even if the application still fails.** Behind the first gap usually stands a second one. Without this, most real progress looks like nothing.
- **No application is special.** There is no list of names, scripts or exceptions. A tool that knows its subjects measures its own memory.
- **Nothing is dropped in silence.** What couldn't be measured is listed as such, never as a pass or a failure.

## What it can't do

It sees that a function did something, not that it did the right thing; for that, hold it against [a recording of a Mac](docs/architecture.md#a-mac-as-the-reference), which is new and unproven. It presses controls through the system's own methods, not with a real mouse. It sees little inside of web pages and drawn canvases. And it doesn't repair anything by itself: `parallax repair` lets a coding agent try, as an experiment with modest results so far. [STATUS.md](STATUS.md) separates what works from what nobody has shown.

## Read on

- [STATUS.md](STATUS.md): what works, what is an experiment, what is unknown, with numbers
- [docs/architecture.md](docs/architecture.md): the parts, the formats, and how to add to them
- [docs/evidence.md](docs/evidence.md): how the judge decides, and how often it is wrong
- [CONTRIBUTING.md](CONTRIBUTING.md): work of every size; most of it needs neither a Mac nor Darling

Licensed under [Apache 2.0](LICENSE). macOS is a trademark of Apple Inc.; this project has no connection with Apple.
