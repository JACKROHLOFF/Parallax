# A Darling with windows, for the tester (UNFINISHED)

Resume (each step can be run again; ninja goes on where it stopped):

    DEV=PATH/lab bash windows/tree.sh
    TREE=darling-gui COMPONENTS=cli,gui_frameworks,gui_stubs bash lab.sh configure
    TREE=darling-gui COMPONENTS=cli,gui_frameworks,gui_stubs NINJA=-j5 bash lab.sh build

It lands in `LAB/rt/cli+gui_frameworks+gui_stubs-darling-gui`. **Not tried yet:** its installation, and that anything of it starts. Darling knows its place by its path, so use it with `RT_LAY`, or install it at `rt/cli` in a namespace of its own.

- `win.sh NAME SECONDS PROGRAM...`: a program on the repository's own hidden screen (sway, headless), pictures and output in `bugs/win/runs/NAME`; `STEPS=FILE` moves the mouse and types. The screen, the mouse tool and an empty program ran; no window has been shown yet. It wants `LAB/tools`, `LAB/builds/graphics` and `LAB/lab-input` (`nix build` lines in `bugs/handover/runtime.md` on `claude/darling-bug-report`); paths in it are those of this lab.
- `build-one.sh FILE NAME [-framework X]`: builds one test program, `RT` and `SRC` say against which Darling.

`../windowless`: stand-ins for the desktop and the sandbox (`mac.py`, `desktop.py`, `debug.sh`), to run the real `alltests.py` and `mactest_run.py` with a Darling without windows. 533 of Foundation's and CoreFoundation's own tests ran that way: 500 ok, 23 FAIL, 10 SKIP (`../evidence/bugs-2026-12-25/all-full.tsv`; the failures were **not looked into**).
