# macOS as the measure, in many versions

Darling's answers are only right or wrong against macOS's, and macOS doesn't always answer alike: what 15 said, 27 may not say any more. `parallax mac` asks several versions the same questions, finds out what depends on the version, and hands Darling's repair only the questions whose answer is settled.

> **Not tried on a Mac yet.** This was written on a Linux computer. [The last section](#what-has-been-checked-and-what-has-not) says what was checked there, and how, and what only a Mac can show. Until `parallax mac prove` has said yes on your Mac, take everything about virtual machines as untested.

## In short

On a Mac with an Apple processor, with Python 3.11 or newer (the one that Apple ships is older) and `xcode-select --install`:

```sh
python3 -m parallax mac doctor                     # is everything there?
python3 -m parallax mac make 27 --rosetta          # one machine, from Apple's own image (13 to 26 GB). Nothing to click
python3 -m parallax mac prove macos-27.3.1         # can its answers be relied on?
python3 -m parallax mac sweep 14 15 26 27 --rosetta   # the rest: makes what is missing, asks, compares. Goes on where it was interrupted
```

`references/REPORT.md` then says what differs, and `references/` holds the answers, for everybody who has no Mac. Commit that folder.

`--rosetta` matters for Darling. Its programs are Intel ones, and an Apple processor answers some questions otherwise (numbers without an integer, for example). Rosetta isn't part of macOS, so the machine gets a network for one start while it is made, and you accept Apple's licence for it. Without the option only the answers of Apple's processor are recorded.

Count on about 35 GB for each machine, and 25 more while it is made. They lie in `~/.parallax/macs` (`PARALLAX_MACS` names another place). If you use Time Machine, leave that folder out: `tmutil addexclusion ~/.parallax/macs`.

## What can be asked

| Suite | Questions |
|---|---|
| `foundation`, `appkit` | 15,554 and 17,664 generated calls: [lab/compat/calls](../lab/compat/calls). The same ones that `fast calls` puts to Darling |
| `asked` | the 116 programs in [lab/compat/asked](../lab/compat/asked) |
| `differences` | the 130 tests in [research/differences](../research/differences/README.md), with their sealed calls |
| a folder or a file | programs of your own (`.m`, `.c` with a `main`). What they need stands in a comment at the top: `// CFLAGS: -framework AppKit` |

Every program is built once and for macOS 11, and each Mac gets that same file, so a difference can't come from the compiler. It starts in an empty folder that is its home, too, with the same language, time zone and surroundings everywhere, and is asked three times (`--rounds`). What doesn't answer alike each time is kept apart and never counts as a difference.

## What differs, and why

```sh
python3 -m parallax mac differences                         # everything that was recorded
python3 -m parallax mac differences calls-foundation --json differences.json
```

Two Macs can differ in more than macOS's version: virtual or native, the processor, the sandbox, the language, the time zone. So a difference is put down to one of these **only if two Macs differ in that alone**, and in the answer. If a virtual 15 and a native 27 disagree, that is called unclear, and the report names what would settle it: a virtual 27, say.

## Darling against all of them

```sh
python3 -m parallax fast calls foundation          # Darling's answers, from the fast lab. No Mac needed from here on
python3 -m parallax mac judge foundation           # which are wrong by every version, which only by some
python3 -m parallax mac judge foundation --like 15 # if Darling should be like one of them
```

| | |
|---|---|
| wrong | every version gives the same answer, Darling another. Begin here |
| right for some | as some versions do. No fault, before somebody decides which one Darling should be like |
| wrong for all | the versions differ, and Darling gives none of their answers |
| right on a virtual Mac only | the native one says something else |
| no measure | not steady, unclear, or a matter of the Mac and not of macOS |

And the repair, which then never sees a question that macOS itself disagrees about:

```sh
python3 -m parallax fast find foundation --references references --out cases     # tests, only from calls that are settled. --like 27: that version counts
python3 -m parallax fast confirm cases --on macos-15.6.1 macos-27.3.1            # on the Mac: each has to pass on all of these
python3 -m parallax fast repair cases/SOMETHING.json --agent '...'
```

`fast repair` takes a case only if a Mac has passed it. With `--on` that means: all of them have, as an Apple program and, where there is Rosetta, as an Intel one. A test that passes on one version and fails on another "depends on the version" and isn't handed out.

## Native Macs

The same commands, the same files, and never the same name: a native Mac's answers stand in `27.3.1-26C91-native-arm64`, a machine's in `27.3.1-26C91-virtual-arm64`.

```sh
python3 -m parallax mac add mine --here                         # this Mac
python3 -m parallax mac add old --ssh me@old-mac.local          # another one, with a key
python3 -m parallax mac record differences foundation --on mine old
```

- **What a Mac is, it is asked.** macOS says itself whether there is a hypervisor below it, and the model has to agree. A virtual machine that is registered as a native Mac is refused, and so is Darling, and so is anything else.
- **On a Mac that somebody uses, every program runs in a sandbox** without a network and without writing outside of its folder. Questions that need the desktop (`appkit`) aren't asked there at all. An installation that is only for this, on a second volume or a second Mac, can say `--spare`: then it is treated like a machine that is thrown away. Never say that of a Mac with your files on it.
- Your name and your home folder are taken out of every answer before it is written down.

## A machine that is there already

If you have a macOS machine in some other tool that can run a command in it, it can be asked without being made anew:

```sh
python3 -m parallax mac add lab --virtual --spare --begin 'START IT' --end 'THROW IT AWAY' --command 'RUN-IN-IT {script}'
```

`{script}` is where the shell script goes, as one word; its input is passed on. `--spare` only if it is a copy that is thrown away afterwards.

## How a machine is made

`machines.py` does it in four stages, and goes on at the last one that was reached:

1. **installed**: Apple's restore image, from Apple's server, checked against the SHA-256 in [images.json](../parallax/inside/images.json), then installed with Apple's Virtualization framework. `--image FILE` takes one that you have.
2. **started**: once, until its disk is quiet. macOS unpacks itself.
3. **planted**: the machine is off, its data volume is mounted on your Mac, and a small program of ours is put there ([agent.c](../parallax/inside/agent.c)). No administrator's password is needed.
4. **prepared**: [prepare.sh](../parallax/inside/prepare.sh) runs in it: a user who is signed in at every start, the same language and time zone in all versions, no Setup Assistant, no updates.

The result is never started again. Each use gets a copy, which costs no room until it changes (APFS), has no network, and is thrown away. So every suite meets the same fresh Mac. Two can run at a time; Apple's licence and its framework allow no more.

There is no network between your Mac and the machine either. Questions go over the direct line that the framework offers (vsock), through two socket files that only you can open.

`parallax mac look NAME` shows a copy's screen, also of a machine that didn't get finished. `parallax mac exec NAME -- COMMAND` runs something in a copy.

## What has been checked, and what has not

Checked on Linux, and repeatable there (`python3 -m unittest`):

| | How |
|---|---|
| The agent inside the machines | the real program, over a socket file: codes, signals, time limits, megabytes both ways, 64 at once, what it leaves running |
| The program that holds a machine ([machine.m](../parallax/inside/machine.m)) | builds for both processors without Apple's SDK. Each class, method, type and constant it uses agrees with [objc2](https://github.com/madsmtm/objc2)'s translation of the public SDK. **It runs**, on Darling's Foundation in the fast lab, with a played framework and the real agent: installs, starts, answers, shuts down, fails in so many words |
| The four stages, their order, going on after a failure, two at a time, copies | with played commands of macOS's (`hdiutil`, `diskutil`, `cp -c`) |
| `prepare.sh` | the real script with played commands. Its form of the password for signing in matches a known example |
| Comparing and judging | differences of each kind were planted, in up to twelve Macs at once; exactly those came out, each with its cause |
| From the question to the report, on several "versions" | played Macs, with differences planted in programs and in generated calls |
| `fast find` and `mac judge` with two versions | on Darling's real answers to 15,335 calls and a second version made from the recorded one, with 20 planted changes: all 20 found, none of them in the 190 tests that were drawn |

Waiting for a Mac. `doctor`, `make` and `prove` go through these in this order, and say which one fails:

| | If it fails |
|---|---|
| Building and signing our program there; the framework accepts it | `doctor` says why |
| **Does Apple still let older versions be installed?** An installation asks Apple's server, and we don't know whether it says yes to each version in the list for a virtual Mac | the error is Apple's own. Take the newest of that version, or an image that you have |
| The disk can be mounted and planted in each version from 13.4 on | stage "planted" |
| The first start, the sign-in and the absence of questions in each version. We know these steps from macOS 27 only; 13 to 26 were written from public descriptions | `parallax mac look` shows what the machine is waiting for |
| Rosetta in a machine | make it again without `--rosetta` |
| The sandbox on a native Mac with these programs | `prove` on that Mac |
| **Any recording by `parallax mac` itself.** The only answers of macOS in this repository are still those from before: 27.3.1, one virtual machine, Apple's processor, asked once | |

Macs with an M4 once couldn't run machines older than macOS 13.4, whatever the tool ([an account of it](https://eclecticlight.co/2024/11/14/m4-macs-cant-virtualise-older-macos/)). So the list begins there.

What this doesn't do: whole applications with the explorer, and pictures of them. `parallax run` has its own way to use a Mac ([architecture.md](architecture.md#a-mac-as-the-reference)).
