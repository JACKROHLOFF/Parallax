# Runtime: is the layer under every app right, does it hold, and how fast is it?

The other instruments ask about names, single answers of Objective-C classes and whole windows. This folder asks about what lies below: system calls, Mach, threads, signals, processes, memory, the Objective-C runtime under load, what a long session leaves behind, and what things cost. No Mac is needed for any of it: right is what POSIX, Apple's documentation or XNU's published source says, and Linux on the same computer is the floor for speed.

**Read `FINDINGS.md` first; `findings.json` is the same for programs.**

| What | Command (from this folder) | Takes | Stands in |
|---|---|---|---|
| 594 questions to the system's border | `python3 run.py kernel` | 20 s | `kernel/`, `baseline/kernel.json` |
| Which system calls, flags and flavours are empty or silently do nothing | `python3 kernel/surface.py SOURCE NEEDS` | 2 s | `kernel/surface.json`, `SURFACE.md` |
| Faults that show only under load: 9 storms and 11 small programs that show one fault each | `python3 run.py stress [NAME]` | 15 min, one: 1 min | `stress/`, `baseline/stress.json` |
| Darling's own tests of this layer, repeated, also with the computer busy | `python3 run.py native -n 5 --busy 6` | 45 min | `baseline/native.json`, with the reason (`why`) beside each failure |
| **Apple's own tests** of the kernel, libpthread, libdispatch, malloc, C library and notifications: about 1,100 in 400 programs, whose right answers Apple wrote down | `python3 apple/run.py build`, `run NEW.tsv [NAME ...]`, `say NEW.tsv` (what is wrong, grouped by cause), `compare OLD NEW` | build 3 min, run 15 min, one program: seconds | `apple/` |
| Price of 31 border crossings beside Linux's own, and of `compat/speed/basics.m` | `python3 speed/speed.py run NEW.json` then `compare OLD NEW` | 2 min | `baseline/speed-*.json` |
| What stays behind after thousands of rounds of 34 operations, in the program and in darlingserver | `python3 soak/soak.py run NEW.json` then `compare OLD NEW` | 5 min | `baseline/soak-*.json` |
| How the farm's apps end, hang and start, grouped by cause across apps and held against macOS | `python3 farm/health.py`, `--compare OLD NEW` | 1 s | `farm/` |

Every command ends with 1 if something is worse than the baseline, so a cycle can stop on it. A program that crashes or is stopped never counts as passed: each ends with the line `END` (`say.h`).

## Which Darling

`RT` (the installation, default `LAB/rt/cli`), `PREFIX` (its Mac folder: one for each build) and `LAB` (default `/srv/lab`). `RT_LAY=FOLDER` puts another installation in its place for one command, to hold a change against the state before it. Programs are built by `guest.sh build FILE`.

`lab.sh source configure build` makes a Darling from source on a machine that reaches only github.com and cache.nixos.org, in about 40 minutes on four processors: the command-line half, with no windows, WebKit or Swift. About 40 parts can't be built there (Kerberos and what hangs on it, `hdiutil`, some of the server's own tests); `build` lists them, leaves them out and installs the rest. Darling's nightly server and swift.org were closed to the machine this was written on; where they are open, `cloud/new.sh` makes the whole lab and these tests run on its parts with `RT` set to it (not tried).

## Apple's tests (`apple/`)

They come with the sources Darling is made of, but need Apple's `darwintest`, which isn't open. `apple/include/darwintest.h` and `apple/dt.c` are ours and do what the tests ask of it: names and limits, tests that ask for root or for a setting of the environment (the program starts itself again with it), halves in processes of their own, also under a real launchd. Tests run as an ordinary user in a Mac folder of their own; those that ask for root run in a second one. `LIMIT` (seconds for one test), `JOBS`, `RT_LAY` as for the others; a run that was cut off goes on with the same command. `ALL=1` also runs `apple/not-asked.txt`, tests of things no app can reach. **Don't set `PREFIX` to a folder another user's Darling uses.**

Before you believe a failure, read the test: some expect an Apple kernel for development, a real disk or a Mac's own files. Many of the first run's failures were faults of our own `dt.c`, not of Darling's.

## When something is repaired

1. Run the program that shows it, as often as `run.py stress` asks: after a fault that came 3 times in 5, four clean runs are needed before it may be called repaired, after one in 20 it is 59.
2. `run.py kernel --write` (or `stress --write`) makes the new state the baseline. Commit both together.
3. Mark it in `findings.json` (`"state": "repaired"`), with the commit.

## Rules for new questions

A `CHECK` needs a source for the right answer, named beside it. What only a Mac can judge is a `note`; the way to ask one is `compat/asked`. One group of questions that crashes must not cost the others: each runs in a child of its own.

## For the bug report's tester

`windows/README.md`: the unfinished build with windows and how to go on. `windowless/`: Darling's own test tools without a screen. `bugs-tools/`: what wrote the results into the bug files. `evidence/bugs-2026-12-25/`: what the runs behind those results printed.
