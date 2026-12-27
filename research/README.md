# Research: patches for Darling, open to adopt

Each folder in [`patches/`](patches) is one small change to [Darling](https://www.darlinghq.org), with a test, a measured result, and what nobody has checked.

**They were written with AI, and they need a person.** Darling accepts changes that were made with an AI's help. What its [rules](https://github.com/darlinghq/darling/blob/master/AGENTS.md) ask for is a person who understands every line, can say in their own words why it is right, and answers the maintainers personally. These patches don't have that person yet. So they are published here instead of being sent there, for whoever wants to learn from one, check it, or take it on.

None of them has been reviewed by a Darling developer, unless the list says so.

**Looking for something to repair instead?** [differences/](differences/README.md) has 130 tests that macOS passes and Darling fails.

## The list

<!-- list: written by index.py -->
| Patch | Part of Darling | Result | Its test on macOS | State |
|---|---|---|---|---|
| [A bitmap context counts too few bits](patches/bits-per-pixel) | Core Graphics | proven | passes | [withdrawn](https://github.com/darlinghq/darling-cocotron/commit/68097b429) |
| [Searching a calendar can end the program](patches/calendar-search) | Foundation | proven | passes | wanted |
| [NSDocument goes on with a freed document](patches/document-init) | AppKit | proven | passes | wanted |
| [A document window made in code has no title](patches/document-window-title) | AppKit | proven | passes | wanted |
| [Applications made with Tauri end before their first window](patches/effect-view-corner-radius) | AppKit | proven | passes | wanted |
| [Calendars are equal although they differ](patches/equal-calendars) | Foundation | proven | passes | wanted |
| [After Return a text field takes no more keys](patches/field-after-return) | AppKit | proven | passes | wanted |
| [Tab doesn't reach the replace field](patches/find-bar-tab) | AppKit | proven | passes | wanted |
| [Undo doesn't bring back what Replace All changed](patches/find-bar-undo) | AppKit | proven | passes | [withdrawn](https://github.com/darlinghq/darling-cocotron/commit/8861570db) |
| [Bold is wrong in the menu after an undo](patches/font-menu-after-undo) | AppKit | proven | passes | wanted |
| [The ISO 8601 calendar has no names for months](patches/iso8601-names) | Foundation | proven | passes | wanted |
| [A menu can be freed while its item acts](patches/menu-during-action) | AppKit | proven | passes | wanted |
| [Ending a modal session below the top raises](patches/modal-session-order) | AppKit | proven | passes | wanted |
| [Views that answer accessibility the old way aren't heard](patches/old-accessibility-answers) | AppKit | proven | passes | wanted |
| [A web address says it has a promised file](patches/promised-items) | Foundation | proven | passes | wanted |
| [Revert to Saved raises for documents of today](patches/revert-to-saved) | AppKit | proven | passes | wanted |
| [The first line of a script is one word too few](patches/script-first-line) | kernel interface | proven by a test on Linux | passes | wanted |
| [A shown window doesn't link its fields for Tab](patches/shown-key-view-loop) | AppKit | proven | passes | wanted |
| [Each signal leaves a reference to the thread port behind](patches/signal-thread-port) | kernel interface | proven in a whole Darling | passes | wanted |
| [System V shared memory is missing](patches/sysv-shared-memory) | kernel interface | proven in a whole Darling | passes | wanted |
| [After editing a cell a table takes no more keys](patches/table-keys-after-edit) | AppKit | passes its own test; macOS disagrees | **fails** | wanted |
| [The Objective-C runtime can't handle tagged pointers](patches/tagged-dates) | Foundation, Objective-C runtime | proven | passes | wanted |
| [Text files with a byte order mark open garbled](patches/text-file-kinds) | AppKit | proven | passes | wanted |
| [Text storages and paragraph styles start with the wrong values](patches/text-storage-answers) | AppKit, text | proven | passes | wanted |
| [A text view keeps showing a text that is gone](patches/text-view-new-text) | AppKit, text | proven | passes | wanted |
| [An ending thread leaves memory and a port name behind](patches/thread-exit) | kernel interface | still fails | passes | wanted |
| [A toolbar tells its delegate the wrong thing](patches/toolbar-insertion-flag) | AppKit | proven | passes | wanted |
| [Replacing with an unreadable pattern raises](patches/unreadable-pattern) | Foundation | proven | passes | wanted |
| [Core Data refuses a model with more than one version](patches/versioned-model) | Core Data | proven in a whole Darling | passes | wanted |
| [Aligning a rectangle ignores pixels and wrong options](patches/view-alignment-options) | AppKit | proven | passes | wanted |
| [Two ways to allow touches disagree](patches/view-touch-types) | AppKit | proven | passes | wanted |
<!-- end of the list -->

**Result**
- *proven*: the patch's own test fails on an unmodified Darling and passes with the patch. Measured with [`parallax fast prove`](../docs/fast.md), which runs Darling's Foundation and AppKit as a Linux process. The [research workflow](https://github.com/JACKROHLOFF/Parallax/actions/workflows/research.yml) repeats it each week on the newest Darling.
- *proven in a whole Darling*: the same, by hand, with a Darling that was built and started, because the change or its test needs more than the fast lab has.
- *proven by a test on Linux*: the changed code was tried outside of Darling.
- *passes its own test; macOS disagrees*: it does what its test asks, but a real Mac doesn't. Don't call that proven.
- None of this says that the change is right, only that it does what its test asks. The test was written together with the patch.
- *still fails*: its test fails with the patch, too, always or in some runs. The page says what is known.

**Its test on macOS**
- *passes*: the test holds on a real Mac (macOS 27.3), so what it asks for is right.
- ***fails***: it doesn't. The page of the patch says what is known about it. Such a patch isn't ready.

[whole-darling/](whole-darling/README.md) has the recordings, and the runs of eight patches in a Darling that was built and started.

**State**: *wanted* (looking for somebody), *adopted*, *offered* to Darling, *merged*, or *withdrawn* because it was wrong or Darling repaired it itself.

## Adopt a patch

You don't have to know the rest of Parallax.

1. **Pick one** and open an [issue](https://github.com/JACKROHLOFF/Parallax/issues/new?template=adopt.yml), so that two people don't do the same work.
2. **See it for yourself.** With Darling's source and its submodules:

   ```sh
   python3 -m parallax fast setup --source ~/darling                       # once, some minutes
   python3 -m parallax fast prove research/patches/document-init/change.patch
   ```

3. **Doubt it.** Read the code around the change. Is it a general repair? Is there a case that the test leaves out? If you have a Mac, compile the test there and run it: a test that fails on macOS is wrong, whatever it says about Darling.
4. **Make it yours.** Change what you would have written otherwise, and write the explanation in your own words. If you can't explain a line, it isn't ready.
5. **Offer it to Darling** under your own name, after reading its `AGENTS.md`: look for an open pull request that does the same, try the change in a built Darling, and say that the first draft was written with AI. Then answer the questions yourself.
6. **Tell us how it went**, above all if the patch was wrong.

Finding out that a patch is wrong is as useful as adopting it. Such a patch stays here as *withdrawn*, with the reason.

## Add a patch

Copy a folder, replace the four things in it, and run `python3 research/index.py write` and `python3 research/index.py check`:

| | |
|---|---|
| `change.patch` | one concern, against the newest Darling, with a test program among its files |
| `README.md` | what was wrong, what changes, what was not checked, where the knowledge comes from |
| `about.json` | title, part of Darling, state, result, how its test ends on macOS, the version it was tried on, and the date |

Nothing goes in that rests on disassembled or leaked Apple code, that treats one application specially, or that hides an error instead of repairing it.

More drafts, in rougher shape and mostly not checked against the newest Darling, are in [the lab](../lab/README.md#about-the-patches).

## License

A patch is under the license of the file that it changes, and new files are under the license that Darling's own neighbouring files have. The words on these pages are under Apache 2.0, like the rest of Parallax.
