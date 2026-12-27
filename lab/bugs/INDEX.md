# Bugs, in the order to test and repair them

## For the engineers who repair, 25 December 2026, 22:49 UTC

**Older than `CONSOLIDATION.md`, which counts where they differ.**

1. **Two parts of our runtime repairs break something new, and they are in the joined tree** (`parallel/system/patches/00b`, `00c`). On 16 KB pages the end of the main thread gives back a signal stack that was never mapped, with other variables behind it. And a call for an NSThread that has ended runs on another thread. The files agent found both (`workflows/review/REVIEW.md`); we read the code again and agree. **Don't take `runtime/stress/proposed.patch` or `runtime/soak/proposed.patch` from us**; the runtime agent makes the corrected patch for the joined tree.
2. **43 of the 155 bugs are repaired in the joined tree** (`combined-tree.sh`, then `lanes.sh`), five more were gone in the integrated source. For most of the system's, the lead saw the right answer in a real Darling; for windows and text it is a light test. **None is shown in an app.** `reconciled.tsv` names the patch for each.
3. **Moving to upstream's newest (`b4afdffa`, 444 commits further), counted on the joined tree with `upstream_cost.py`:** both sides changed 300 files. 160 merge by themselves, 140 need a hand, 435 places in all. `upstream-cost.tsv` names each with the piece of work it touches. Largest: `NSIndexSet.m` (72 places), `NSData.m`, SwiftUI (40 files, mostly files that both added). The earlier 118 was counted against the older base.
4. **The system layer alone is cheap.** xnu, libkqueue, Libsystem and darlingserver are 54 files, and on the integrated source ONE place clashes (`fork.c`, both halves are kept): `patches/upstream-system-layer.patch`. It brings upstream's repair of the freeze when an app starts a helper, whole, and who is at the other end of a local socket. On the joined tree seven files clash with our own older repairs of the same faults. Read, not compiled.
5. **One confirmed bug was the tester's build, not Darling:** keeping the computer awake. The part that does it (`iokitd`) wasn't built. Its sleep notices exist too. What is left is small: `files-sleep-not-prevented`, `discovery-sleep-and-wake-never-told`.
6. **What a person meets every day and isn't in the joined tree:** the keyboard is dead after Return in a field; Undo right after opening empties the text; both have a repair in `workflows/repairs`.
7. **Ranking of the big changes**: `ARCHITECTURE.md`. Its first three places rest on old runs. **What to run next, with commands**: `VERIFY.md`.
8. **How far our own measures can be trusted.** The benchmark (`null_test.py`): nothing passes by doing nothing, but settings saved and undo are noted and never counted, so a Darling that forgets every switch keeps its mark (863 functions); any two different functions of one app pass for each other in 7 % of the cases. The detectors (branch `claude/discovery-audit`): 57 % of 189 judged leads were real. Good for work right away: a question that macOS asks the app and Darling never does, and a fixed built-in answer (12 of 12 real each), a failure that gives no error (10 of 11). Poor: calls to a superclass that lacks the method (1 of 12). `out/leads.md` gives each detector's share with its interval.
9. **Apps without a window** (`STUCK.md`): in the old runs most end, each for its own reason; one shared wait, in four apps, repaired in the source since.
10. **The shared scale 0 to 10** (`SCALE.md` of the lead): `scale-ideas.md` attacks it and has a version of ours; `scale/level.py` puts a run on it. No app has shown level 3 in a real Darling. **Most urgent: the joined source throws typed words away on close** (`ui-document-never-knows-its-changes`, repair 00 is there).

Against the newest source: 72 open, 5 repaired in the integrated source, 55 repaired in the joined tree, 13 partly repaired, 1 repaired in newer upstream, 4 patch waits, 3 claim doesn't hold, 9 only a run can tell. "Open" is said of the text, by `probes.py`, not of behaviour. How each was read: `reconciled.tsv`.

Written by `index.py`; only the lead runs it. For programs: `index.json`. Format: `README.md`.

162 files, 4 of them repeats: 103 new, 59 confirmed, 0 not reproduced, 0 can't test here.

The numbers of apps aren't comparable by themselves: "could meet it" means that the app links or names the thing, "asked for it" that it did so while it was recorded on macOS, "used it" that macOS made the call, "have it on their way" that recorded functions lead through it. None says that the app fails here. How they are weighed: head of `index.py`. Cost (1 worst) is the lead's judgement, `judged.tsv`.

## In Darling (144)

| | Bug | Status | In the newest source | Cost | Apps | Weight | Needs |
|---|---|---|---|---|---|---|---|
| 1 | [Apps end or wait before their first window](lead-apps-stop-before-window.md) | new | only a run can tell | 1 |  |  | windows, apps |
| 2 | [Toolbar items, tabs and segments don't lead to what they show on macOS](lead-toolbars-and-tabs-in-windows.md) | new, hypothesis | only a run can tell | 2 | 129 (33 %) have it on their way | 65.2 | windows, apps |
| 3 | [The Settings command is missing or off, so no settings can be changed](lead-settings-command-missing.md) | new | only a run can tell | 2 | 161 (41 %) have it on their way | 81.3 | windows, Swift, apps |
| 4 | [Documents rarely open and are almost never saved](lead-documents-open-and-save.md) | new | only a run can tell | 1 | 132 (33 %) have it on their way | 133.3 | windows, apps |
| 5 | [The Objective-C runtime frees a method cache while another thread reads it](runtime-objc-cache-freed-in-use.md) | confirmed | partly repaired | 1 | 219 (100 %) could meet it | 40.0 |  |
| 6 | [A SwiftUI settings window forgets which tab was open](lead-settings-tab-not-remembered.md) | new, hypothesis | open | 1 | 36 (8 %) used it | 32.3 | windows |
| 7 | [Apps are never told that the computer goes to sleep or wakes up](discovery-sleep-and-wake-never-told.md) | new | partly repaired | 3 | 116 (26 %) asked for it | 26.0 | a D-Bus, AppKit without a visible window |
| 8 | [Windows of Qt programs have nothing in them for a screen reader: a view's old accessibility answer is never asked for](lead-old-accessibility-answers-unheard.md) | new | patch waits | 1 | 28 (6 %) used it | 25.1 | nothing |
| 9 | [Link, Styles, Spacing, List and Table are in the menu, can be chosen, and do nothing](ui-five-menu-commands-do-nothing.md) | new | open | 1 | 106 (48 %) could meet it | 19.4 | nothing |
| 10 | [Opening and saving a UTF-16 text garbles it; rich text loses title, author, paper, margins and tables; a rich text with pictures opens empty](ui-text-files-garbled-or-poorer-after-a-save.md) | new | partly repaired | 1 | 106 (48 %) could meet it | 19.4 | nothing |
| 11 | [Apps are never told that the keyboard layout changed](discovery-keyboard-layout-change-never-told.md) | new | open | 3 | 73 (16 %) asked for it | 16.4 | windows |
| 12 | [chown says yes and does nothing, for a missing file too](runtime-chown-always-succeeds.md) | confirmed | partly repaired | 2 | 169 (77 %) could meet it | 15.4 |  |
| 13 | [Emoji with a skin tone, flags and families are drawn as several pictures, over or beside one another](ui-composed-emoji-in-pieces.md) | new | open | 2 | 166 (76 %) could meet it | 15.2 | nothing |
| 14 | [Return and Escape in a text field don't press OK and Cancel](ui-dialog-keys-lost-from-a-field.md) | new | only a run can tell | 2 | 163 (74 %) could meet it | 14.9 | nothing |
| 15 | [On X11, files copied in a Mac app can't be pasted into a Linux program, nor the other way](files-copied-files-lost-on-x11.md) | new | open | 2 | 160 (73 %) could meet it | 14.6 | windows, an X11 session |
| 16 | [Text views are never asked which marks an input method may set](discovery-input-methods-attributes-never-asked.md) | new | open | 3 | 65 (15 %) used it | 14.6 | windows |
| 17 | [A proxy script ends the app: the three PAC functions stop the program on purpose](files-proxy-script-ends-app.md) | confirmed | open | 1 | 79 (36 %) could meet it | 14.4 | nothing |
| 18 | [After mach_vm_remap a forked child writes into its parent's memory](runtime-remap-shares-with-child.md) | confirmed | open | 1 | 76 (35 %) could meet it | 13.9 |  |
| 19 | [Apps are never told that the screen is locked, unlocked or that the user is away](discovery-lock-and-screensaver-never-told.md) | new | open | 3 | 49 (11 %) asked for it | 11.0 | a D-Bus |
| 20 | [A picture copied in a Mac app reaches Linux programs only as TIFF, which browsers can't paste](files-copied-pictures-one-format.md) | new | open | 2 | 119 (54 %) could meet it | 10.9 | windows for the Linux side; the test needs nothing |
| 21 | [Apps are never told that the computer is hot or saves power](discovery-heat-and-power-saving-never-told.md) | new | open | 3 | 47 (10 %) asked for it | 10.5 | Foundation |
| 22 | [No app can keep the computer or the screen awake](files-sleep-not-prevented.md) | confirmed | partly repaired | 2 | 111 (51 %) could meet it | 10.1 | nothing |
| 23 | [A pop-up list longer than the screen cannot be scrolled to its end, and no menu scrolls with the wheel](ui-long-popup-runs-off-screen.md) | new | claim doesn't hold | 2 | 109 (50 %) could meet it | 10.0 | windows |
| 24 | [An app's own commands never reach its Dock menu](lead-dock-menu-never-asked.md) | new | open | 3 | 43 (10 %) used it | 9.6 | windows |
| 25 | [Fonts, cameras and disks that change while an app runs go unnoticed](discovery-new-fonts-and-devices-never-told.md) | new | open | 3 | 42 (9 %) asked for it | 9.4 | windows |
| 26 | [63 often asked system values are missing, and setting a value can crash the program](runtime-sysctl-names-missing.md) | confirmed | partly repaired | 3 | 195 (89 %) could meet it | 8.9 |  |
| 27 | [A document saved with replaceItemAtURL loses its tags, extended attributes and permissions](files-replaced-file-loses-its-marks.md) | new | open | 2 | 96 (44 %) could meet it | 8.8 | nothing |
| 28 | [Asking for a file that isn't there costs nine system calls](runtime-missing-file-price.md) | confirmed | only a run can tell | 3 | 193 (88 %) could meet it | 8.8 |  |
| 29 | [A signal costs five questions to the server](runtime-signal-price.md) | confirmed | open | 3 | 191 (87 %) could meet it | 8.7 |  |
| 30 | [Apps are never told that another desktop is in front](discovery-space-change-never-told.md) | new | open | 3 | 37 (8 %) asked for it | 8.3 | windows |
| 31 | [Open in Terminal, TextEdit and other Apple apps lead nowhere](discovery-apple-apps-not-there.md) | new | partly repaired | 2 | 18 (4 %) asked for it | 8.1 | AppKit without a visible window |
| 32 | [Typing in an open menu goes to any item with that capital letter somewhere, never to a word](ui-menu-typing-finds-wrong-item.md) | new | claim doesn't hold | 3 | 168 (77 %) could meet it | 7.7 | windows |
| 33 | ["Open at login" can't be switched on: every app that asks is refused](files-launch-at-login-refused.md) | new | open | 2 | 83 (38 %) could meet it | 7.6 | an app bundle (the test makes one); a test Mac folder, because it changes login items |
| 34 | [A locked file can be written, renamed and deleted](runtime-locked-files-not-locked.md) | confirmed | open | 2 | 76 (35 %) could meet it | 6.9 |  |
| 35 | [Methods that always raise: 254 generated methods throw on every call, though macOS only threw at an object that was not set up](files-generated-methods-always-raise.md) | new | open | 2 | 70 (32 %) could meet it | 6.4 | nothing for the list; a camera for the photo test |
| 36 | [Names of threads end after 15 letters for everyone but the thread itself](runtime-thread-names-cut.md) | confirmed | open | 3 | 140 (64 %) could meet it | 6.4 |  |
| 37 | [Mac apps stay light on a dark desktop, and do not follow when it changes](ui-desktop-dark-mode-ignored.md) | new | open | 3 | 140 (64 %) could meet it | 6.4 | windows |
| 38 | [Every pipe and every file opened through NSFileHandle stays open until the app ends, and so does each pipe given to an NSTask](runtime-file-handles-never-closed.md) | confirmed | only a run can tell | 3 | 135 (62 %) could meet it | 6.2 |  |
| 39 | [CFNetworkCopyProxiesForURL says "no proxy" whatever the settings are](files-proxy-settings-ignored.md) | confirmed | open | 2 | 66 (30 %) could meet it | 6.0 | nothing |
| 40 | [Hebrew and Arabic are laid out from left to right in Core Text](files-right-to-left-text.md) | new | open | 2 | 63 (29 %) could meet it | 5.8 | fonts with Hebrew and Arabic |
| 41 | [A film picture in two or three planes can't be handed to the system: CVPixelBufferCreateWithPlanarBytes always fails](files-planar-pictures-refused.md) | new | open | 2 | 59 (27 %) could meet it | 5.4 | nothing |
| 42 | [Clocks, timers and counters jump about, because the font for digits is the ordinary one](ui-digits-change-width.md) | new | open | 3 | 118 (54 %) could meet it | 5.4 | nothing |
| 43 | [Video pictures can't be scaled or converted: VTPixelTransferSession can't be made](files-video-scaling-session-missing.md) | new | open | 2 | 57 (26 %) could meet it | 5.2 | nothing |
| 44 | [Memory in wrong units or 0: peak in KB for bytes, process size in pages, highest size 0](runtime-memory-numbers.md) | confirmed | partly repaired | 3 | 110 (50 %) could meet it | 5.0 |  |
| 45 | [The Services menu and services offered by apps do nothing](lead-services-do-nothing.md) | new | open | 3 | 22 (5 %) used it | 4.9 | nothing |
| 46 | [The computer's own sound can't be recorded, and no app can join sound devices](files-sound-of-the-computer-not-recorded.md) | new | open | 2 | 53 (24 %) could meet it | 4.8 | a speaker |
| 47 | [Command-click does not add rows to a selection, and a selection by Shift never shrinks](ui-table-command-click.md) | new | open | 2 | 53 (24 %) could meet it | 4.8 | nothing |
| 48 | [An app is never told that its window is being resized by hand](ui-live-resize-never-told.md) | new | open | 3 | 105 (48 %) could meet it | 4.8 | windows |
| 49 | [Selected text cannot be dragged with the mouse](ui-text-cannot-be-dragged.md) | new | open | 3 | 106 (48 %) could meet it | 4.8 | windows |
| 50 | [A window's delegate isn't asked for the size and the options of its full screen](discovery-fullscreen-delegate-never-asked.md) | new | open | 3 | 21 (5 %) used it | 4.7 | windows |
| 51 | [A window that must keep its proportions, or that decides its own size, can be pulled to any shape](ui-resize-rules-ignored.md) | new | open | 3 | 96 (44 %) could meet it | 4.4 | windows |
| 52 | [The space bar preview never gets its files: nobody asks the app to fill the Quick Look panel](files-quick-look-panel-stays-empty.md) | new | open | 2 | 47 (22 %) could meet it | 4.3 | windows |
| 53 | [Who observes a window's `visible` or the app's `modalWindow` never hears of a change](discovery-window-visible-not-observable.md) | new | open | 3 | 18 (4 %) asked for it | 4.0 | windows |
| 54 | [The number of unread things on an app's icon is never shown](ui-dock-badge-not-shown.md) | new | open | 3 | 85 (39 %) could meet it | 3.9 | windows |
| 55 | [A flick on the touchpad stops dead in every app that scrolls by itself](ui-touchpad-fling-stops-outside-scroll-views.md) | new | open | 3 | 80 (36 %) could meet it | 3.7 | windows |
| 56 | [Handlers that are never called: 242 generated methods swallow the block they are given](files-handlers-never-called.md) | new | open | 2 | 35 (16 %) could meet it | 3.2 | nothing |
| 57 | [An app never hears that a MIDI keyboard was plugged in or taken out](files-midi-changes-never-told.md) | new | open | 3 | 66 (30 %) could meet it | 3.0 | nothing |
| 58 | [ScriptingBridge never finds an app to talk to](discovery-no-app-can-script-another.md) | new | open | 2 | 6 (1 %) asked for it | 2.7 | AppKit without a visible window |
| 59 | [System V shared memory and message queues are missing](runtime-sysv-shared-memory-missing.md) | confirmed | patch waits | 2 | 25 (11 %) could meet it | 2.3 |  |
| 60 | [Fields for tags and tokens show plain text](discovery-tokens-are-never-made.md) | new | open | 2 | 5 (1 %) asked for it | 2.2 | AppKit without a visible window |
| 61 | [QuickLook never makes a small picture of a file, not even of a PNG](files-thumbnails-always-fail.md) | new | open | 3 | 48 (22 %) could meet it | 2.2 | nothing |
| 62 | [The creation date of a file can't be set](runtime-creation-date-refused.md) | confirmed | partly repaired | 3 | 47 (22 %) could meet it | 2.1 |  |
| 63 | [Purgeable memory, used for picture caches, can't be asked for](runtime-purgeable-memory-fails.md) | confirmed | open | 3 | 46 (21 %) could meet it | 2.1 |  |
| 64 | [A pop-up button doesn't say that it opens, so lists filled at that moment stay old](discovery-popup-never-says-it-opens.md) | new | open | 2 | 4 (1 %) asked for it | 1.8 | windows |
| 65 | [Work in a document that was never saved is lost when the app ends badly](files-untitled-documents-not-kept.md) | new | open | 1 | 9 (4 %) could meet it | 1.6 | a session with windows |
| 66 | [A converted or smaller photo loses its date, place and direction](files-photos-lose-their-data.md) | new | open | 2 | 18 (8 %) could meet it | 1.6 | nothing |
| 67 | [Font features that an app asks for (digits of one width, small capitals, ligatures off or on, stylistic sets) do nothing](ui-font-features-ignored.md) | new | open | 3 | 36 (16 %) could meet it | 1.6 | nothing |
| 68 | [A print job that an app sends to a file goes to the printer instead](files-save-as-pdf-goes-to-printer.md) | new | repaired in newer upstream | 2 | 15 (7 %) could meet it | 1.4 | nothing |
| 69 | [Setting an access list makes a private file writable by everyone](runtime-acl-opens-file.md) | confirmed | partly repaired | 1 | 6 (3 %) could meet it | 1.1 |  |
| 70 | [Signing in through a web page never begins (ASWebAuthenticationSession)](files-web-sign-in-never-opens.md) | new | open | 2 | 12 (6 %) could meet it | 1.1 | a session with windows |
| 71 | [Apps are never told that a new day began or the clock was set](discovery-clock-and-day-change-never-told.md) | new | open | 3 | 5 (1 %) asked for it | 1.1 | Foundation |
| 72 | [An animated GIF shows only its first picture: each picture is written as a file of its own](files-animated-gif-one-picture.md) | new | open | 2 | 11 (5 %) could meet it | 1.0 | nothing |
| 73 | [A toolbar without items swallows the clicks on what lies below it](lead-clicks-below-an-empty-toolbar.md) | new | patch waits | 1 | 1 (0 %) used it | 0.9 | nothing |
| 74 | [A search with NSMetadataQuery never begins and never ends](files-spotlight-query-never-begins.md) (also `discovery-spotlight-search-never-ends`) | confirmed | open | 2 | 10 (5 %) could meet it | 0.9 | nothing |
| 75 | [MPSImageGaussianBlur can't draw in place, so two emulators may show no picture](lead-metal-blur-in-place.md) | new | open | 2 | 2 (0 %) used it | 0.9 | windows, Metal, apps |
| 76 | [CAMetalDisplayLink never calls its delegate, so apps built with GPUI may show nothing](lead-metal-display-link-never-calls.md) | new | open | 2 | 2 (0 %) used it | 0.9 | windows, Metal |
| 77 | [A field's formatter is never asked whether what is typed is allowed](discovery-formatter-never-checks-typing.md) | new | open | 3 | 4 (1 %) used it | 0.9 | windows |
| 78 | [Save, undo, then type: the document counts as saved although it isn't](discovery-document-clean-after-undo-past-save.md) | new | open | 2 | 9 (4 %) could meet it | 0.8 | document-undo-raises repaired first; parallel/bare |
| 79 | [NSXMLParser never tells namespaces](discovery-xml-parser-ignores-namespaces.md) | new | open | 2 | 8 (4 %) could meet it | 0.7 | parallel/bare |
| 80 | [Apps that listen through AVAudioEngine hear nothing: the microphone's node and taps are empty](lead-microphone-through-audio-engine.md) | new | open | 2 | 8 (4 %) could meet it | 0.7 | nothing |
| 81 | [A port of Foundation stays when it is ended: the call that should release it names no task (0), and the right to receive is never given back](runtime-ended-port-stays.md) | confirmed | partly repaired | 3 | 16 (7 %) could meet it | 0.7 |  |
| 82 | [Apps are never told that the user scrolls](ui-live-scroll-never-told.md) (also `discovery-live-scroll-never-told`) | new | open | 3 | 14 (6 %) could meet it | 0.6 | nothing |
| 83 | [Undo after "Revert" raises: the text's old undo steps are still offered](discovery-undo-after-revert-raises.md) | new | open | 1 | 3 (1 %) could meet it | 0.5 | document-undo-raises repaired first; parallel/bare |
| 84 | [Moving or copying a file under coordination does nothing: the app's block never runs](files-coordinated-moves-never-run.md) | new | open | 2 | 5 (2 %) could meet it | 0.5 | nothing |
| 85 | [Films and sounds can't be exported: AVAssetExportSession can't be made](files-film-export-refused.md) | new | open | 2 | 5 (2 %) could meet it | 0.5 | nothing |
| 86 | [System sounds are never played, and the number of a sound is left unset](files-system-sounds-silent.md) | new | open | 3 | 10 (5 %) could meet it | 0.5 | sound for hearing it; the test needs none |
| 87 | [Text from top to bottom is placed by whatever was in memory](files-vertical-text-from-stale-memory.md) | new | open | 3 | 11 (5 %) could meet it | 0.5 | nothing |
| 88 | [An error that belongs to one window stops the whole app](ui-error-in-sheet-blocks-app.md) | new | open | 2 | 4 (2 %) could meet it | 0.4 | windows |
| 89 | [AVAudioRecorder records nothing and doesn't know its own file](files-audio-recorder-does-nothing.md) | new | open | 2 | 2 (1 %) could meet it | 0.2 | nothing for the test; a microphone for recording |
| 90 | [An ordered set made from a list in which something comes twice gives wrong places or crashes](runtime-ordered-set-doubles.md) | confirmed | patch waits | 1 |  |  | nothing |
| 91 | [A setting just stored isn't seen under the app's own name until up to 30 seconds later](discovery-settings-seen-late-under-the-apps-name.md) | new | open | 2 |  |  | parallel/bare |
| 92 | [minherit() is missing](runtime-minherit-missing.md) | confirmed | partly repaired | 3 | 1 (0 %) could meet it |  |  |
| 93 | [Nothing in the colour, font, spelling and print panels works as on macOS](lead-system-panels-differ.md) | new | **repaired in the joined tree** | 2 | 62 (16 %) have it on their way | 31.3 | windows, apps |
| 94 | [Every NSError keeps its domain and userInfo for ever](discovery-error-object-leaks.md) | new | **repaired in the joined tree** | 1 | 219 (100 %) could meet it | 40.0 | parallel/bare |
| 95 | [fork() never returns if the child is ended by a signal at once; posix_spawn() waits for children that other threads forked](runtime-fork-waits-for-ever.md) | confirmed | **repaired in the joined tree** | 1 | 157 (72 %) could meet it | 28.7 |  |
| 96 | [The end of a helper that ended quickly is never told: waiting for it can last for ever](runtime-child-exit-lost.md) | confirmed | **repaired in the integrated source** | 1 | 152 (69 %) could meet it | 27.8 |  |
| 97 | [An app that starts a helper while its event queue works can freeze for good](runtime-kqueue-fork-deadlock.md) | confirmed | **repaired in the joined tree** | 1 | 152 (69 %) could meet it | 27.8 |  |
| 98 | [Menu shortcuts without Command, such as F5, Space or Delete, do nothing](ui-plain-shortcuts-never-reach-menu.md) | new | **repaired in the joined tree** | 2 | 20 (13 %) have it on their way | 26.7 | windows |
| 99 | [A lock for readers and writers freezes for good if signals arrive while threads wait for it](runtime-rwlock-freezes.md) | confirmed | **repaired in the joined tree** | 1 | 135 (62 %) could meet it | 24.7 |  |
| 100 | [A hint about memory erases it](runtime-madvise-wipes.md) | confirmed | **repaired in the integrated source** | 1 | 117 (53 %) could meet it | 21.4 |  |
| 101 | [Joined source only: a document never counts as changed, so closing it throws away what was typed](ui-document-never-knows-its-changes.md) (also `discovery-document-undo-raises`) | new | **repaired in the joined tree** | 1 | 106 (48 %) could meet it | 19.4 | nothing |
| 102 | [Tab doesn't reach the Replace field of the find bar, and typing after an app forgets its undo steps can't be undone](ui-find-bar-and-forgotten-steps.md) | new | **repaired in the joined tree** | 1 | 106 (48 %) could meet it | 19.4 | nothing |
| 103 | [Undo never says what it takes back, some commands keep an old title, and Bold does nothing right after an Undo](ui-menus-dont-say-what-they-do.md) | new | **repaired in the joined tree** | 1 | 106 (48 %) could meet it | 19.4 | nothing |
| 104 | [TextEdit prints an empty page and crashes: a text view never follows its layout manager to another text](ui-text-view-keeps-its-first-text.md) | new | **repaired in the joined tree** | 1 | 106 (48 %) could meet it | 19.4 | nothing |
| 105 | [Undo empties a text the program loaded, and is grey after commands that change the text storage](ui-undo-recorded-at-the-wrong-moment.md) | new | **repaired in the joined tree** | 1 | 106 (48 %) could meet it | 19.4 | nothing |
| 106 | [O_EXLOCK and O_SHLOCK take no lock](runtime-exlock-ignored.md) | confirmed | **repaired in the joined tree** | 2 | 209 (95 %) could meet it | 19.1 |  |
| 107 | [O_NOFOLLOW_ANY follows links all the same](runtime-nofollow-any-ignored.md) | confirmed | **repaired in the integrated source** | 2 | 209 (95 %) could meet it | 19.1 |  |
| 108 | [A setting that is reset stays on the screen, and choosing the old value again isn't saved](discovery-settings-taken-away-still-shown.md) | new | **repaired in the joined tree** | 1 | 20 (4 %) used it | 17.9 | parallel/bare |
| 109 | [Delete and the arrow keys take half an emoji or a letter without its accent](ui-delete-splits-emoji.md) | new | **repaired in the joined tree** | 2 | 166 (76 %) could meet it | 15.2 | nothing |
| 110 | [Undo after a composed word leaves the unfinished composition in the text, or cuts other text](ui-undo-after-input-method.md) | new | **repaired in the joined tree** | 2 | 166 (76 %) could meet it | 15.2 | nothing |
| 111 | [After Return in a text field the keyboard is dead until the field is clicked again](ui-field-dead-after-return.md) | new | **repaired in the joined tree** | 2 | 163 (74 %) could meet it | 14.9 | nothing |
| 112 | [Connection limits and other socket options of macOS are refused](runtime-socket-options-refused.md) | confirmed | **repaired in the joined tree** | 2 | 158 (72 %) could meet it | 14.4 |  |
| 113 | [kevent says 0 for a helper that failed with 7](runtime-exit-status-zero.md) | confirmed | **repaired in the joined tree** | 2 | 132 (60 %) could meet it | 12.1 |  |
| 114 | [An event that is triggered while it is switched off is lost](runtime-kqueue-user-trigger-lost.md) | confirmed | **repaired in the joined tree** | 2 | 132 (60 %) could meet it | 12.1 |  |
| 115 | [Every release of memory asks Darling's server, 170 of the 283 questions that starting a program costs](runtime-munmap-asks-server.md) | confirmed | **repaired in the integrated source** | 3 | 219 (100 %) could meet it | 10.0 |  |
| 116 | [Type a letter, press Forward Delete, Undo: the original letter is gone and the typed one stays](discovery-undo-loses-letter-after-forward-delete.md) | new | **repaired in the joined tree** | 2 | 106 (48 %) could meet it | 9.7 | parallel/bare |
| 117 | [Saving or copying rich text loses alignment, indents, spacing, tabs, links and more, and colours what follows](ui-rich-text-loses-its-formatting.md) | new | **repaired in the joined tree** | 2 | 106 (48 %) could meet it | 9.7 | nothing |
| 118 | [F_SETNOSIGPIPE on a pipe doesn't hold: the program is ended by SIGPIPE](runtime-pipe-nosigpipe-forgotten.md) | confirmed | **repaired in the joined tree** | 3 | 209 (95 %) could meet it | 9.5 |  |
| 119 | [Every ended thread leaves its signal stack and a dead port name behind](runtime-thread-leaves-stack-and-port.md) | confirmed | **repaired in the joined tree** | 3 | 208 (95 %) could meet it | 9.5 |  |
| 120 | [A text that can be read but not edited ignores every key: no scrolling, no selecting, no Escape](ui-read-only-text-ignores-keys.md) | new | **repaired in the joined tree** | 2 | 100 (46 %) could meet it | 9.1 | nothing |
| 121 | [Calls handed to the main thread run in the wrong order](runtime-perform-out-of-order.md) | confirmed | **repaired in the joined tree** | 2 | 97 (44 %) could meet it | 8.9 |  |
| 122 | [A question to the system fails if a signal comes while its answer is delivered (the noted 'task_threads failed 0x1000440c')](runtime-mach-reply-memory-signal.md) | confirmed | **repaired in the joined tree** | 2 | 94 (43 %) could meet it | 8.6 |  |
| 123 | [NSThread starts its threads without their attributes: each leaves its stack behind, and setStackSize: does nothing](runtime-nsthread-attributes.md) | confirmed | **repaired in the joined tree** | 3 | 179 (82 %) could meet it | 8.2 |  |
| 124 | [-[NSWindow validateUserInterfaceItem:] is missing, and Electron's window class calls it on super](lead-window-validates-items.md) | new | **repaired in the joined tree** | 2 | 16 (4 %) used it | 7.2 | AppKit without a visible window |
| 125 | [A script runs even if it isn't allowed to be run](runtime-exec-without-permission.md) | confirmed | **repaired in the joined tree** | 3 | 153 (70 %) could meet it | 7.0 |  |
| 126 | [Nothing can be read aloud: there is no voice, and speaking never begins](files-no-voice-to-speak.md) (also `discovery-nothing-is-ever-spoken`) | new | **repaired in the joined tree** | 2 | 65 (30 %) could meet it | 5.9 | nothing |
| 127 | [Every exception raised with a format leaves its text behind](runtime-exception-text-leaks.md) | confirmed | **repaired in the joined tree** | 3 | 130 (59 %) could meet it | 5.9 |  |
| 128 | [Everything read from JSON stays in memory for ever](runtime-json-never-freed.md) | confirmed | **repaired in the joined tree** | 3 | 129 (59 %) could meet it | 5.9 |  |
| 129 | [Page Up, Page Down, Home and End do nothing in lists and other scrolled views](ui-lists-ignore-page-keys.md) | new | **repaired in the joined tree** | 2 | 63 (29 %) could meet it | 5.8 | nothing |
| 130 | [A document's window is never told which file it shows](ui-document-window-has-no-file.md) | new | **repaired in the joined tree** | 3 | 117 (53 %) could meet it | 5.3 | nothing |
| 131 | [Real-time priority for sound threads is accepted and forgotten](runtime-thread-policy-ignored.md) | confirmed | **repaired in the joined tree** | 3 | 107 (49 %) could meet it | 4.9 |  |
| 132 | [The count of free and inactive memory makes the computer look full](runtime-memory-looks-full.md) | confirmed | **repaired in the joined tree** | 3 | 104 (48 %) could meet it | 4.7 |  |
| 133 | [Typing in a search field finds nothing until Return is pressed](ui-search-as-you-type-never-searches.md) | new | **repaired in the joined tree** | 2 | 45 (20 %) could meet it | 4.1 | nothing |
| 134 | [The processor use of every thread is reported as 0](runtime-thread-cpu-use-zero.md) | confirmed | **repaired in the joined tree** | 3 | 90 (41 %) could meet it | 4.1 |  |
| 135 | [A program asking who is at the other end of a local socket is always told: root](runtime-peer-is-always-root.md) | confirmed | **repaired in the joined tree** | 2 | 39 (18 %) could meet it | 3.6 |  |
| 136 | [An app that asks to run in the background is refused](runtime-background-priority-refused.md) | confirmed | **repaired in the joined tree** | 3 | 78 (36 %) could meet it | 3.6 |  |
| 137 | [The first nice(5) of a process puts it at the lowest priority](runtime-nice-20.md) | confirmed | **repaired in the joined tree** | 3 | 74 (34 %) could meet it | 3.4 |  |
| 138 | [After an entry in a list is edited the arrows are dead, and Escape doesn't give an edit up](ui-list-loses-the-keys-after-editing.md) | new | **repaired in the joined tree** | 3 | 57 (26 %) could meet it | 2.6 | nothing |
| 139 | [waitid() names the wrong signal that ended a program](runtime-waitid-signal-numbers.md) | confirmed | **repaired in the joined tree** | 3 | 54 (25 %) could meet it | 2.5 |  |
| 140 | [Links in text views are neither blue nor underlined, and the pointer does not turn into a hand](ui-links-look-like-text.md) | new | **repaired in the joined tree** | 3 | 32 (15 %) could meet it | 1.5 | nothing |
| 141 | [Forward Delete at the end of a text asks the app about a character that does not exist](ui-forward-delete-asks-outside-text.md) | new | **repaired in the joined tree** | 2 | 12 (6 %) could meet it | 1.1 | nothing |
| 142 | ["Revert to Saved" raises in every document app of the usual kind](ui-revert-to-saved-raises.md) | new | **repaired in the joined tree** | 1 | 5 (2 %) could meet it | 0.9 | nothing |
| 143 | [A document whose window is made in code has no title](discovery-document-title-empty-window-in-code.md) | new | **repaired in the joined tree** | 1 | 4 (2 %) could meet it | 0.7 | parallel/bare; the expected side rests on a Mac run that is still to be done |
| 144 | [pthread_join returns while the thread still stands on the program's own stack](runtime-join-own-stack.md) | confirmed | **repaired in the joined tree** | 2 | 4 (2 %) could meet it | 0.4 |  |

## In the tests and numbers (14)

They mislead whoever chooses the next repair. Not weighed against the others.

| | Bug | Status | Needs |
|---|---|---|---|
| 145 | [An empty shell would score 62.5 % where Darling scores 91.1 %](discovery-answer-scores-flattered.md) | confirmed | Foundation |
| 146 | [46 methods answer with a fixed value from the factory although Darling's own source has them](discovery-factory-answers-hide-repairs.md) | new | factory's CoreData |
| 147 | [None of the numbers 20.3 to 43.8 % can be computed again from the repository](discovery-measured-runs-not-committed.md) | confirmed | nothing |
| 148 | [The share of functions that do the same doesn't notice lost settings, undo, menu states, titles, sizes or slowness](discovery-one-number-blind-spots.md) | confirmed | nothing |
| 149 | [The border recordings hold no call of a C function, in any list](discovery-recorder-writes-no-c-calls.md) | new | the Mac |
| 150 | [43 apps recorded function by function on macOS are compared with nothing](discovery-recordings-hidden.md) | confirmed | nothing |
| 151 | [The check for lost tests can't read the table that is committed for it](discovery-regression-check-cant-read-baseline.md) | confirmed | nothing |
| 152 | [A test that begins to fail on a Retina screen stays `ok`](discovery-second-screen-hides-failures.md) | confirmed | nothing |
| 153 | [A test that only prints SKIP is counted as passed](discovery-skips-count-as-passes.md) | confirmed | tests runner |
| 154 | [Three tests passed on 23 December and fail in the committed table](discovery-three-tests-passed-once.md) | new | Foundation for one, windows and Metal for two |
| 155 | [A test that no longer builds disappears, and the comparison of two runs says nothing](discovery-vanished-tests-unreported.md) | confirmed | tests runner |
| 156 | [Eleven Wayland tests have never run](discovery-wayland-tests-never-run.md) | new | windows |
| 157 | [cloud/apply.py says that all patches fit and changes nothing when the tree is a git checkout](lead-apply-does-nothing-in-checkout.md) | confirmed | nothing |
| 158 | [Nothing says on which upstream commit the saved source stands, and on the wrong one it can't be built](runtime-saved-source-incomplete.md) | confirmed | nothing |

## Repeats

- `discovery-nothing-is-ever-spoken` is `files-no-voice-to-speak`
- `discovery-live-scroll-never-told` is `ui-live-scroll-never-told`
- `discovery-document-undo-raises` is `ui-document-never-knows-its-changes`
- `discovery-spotlight-search-never-ends` is `files-spotlight-query-never-begins`

## Pieces of work that answer several bugs

Bugs that one piece of work would answer together, put together by the lead from the bugs' texts and places in the source. That they share a cause is measured where 'why' names the common place, else a hypothesis. Nobody has tried these repairs except where it is said.

| Work | Bugs | Confirmed | Weight together | Why together |
|---|---|---|---|---|
| **Starting helper programs and hearing of their end** (`helpers-and-events`) | [97](runtime-kqueue-fork-deadlock.md), [96](runtime-child-exit-lost.md), [95](runtime-fork-waits-for-ever.md), [144](runtime-join-own-stack.md), [113](runtime-exit-status-zero.md), [114](runtime-kqueue-user-trigger-lost.md) | 6 of 6 | 108.9 | libkqueue, fork and posix_spawn in xnu's emulation. Patches exist: runtime/stress/proposed.patch on claude/research-runtime ends the first four in every rerun; not reviewed, no app has run with them |
| **Take upstream's newest xnu, libkqueue and Foundation** (`newest-system-code`) | [96](runtime-child-exit-lost.md), [115](runtime-munmap-asks-server.md), [128](runtime-json-never-freed.md), [100](runtime-madvise-wipes.md), [123](runtime-nsthread-attributes.md), [44](runtime-memory-numbers.md) | 6 of 6 | 78.3 | read in upstream's source by the runtime agent: these are repaired there, the last in part. Not built |
| **Locks and rights of files** (`file-protection`) | [69](runtime-acl-opens-file.md), [34](runtime-locked-files-not-locked.md), [125](runtime-exec-without-permission.md), [106](runtime-exlock-ignored.md), [12](runtime-chown-always-succeeds.md), [107](runtime-nofollow-any-ignored.md) | 6 of 6 | 68.6 | single answers at the system's border, each a few lines in xnu's emulation |
| **One listener on the desktop's D-Bus** (`one-listener-on-the-desktop-bus`) | [7](discovery-sleep-and-wake-never-told.md), [19](discovery-lock-and-screensaver-never-told.md), [21](discovery-heat-and-power-saving-never-told.md), [37](ui-desktop-dark-mode-ignored.md), [22](files-sleep-not-prevented.md) | 1 of 5 | 64.0 | hypothesis: logind and the desktop's settings tell all of this; Darling listens to none of it. claude/darling-parallel-services has a bus layer with tests to build on |
| **Keys that lead nowhere** (`keys-that-lead-nowhere`) | [98](ui-plain-shortcuts-never-reach-menu.md), [120](ui-read-only-text-ignores-keys.md), [129](ui-lists-ignore-page-keys.md), [32](ui-menu-typing-finds-wrong-item.md) | 0 of 4 | 49.3 | sendEvent: and three keyDown: methods drop keys instead of handing them on; four small places |
| **Editing by whole characters** (`whole-characters`) | [109](ui-delete-splits-emoji.md), [110](ui-undo-after-input-method.md), [141](ui-forward-delete-asks-outside-text.md) | 0 of 3 | 31.5 | NSTextView.m counts UTF-16 units and doesn't tell the undo manager of marked text |
| **A real text shaper under Core Text (HarfBuzz)** (`text-shaping`) | [13](ui-composed-emoji-in-pieces.md), [67](ui-font-features-ignored.md), [40](files-right-to-left-text.md), [42](ui-digits-change-width.md) | 0 of 4 | 28.0 | one glyph is drawn for each character (CTLine.m), from left to right, and no code reads the tables GSUB and GPOS: flags, skin tones, ligatures, digits of one width and joined Arabic letters all fail on it. Found by the UI and the files agent apart from each other. A large repair, in one place |
| **Proxies** (`proxies`) | [17](files-proxy-script-ends-app.md), [39](files-proxy-settings-ignored.md) | 2 of 2 | 20.4 | one file of CFNetwork; the three functions that end the app come first |
| **Generated methods that raise, or swallow the handler they are given** (`generated-frameworks-that-pretend`) | [35](files-generated-methods-always-raise.md), [56](files-handlers-never-called.md), [76](lead-metal-display-link-never-calls.md), [80](lead-microphone-through-audio-engine.md), [146](discovery-factory-answers-hide-repairs.md) | 0 of 5 | 11.2 | one cause, the factory: 254 generated methods always raise and 242 never call their handler (counted by the files agent). A rule in the generator answers all of them: call the handler with an error, and don't raise where macOS was asked with an object that wasn't set up |
| **Resizing that the window system does itself** (`resize-by-the-window-system`) | [48](ui-live-resize-never-told.md), [51](ui-resize-rules-ignored.md) | 0 of 2 | 9.2 | NSWindow.m hands the resize over and returns; both the notices and the rules hang on AppKit's own loop, which isn't used then |
| **Sound in, and speech and system sounds out** (`sound-in-and-out`) | [80](lead-microphone-through-audio-engine.md), [89](files-audio-recorder-does-nothing.md), [126](files-no-voice-to-speak.md), [86](files-system-sounds-silent.md) | 0 of 4 | 7.3 | hypothesis: separate stubs, one area |
