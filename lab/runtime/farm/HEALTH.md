# How the farm's apps end, hang and start (made by `health.py`, 25 December 2026)

Input: five Darling runs already recorded (c84a-1 to -4 on Intel in time order, arm-1), 270 results where the app got to a run, 64 at most per run; macOS 27.3.1: 321 recordings of 261 apps. Nothing was run anew.
**M** = measured (in the logs, exit codes, stacks). **H** = hypothesis. The four Intel runs are of different versions of Darling, so a change between them is not by itself noise. `health.json` has every app.

    python3 -B health.py [RUN...] [--json FILE]        python3 -B health.py --compare OLD NEW [EARLIER RUNS...]      (exit 1: something got worse)
    python3 -B health.py --app APP [RUN...]            python3 -B health.py --selftest

## Outcome (M)

| run | ran | alive | fine on macOS | of these bad here | farm_look.py says alive, but loop or hang |
|---|---|---|---|---|---|
| c84a-2 | 63 | 31 | 46 | 27 | 9 |
| c84a-3 | 64 | 33 | 46 | 21 | 8 |
| c84a-4 (newest Intel) | 64 | 37 | 46 | 22 | 9 |
| arm-1 | 58 | 27 | 46 | 24 | 8 |

"Bad" = crash, abort, missing symbol, ends itself with an error, endless fault, hang at a lock. "Fine on macOS" = at least one recording there goes on. Apps without a recording never count as good.

## Shared causes, by apps (all five runs; "mac" = fine on macOS)

| apps | runs | mac | where | level (H, read off the library) | own check? |
|---|---|---|---|---|---|
| 4 orcasheets, spectra-app, textus, tine | 16 | 4 | **Deadlock**: first thread waits for a mutex in the app's `drawRect:`, called by `-[NSWindow orderWindow:relativeTo:]` -> `_layoutAndDisplayIfNeeded` | framework (AppKit) | hang |
| 3 mediamate, runcat-neo, setshot | 12 | 2 | `swift::ResolveAsSymbolicReference`: "Failed to look up symbolic reference ... likely a reference to a missing weak symbol" | missing symbol, seen by the Swift runtime | yes, abort |
| 3 bettershot, mediamate, reminders-menubar | 4 | 2 | `SwiftUI.BodyAccessor.makeBody` precondition: "LimitedAvailabilityScene may not have Body == Never" (c84a-1/-2 only; gone in -3, -4) | Swift/SwiftUI | yes, trap |
| 2 drivecraft, rustgis | 9 | 2 | wgpu `RequestDeviceError ... Lost`, exit code 1; c84a-4 also logs a failed `newLibraryWithSource:` just before | graphics (Metal) | app's own |
| 2 markedit, markdown-preview | 4 | 2 | called and not there: `WKWebView.callAsyncJavaScript` (Swift) | missing symbol | dyld |
| 2 punkto, thaw | 2 | 2 | called and not there: `os.Logger.isEnabled(type:)` (ARM only; not run on Intel) | missing symbol | dyld |
| 2 jclasslib, jitsi | 4 | 1 | SIGSEGV in `objc_msgSend` from `CTFontGetBoundingRectsForGlyphs` (Java's text), 22 to 34 times in another thread | graphics (CoreText) | no |
| 2 airsync, markdown-preview | 2 | 2 | `swift_beginAccess`: SIGSEGV in its list of open accesses (H: a thread died in, or left, an access) | runtime | no |
| 2 netiquette, sleek-app | 5 | 2 | SIGABRT, no stack, no word. Not shown to be one cause | unknown | yes |

One app each, in 3 or more runs: voiceink (`SwiftData.Schema.Version`), crisp (`_SLSSetDisplayRotation` / ARM `_SLSConfigureDisplayEnabled`), winc (no font file at 5 usual paths), notational-velocity (no SF Symbol `key.fill`), airsync (`-[NSTask waitUntilExit]` raises "Task has not been launched"), bettershot (`CFAttributedStringCreate` gets nothing for a value, from SwiftUI's text), openclip, pika, petrichor, virtualc64 (own code), jslegendre-themeengine (File > New).

- M: the Tauri deadlock is in both kinds of processor and in every run that has these apps; two of the four stacks name Tao/Tauri, the other two have the same AppKit frames and no names. The lock's holder is seen lower in the same stack (`did_finish_launching` -> `handle_nonuser_event`).
- M: the source tree now has `_layoutAndRequestDisplay` in `orderWindow:` (AppKit/NSWindow.m, with a comment about textus and tine). None of these runs has it in; **a new run has to show four windows more**.
- H: `SLS*`, `ResolveAsSymbolicReference` and "function that isn't there" are one work list: 7 + 3 apps that end over a name. A list of the missing weak *type* names of each app would find the second kind without running it.

## A "crash" is mostly the runtime's own check (M)

Of 120 runs with a place of the fault or hang: 83 are own checks (abort, trap, dyld, or exit with an error: the program saw something it can't go on with), 21 are bad memory accesses (9 apps), 16 the deadlock. Look for a wrong *answer* before memory faults.
SIGILL on Intel and SIGTRAP on ARM are the same thing (`ud2`/`brk`); farm.py lists them apart.

## First window

| | n (pairs) | median Darling / macOS | middle half | above 2x |
|---|---|---|---|---|
| c84a-3 | 28 | 0.67 | 0.49 to 0.88 | 2 (manila, mighty-mike) |
| c84a-4 | 30 | 1.02 | 0.80 to 1.31 | 1 (bettershot 2.8 s, macOS 0.7 and 1.1) |
| arm-1 | 26 | 0.46 | 0.35 to 0.62 | 0 |

- M: two macOS recordings of one app differ by a median factor of **1.33** (n=47; 10 above 2x); c84a-3 and c84a-4 by **1.55** (n=36; 10 above 2x). So no single app "above 2x" is shown to be slow, and the medians only say: no large general slowness was seen.
- It can't show: apps that never get a window (15 on c84a-4 and 19 on arm-1 that have one on macOS are left out, so the number flatters Darling); whether the window has its content; speed after the start. macOS ran in a virtual machine on other hardware and starts by `open`; Darling has up to three sandboxes at a time.

## False confidence in today's measures

1. **An app in an endless fault counts as alive** (M: loops and hangs together 8 or 9 per full run). The recorded runs' witness let SIGILL/SIGTRAP come back for ever; petrichor's and virtualc64's debugger stacks stand in `witness.dylib fault`. Repaired since by `signal(number, SIG_DFL)` (witness.m:155). **The next run will turn "runs" into "dead" for these without a regression**; `health.py` calls both bad. Cause that stays: `alive = job.poll() is None` (farm_look.py:111). Proposal: in farm.py `judge()`, 3 or more `WITNESS fault signal` at one place = dead.
2. **A crash while it is used doesn't reach `judge()`** (M). farm.py:223 looks for "ended" in `steps`, but with the witness `steps` holds only `quit` (the others are filled in the branch without it), so an app that died with 139 is "draws". c84a-4: 44 apps count as showing something, 8 of them crashed, aborted or looped in use; the grade mostly says "partly: command ends the app", but sky was "bypassed" in c84a-2, -3 and arm-1. (Sky's trap is on macOS too.) Proposal: `if r["alive"] and (r["code"] or 0) > 0: return "ends", ...` before line 229.
3. **137 isn't the harness's kill** (M). All 14 runs with 137 say why in the log: 11 dyld's `abort_with_payload` for a missing name, 3 a SIGTRAP. None was the memory limit. Its stack has only `?`, as `dladdr` doesn't know dyld.
4. **The harness ended two apps itself** (M): `Symbol not found: _NSApp ... witness.dylib` (electrum-grs, gramps in c84a-2). Counted as dead apps then; `health.py` has "harness" for it.
5. **macOS crashes look like good ends** (M). on-mac/mac_look.py:30 sets `returncode = 0` for every end, line 104 writes "ended with 0". Only the log tells. Proposal: read the signal from `~/Library/Logs/DiagnosticReports`, or have the witness's fault told in a field.
6. **"goes on" after Quit** (M): 154 of 339 macOS runs; 60 of them live in the menu bar only, 48 had no window, 5 were never seen alive (`poll()` is None if no process was found, mac_look.py:28). Proposal: compare only with the same app on macOS, and write "never started".
7. **`WITNESS stall` misses the worst** (M, witness.m:757): the line is written when the first thread answers *again*; a hang for ever writes none, as the four deadlocks show. It is also on macOS in 118 of 339 runs. Only apps that never stall there count: 6 in c84a-4 (longest airsync 8,960 ms). The step told is the last one before the line, not surely the one that caused it. Proposal: write "stall goes on" after 5 s without waiting for the answer.
8. **First window is looked for every 0.25 s plus the asking** (farm_look.py:110; M: values stand on a grid 0.3, 0.5, 0.8, 1.0...). One sample. Darling's list isn't limited to the app's own processes (farm_look.py:104; the macOS twin is), so a leftover window could count; not seen to have happened. Proposal: `[NSWindow orderWindow:]` time from the witness, three starts, the middle one.
9. **Quiet faults** (M): jitsi is graded "works" with 34 SIGSEGVs in its text thread. Proposal: name `faults` in the grade.
10. **Cut macOS logs** (M): reference.py:76 keeps the first 20,000 characters; 81 of 339 reach that, so a fault at the end can be missing: "not seen on macOS" is weaker for them. The same line's address filter ate a backslash's letter in 3 recordings (vamiga, vimr, virtualc64: not valid JSON; both readers repair it). Proposal: filter the values before `json.dumps`, keep the end of a log too.

## Limits

- Changes back and forth on Intel: advancedrestclient, diri, markdown-preview, textmate. For these one run proves nothing. n is 2 to 4 runs per app, so others may do so unseen.
- A stack's names are the nearest exported ones; in a stripped app there are none. The grouping was held against the raw logs of more than 20 apps by hand (not blind: the rules were made while reading them); wrong at first and corrected: the caller of `objc_msgSend`, return addresses behind a function's end (+0) on ARM, unanswered witnesses called hangs.
- farm/results/functions-un-1-arm.txt (34 unfamiliar apps) tells 6 functions that end the app and 1 that hangs, but no stacks: not in the counts.
