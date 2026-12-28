# bare: Darling's own code in a plain Linux process

Darling's libraries without Darling: its source is compiled with its own flags, and a small loader puts the objects together in memory and runs them in an ordinary Linux process. No build of Darling, no server, no container, no root, nothing to install. From an unpacked source tree to a running AppKit: **2 minutes on 4 processors** (the build of Darling takes 80). A change is compiled and compared with macOS's recorded answers in **3 seconds**.

    export TREE=~/darling-tree WORK=~/bare-work      # the tree of tools/combined-tree.sh; 700 MB of objects
    ./new.sh                                         # once, 2 minutes; again after a change of the tree: seconds
    ./run.sh /tmp/try.m                              # any program against Darling's Foundation and AppKit
    ./calls.sh appkit NSTableView,NSCell             # macOS's answers against ours for these classes, 2 seconds
    ./calls.sh foundation                            # all 15,554 calls, 13 seconds
    . ./env.sh; python3 cc.py AppKit_obj             # after a change: compiles what changed, 0.7 seconds
    . ./env.sh; python3 tests.py                     # Darling's own 2,796 test programs, 4 minutes; says what no longer passes (ok.txt)
                                                     # "ok old": right only as a program of 2018 (BARE_SDK=10.14), whose look and measures macOS keeps
    . ./env.sh; python3 tests.py table               # only those with "table" in their name, seconds
    . ./env.sh; python3 factory.py PDFKit            # the answers that macOS gave about the other frameworks (factory/objc/learned), seconds to a minute each
    ./picture.sh /tmp/out 'CODE'                     # a picture of every window that this code opens, 1 second
    . ./env.sh; python3 app.py Some.app              # a finished Mac app, with its own frameworks, on Darling's libraries
    . ./env.sh; python3 twice.py                     # methods that are written twice, after a merge
    . ./env.sh; python3 repair.py appkit NSTableView # tries start values and empty answers by itself and keeps what helps (read the diff afterwards)

A program may name further frameworks (`#import <CoreImage/CoreImage.h>`, PDFKit, AVFoundation, Contacts, EventKit, MapKit, ...): what is in Darling's build description is compiled when it is first asked for.

## What it is good for

- **Repairs of Foundation, CoreFoundation, AppKit, CoreGraphics, CoreText, QuartzCore and what lies between them.** Change, compile, ask: three seconds, and as many agents side by side as there are processors, each with its own TREE and WORK (`cp -al` copies a tree in seconds; edit with a tool that writes a new file).
- **A crash with names.** A fault, an exception and a missing function are told with the guest's own function names. `BARE_VERBOSE=2` lists each name that nobody has when the program starts.
- **Looking at a window**: `picture.sh`, or `BARE_PICTURES=folder` for any program: each drawn window as a picture.
- **Finished programs** (`app.py`, `linked.h`): the loader also takes linked Mach-O files as dyld does: both kinds of fixups, export tries, thread variables, compact unwind, C++ and Objective-C exceptions through the app's frames, the app's own frameworks by `@rpath`. The main agents' `witness.m` rides along (`RIDE=witness.o WITNESS=folder`) and reads the window tree, presses menus and explores as in the farm. **Tried only with an app built here**; the rule for strangers' programs is the lab's: they run in its sandbox and nowhere else. Swift apps need `SWIFT=folder` with Swift's own libraries for macOS.

## How near it is to Darling

- **Recorded calls** (`near.py`): of those that Darling answered like macOS on 24 December, this answers otherwise 63 of 11,047 in Foundation and 70 of 9,957 in AppKit. Right answers of the tree of 25 December here: Foundation 85.8 %, AppKit 67.3 % (written down for Darling itself on 24 December: 85.1 % and 63.8 %; the tree has gone on since).
- **Darling's own test programs** (`tests.py`): of 2,796, 252 need a script, arguments or a real pointer and 45 something that isn't here. Of the 2,505 that ran on the tree with everything merged, 2,148 pass (85.7 %, `ok.txt`), 13 of them only as a program of 2018. Under load `coregraphics-gstate-lifetime` doesn't end in time, and the `nsconnection-` tests come and go. The rest is a mixture that isn't sorted yet: this process's gaps (X11, OpenGL, answering XPC services, volumes), and tests whose expectation the project has changed since or that the combined tree really breaks.
- **Measured again on 28 December 2026 with an unmodified Darling**, every answer of both sides and not only the right ones: 99.2 % of Foundation's are the same and 98.9 % of AppKit's ([examples/same-answers](../../../examples/same-answers/README.md)).

## What it is not

- **Not the kernel, not the servers.** Mach messages, launchd, XPC services, WindowServer events, sound, video and the graphics card aren't there. `shim.c` answers what libSystem would: files, threads, locks, memory, clocks, queues, time zones. A question to a service gets "nobody there".
- **Nothing of Apple's** is needed or used.
- ICU, libxml2, SQLite, FreeType, zlib and the like are this computer's own (Ubuntu 24.04), so date texts follow ICU 74 and not Darling's 78.
- x86_64 only. A fix has to be built for arm64 as always.
- The screen (`headless.m`) keeps windows in memory. What depends on X11 or Wayland is not tested by it.
- So a repair that is proved here is **right in its logic and unproven in Darling**; the last word stays with the lab, but one run there can prove twenty repairs at once.

## The parts

| | |
|---|---|
| `configure.sh`, `hook.cmake` | asks Darling's CMake for the real flags of all 27,427 files in 20 s, with stand-ins for every library of the host |
| `mend.py` | six places where the combined tree doesn't fit together |
| `cc.py` | compiles targets of that description, only what changed |
| `lay.py` | lays the frameworks' data files as links under WORK/root |
| `world.py` | the list of libraries that a program gets |
| `bare.cpp`, `bare.h`, `linked.h` | the loader: sections, relocations, thread variables, unwinding, the runtime's start |
| `shim.c` | what stands in for libSystem |
| `headless.m` | the screen in memory: a backend for AppKit and CoreGraphics |
| `queues.c`, `objects.m` | libdispatch as far as programs see it, and its objects' classes |
| `headers/` | the few names of libtiff, giflib and libjpeg that are used, written down from their documentation |
| `pack.py`, `unpack.sh` | the needed part of the source in one file of 53 MB, for a machine without the tree and cmake |
| `repair.py` | tries small repairs by itself and keeps what macOS's answers confirm |
| `regressions.tsv` | the 49 tests that pass on the original source and didn't on the combined tree, and why |
| `guest.sh`, `build.sh`, `run.sh`, `calls.sh`, `near.py`, `tests.py`, `ok.txt`, `factory.py`, `picture.sh`, `app.py`, `twice.py` | as above |

Everything here was written for this project; the ideas of a loader outside the system are old (darling's `mldr`, Wine), no code was taken.
