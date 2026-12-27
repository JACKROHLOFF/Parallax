# Lane engines: state (25 Dec 2026, 18:05 UTC)
Branch `claude/darling-parallel-engines`, folder `parallel/engines/`; README.md there has everything, TABLE.md every app.

## Findings the others can use
1. **The app may exist for Linux already.** `native_first.py` (Homebrew's list against nixpkgs, 10 s, text only): 562 of 4,004 live Mac apps have a Linux version for ARM; 78 of the 219 surveyed, 61 % of all installs. `native-first-2026-12-25.skip` names them: leave them out of `needs/` and `demand.py` ranks what only Darling can bring. Same list for choosing farm apps and for the corpus lane's ranking. Evidence per app in the .tsv; 55 random matches held no wrong one.
2. **What only those 78 need** (nothing else in the 219 asks for it): SpriteKit, ModelIO, GLKit, OpenAL, Tcl/Tk, PCSC. No reason to build these now. It is only 6 % of all names, so the rest of the list stands.
3. **71 Electron apps judged from files: 49 can run on Electron for Linux**, 22 stay (13 integrity check, 9 too old for 16 KB pages). 24 of the 49 have no ARM Linux version of their own.
4. **An app told "linux" asks for less of a Mac than one told "darwin"** (70 apps, 5,762 platform questions decided both ways): Mac-only Electron calls at every start 40 to 13, Mac-only native modules at start 1 to 0.
5. **`asks.mjs` tells how surely code runs** (every start, when called, guarded), across bundler modules, by parsing. The same idea would rank `demand.py`'s names.
6. **`tables/mac-api.json`**: 211 names of Electron that only a Mac has, generated from Electron's own descriptions.
7. Published "arm64" files can be wrong: uiohook-napi 1.5.5's linux-arm64 build is an Intel file. Check the header, not the folder.

## State
- Run here: 17 tests; 44,282 files of 8 real downloads read back exactly; six real apps prepared to the command line.
- Not started: any app, any Electron (waits for the owner). Helpers through `darling shell`: only the command line checked. engine.nix: only parsed.
- Not read: 18 surveyed apps whose servers are closed to this session. `survey.py` finishes them where the downloads work.
- `trees.py`: a thin layer over the corpus lane's `macimage.py`, which knows every format.
