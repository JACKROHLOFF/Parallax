# The lab: work in progress, and help is welcome

Parallax itself (the folder above) is small, tested and documented. This folder is where it comes from: the working laboratory of a project that repairs [Darling](https://www.darlinghq.org) so that Mac applications run on Linux. **It is published as it is.** Much of it is unfinished, tied to the computers it was made on, and hard to read. It is here because several ideas in it are worth more than their present state, and somebody may want to carry one further.

What to expect:

- **Paths and names of our setup** (`/srv/lab`, `/srv/parallax/lab`, `MACLAB_...`) stand in many programs. They were put in place of the real ones for this copy, so few programs outside of the first table run without changes.
- **Dense code, few comments, hardly any tests.** Most of it was written by language models that the project's owner directed. Nobody else has reviewed it.
- **Numbers in the documents** were measured in the laboratory, on the date they name, with a Darling that carries our changes. Unless this page says otherwise, nobody repeated them on an unmodified Darling.
- **Text that speaks of things that aren't here.** Some documents and programs name recordings, branches or folders that stay private; see the end of this page.

## Start here

| Folder | Idea | State |
|---|---|---|
| [`parallel/bare`](parallel/bare/README.md) | **Darling's Foundation and AppKit as an ordinary Linux process**, without building or installing Darling. Change a line, compile it, ask it: seconds instead of a build | **runs with unmodified Darling** (27 December 2026): ready in 2 minutes 17 seconds, and then under 2 seconds from an edit in Foundation to the answer of a test. x86-64 only, tried on one computer |
| [`parallel/trace`](parallel/trace/README.md) | **Which tests can a change affect?** Notes the functions that each test runs through, compares machine code before and after, and runs only what matters | worked in the lab, needs `bare` |
| [`compat/calls`](compat/calls), [`compat/asked`](compat/asked) | **What does macOS answer?** Some 33,000 generated calls to Foundation and AppKit and about a hundred small programs, with the answers of macOS 27.3 (`macos/`, `*.macos`) | the answers are complete; running them is easiest through `bare/calls.sh` |
| [`parallel/laws`](parallel/laws/README.md) | **When does macOS call an application back, and in which order?** 1,151 rules in `laws.tsv` | each line is a lead, not a proof |
| [`bugs`](bugs/README.md) | **About 160 reports of what Darling does otherwise**, one file each, many with a test. `INDEX.md` ranks them | written on 25 December 2026; some are repaired upstream by now, so check first |
| [`darling-ready`](darling-ready) | **Nine small changes** that were tested on an unmodified Darling of 27 December 2026: each has a test that fails without it and passes with it | being prepared for Darling; not sent when this was written |
| `*.patch` | **Over 200 changes to Darling** from two weeks of repairs: `parallel/lead/patches` is the main line, `upstream/` has larger packages | see below |

Further in:

| Folder | Idea | State |
|---|---|---|
| [`parallel/causes`](parallel/causes/README.md) | makes each condition and value in Darling's source switchable while it runs, and searches for the switch that turns a wrong answer right | the search ran; the part that writes repairs never did when its notes were written |
| [`parallel/player`](parallel/player/README.md) | plays what an application said to macOS against Darling, without the application | needs recordings that can't be published; bring your own |
| [`parallel/eval`](parallel/eval/README.md) | one gate for each change, with planted bad changes that it has to refuse | tied to `bare` |
| [`factory-next/reconstruction`](factory-next/reconstruction/README.md) | the loop that goes from a failing application to a tested repair by itself | **weak**: 8 cases, 6 changes, 2 clean successes, no unfamiliar application made to work |
| [`factory-next/intelligence`](factory-next/intelligence/README.md) | finds causes by experiment instead of comparison | research |
| `factory-next/reconstruction/pen` | runs strangers' applications walled in, with a clock that jumps over all waiting | worked in the lab |
| [`parallel/shaders`](parallel/shaders/README.md), [`parallel/engines`](parallel/engines/README.md), [`parallel/services`](parallel/services) | Metal shaders to SPIR-V; web engines inside applications; calendars, contacts, speech and other services on a Linux desktop | parts work, none finished |
| [`runtime`](runtime/README.md), [`workflows`](workflows/README.md), [`ui-research`](ui-research/README.md), [`discovery-audit`](discovery-audit/README.md) | questions to the kernel boundary, everyday tasks, windows, and which failures our own measures miss | test collections, usable one by one |
| [`mac-suite`](mac-suite/README.md), `farm`, `cloud`, `compat`, `factory` | the machinery: sandbox, explorer, application farm, build scripts, survey of needs, generators of frameworks | bound to our setup |

## Try the fast lab

On Ubuntu 24.04, with `clang`, `cmake`, `g++`, `python3`, `libfreetype-dev`, `libdbus-1-dev`, the development files of ICU, libxml2, libpng, zlib, SQLite and fontconfig, and a copy of Darling's source with its submodules:

```sh
cd lab/parallel/bare
export TREE=~/darling WORK=~/bare-work     # Darling's source, and a folder for the objects (about 1 GB)
./new.sh                                   # once
./run.sh some-test.m                       # any program that uses Foundation or AppKit
. ./env.sh; python3 cc.py Foundation_obj   # after a change: compiles what changed
./calls.sh foundation                      # 15,554 calls, compared with the answers of macOS
```

`new.sh` may repair a few known places in the source that it is given, so give it a copy. If CMake stops at a part that you don't have, name the parts to configure: `COMPONENTS=cli,dev_gui_common,dev_gui_frameworks_common,dev_gui_stubs_common,gui_frameworks,gui_stubs`. That is how it was tried. libdbus was missing there, so five of 1,808 files didn't compile.

**What it said about unmodified Darling on that day:** of 12,975 comparable answers of Foundation 7,534 were those of macOS (58 %). The calls are generated, so many are odd ones that no application makes; a list of leads, not a mark.

**An example.** Parallax saw TextEdit crash after its Print panel. `workflows/tests/print-with-another-text.m` ends the same way here, and passes with `workflows/repairs/11-text-view-follows-its-text.patch`: about ten seconds of compiling, no build of Darling. Whether that also repairs TextEdit in a whole Darling is still to be seen.

What it can't show: anything that needs the kernel, a server or a real screen. A repair that works here still has to be tried in Darling.

## Where help would count most

1. **Make `parallel/bare` easy to use with today's Darling**, and bring it into Parallax as a command. A developer who can check a change in seconds repairs more.
2. **Go through `bugs/`**: does it still happen on the newest Darling? Close it, or turn it into a small change with a test.
3. **Cut one patch out**, bring it to the newest Darling, prove it before and after, and offer it to Darling. Read Darling's `AGENTS.md` first: the person who offers a change has to be able to explain it.
4. **Repeat a number** from these documents on your own computer, and say so if it doesn't hold.

An issue that says "I'd like to work on this folder" is enough to begin. You needn't understand the rest.

## About the patches

- They are drafts against Darling as it was in December 2026, some for a tree with other patches in it. **None of them has been accepted by Darling, and being in this folder doesn't mean that one is right.** `parallel/eval/known-bad` holds changes that are wrong on purpose, `wip` and `held` what wasn't finished.
- Many rest on how applications behaved on macOS, seen from outside. No Apple program was disassembled for them.
- **License:** a patch is under the license of the file that it changes, and new files for Darling are under GPL 3 or later or what their head says. The same goes for the parts of Darling and of Apple's published open source that stand in a patch.

Everything else in this folder is under the Apache License 2.0 of Parallax, except where a file names another. `parallel/services/libdarlingservices/generated/svc_language_data.inc` comes from [lingua](https://github.com/pemistahl/lingua) (Apache 2.0, copyright Peter M. Stahl).

## Safety

Some programs here press every button of an application, change files, mount folders or want root. Use a virtual machine without your own data, and read a script before you run it. See [SECURITY.md](../SECURITY.md).

## What isn't here, and why

| | |
|---|---|
| Recordings of applications on macOS | they hold other people's texts and places inside Apple's libraries |
| Frameworks for Darling that a program wrote, the rules they were made from, and the system panels made after recordings | whether these may be given away is a legal question that nobody has answered; the programs that wrote them are in `factory` |
| Long lists of names, texts and measures from macOS | the same |
| One repair whose evidence is crash reports of macOS | how it came about has to be written down with more care |
| The list of applications that are kept unseen for testing | it would be worthless once published |
| Notes between the people and agents of the project, and the care of its computers | private, and no use to others |

macOS is a trademark of Apple Inc. This project has no connection with Apple or with the Darling project.
