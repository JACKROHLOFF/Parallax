# Repairing Darling from what real applications need

An experiment of 1 and 2 January 2027. Real Mac applications run on an unmodified Darling, a program finds what stops them, language models write repairs, programs judge them, and the same applications run again.

**The repairs helped applications whose failures had been studied. They did not help the sealed ones.**

| In all three rounds | Before | After |
|---|---|---|
| 43 development applications: stay running | 23 | **28** |
| 43 development applications: draw a window | 18 | **20** |
| 28 sealed applications: stay running | 13 | **13** |
| 28 sealed applications: draw a window | 10 | **10** |

No development application got worse in any round. Newly running are Archipelago, FSNotes, MacForge, OpenDisplay Receiver and YT Music; FSNotes and OpenDisplay Receiver also draw their window. Syntax Highlight now opens a window each time but stayed running in only one round of three, so it isn't counted.

Archipelago and FSNotes owe it to repairs of causes that Claude diagnosed: one written by Claude, one by Nemotron 3 Ultra. MacForge, OpenDisplay Receiver and YT Music each lacked names that free models supplied.

In a separate try on an earlier build with the same AppKit repairs, FSNotes created a note, saved it to disk and quit cleanly. After it was opened again its list was empty and its search found nothing. That is open.

## What was compared

- **Before:** Darling's official nightly build of 1 January 2027, `4ca758cba7`, x86-64, untouched.
- **After:** the same build with the libraries exchanged that the accepted repairs change, built from the same commit by Darling's own build system. The list is in [installed.json](results/installed.json).
- **Applications:** 71 that are free to download, in the versions of a list made in December. A hash drew 28 of them to be sealed before any had run. Only their totals are given here, and nobody has looked at why one of them fails, with one exception: when the runner was first tried, one of the 28 (Rectangle) ran once on an older, incomplete build and its log was read. It said that the build lacked a framework, which led to the nightly being used instead. No repair came from it. The list of applications is older than this experiment, so earlier work of this project may have seen some of them.
- **Each application** ran three times on each side: a container without network, a new Darling prefix, a private X display, software rendering, 45 seconds, 7 at a time.
- **Stays running:** it goes on for 45 seconds or ends by itself without an error. **Draws:** it also shows a window with something in it. That is a low bar. It doesn't mean that the application can be used.

## The repairs

- [free-models.json](repairs/free-models.json) lists each repair that a free model wrote: which model, at which attempt, and what the review said. Their answers are in [free-models/](repairs/free-models).
- [by-claude.md](repairs/by-claude.md) has those that Claude wrote.
- [all.patch](repairs/all.patch) is everything in the measured build as one patch for Darling `4ca758cba7`. It changes files of Darling and is under their licences.
- [frozen.json](results/frozen.json) has the fingerprints of the 18 libraries. They were fixed after the development run and before the sealed one.

Claude also wrote the tools, chose the cases, diagnosed the crashes that name no missing function, and wrote the reviewers' instructions. The free models worked through NVIDIA's and OpenRouter's free services. They saw Darling's public source and the names that applications import, nothing else.

## How a repair was accepted

1. The names that an application imports and Darling lacks become a case, with the nearest source, found by a program.
2. A model answers with edits. It has to compile with Darling's own flags and bring out exactly the names asked for.
3. Another model (GLM 5.3 Flash or Qwen 4) reviews it for functions that do nothing and for false success. Only "good" and "acceptable" go on. "Acceptable" means limited but honest: several of them only make an application start and do little more.
4. All accepted repairs are built together.

| | |
|---|---|
| Answers that were judged, for 114 cases, up to three attempts each | 185 |
| compile and bring out every name asked for | 69 |
| accepted by the review, one answer a case | 53 |
| left after the headers were tried in plain C | 51 |
| in the build that was measured | 41 |

Ten fell out only when everything was built together: seven declared what another accepted repair already had, two compiled but didn't export their class, one needed a framework that its library doesn't link. [free-models.json](repairs/free-models.json) says which. So a repair that compiles alone isn't worth much yet. A first combined build also silently left out every new SwiftUI file, because Darling lists them by name. Since then no build is measured before each name has been found in the installed library ([names.py](tools/names.py)).

Another 60 answers for larger groups of names were asked for. They aren't in this build, weren't judged and aren't counted.

## What this doesn't show

- No Darling developer has reviewed any repair, and none has been offered to Darling.
- The Java repair in `main-stack.py` and the larger groups of names were kept out on purpose.
- x86-64 only, without a graphics card, and not on a desktop that somebody uses.
- The applications were chosen from those that were already downloaded, not drawn from all Mac software.
- Three rounds gave the same result each time on the unmodified build. They would not show a fault that happens once in twenty starts.

## The tools

[tools/](tools) has the programs as they were used. They expect the folders of the machine that they ran on and need work before anybody else can use them.
