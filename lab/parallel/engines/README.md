# engines: portable Mac apps on their engine's own Linux version

An Electron app is a Mac copy of Chromium around JavaScript that runs anywhere. These tools say from the bundle alone whether an app can run on the same Electron version for Linux, get the Linux builds of its native modules, and start it there without touching a file of the app. Darling stays the default for everything else.

| Tool | What it does |
|---|---|
| `native_first.py` | which Mac apps exist for Linux on ARM already |
| `engine_swap.py APP` | engine, exact version and verdict (moves, moves with loss, stays) with the reasons; `--json` gives everything found |
| `survey.py APPS.tsv FOLDER` | the same for many apps, with a table; also says which have a Linux version of their own |
| `launch.py add, engine, which, run, plan, bring-data, forget` | starts an app on its engine; `launch.py -h` |
| `trees.py`, `bundle.py` | read a .app or .zip without unpacking it, and every disk image, installer package or archive through `../corpus/macimage.py`; Electron, NW.js, Godot, LÖVE, Ren'Py, Java, .NET. `bundle.facts` only needs a tree's `files`, `links` and `read(path, start, size)` |
| `asks.mjs` | parses the app's JavaScript and says what it asks of the system when told "darwin" and when told "linux", and how surely (at every start, when called, guarded) |
| `natives.py` | is there a Linux build of a native module in the same version? Reads the files' own headers: `uiohook-napi` 1.5.5's "linux-arm64" is an Intel file |
| `mac_api.py` | generator: Electron's own description of 17 versions becomes `tables/mac-api.json`, 211 names that only a Mac has; `shim/electron.js` answers them |
| `shim/` | the first program of an engine: paths, gaps in Electron, native modules, programs, `/usr/bin/open` and friends |
| `engine.nix` | an engine for NixOS (parsed only, never built) |

Tests: `python3 -m unittest tests/test_engines.py` (17, 9 seconds). They build their own small apps with real Mach-O and ELF files and run them through the whole launcher, with Node in Electron's place.

## Results of 25 December 2026
`TABLE.md` has every app; `facts-2026-12-25.tar.xz` everything read (facts only, no app's files).

- **71 Electron apps read, 49 can move** (19 whole, 30 with a loss that is listed), 22 stay: 13 because their maker switched on the integrity check, 9 because their Electron is too old for 16 KB pages (one of them also needs a macOS-only module). The surveyed 219 hold 39 Electron apps (the 37 told by their libraries, and Advanced REST Client and OpenMTP). 19 could be read: 13 move, 6 stay. 18 keep their downloads on servers closed to this session (Slack, Discord, Notion, Figma, Claude...), and `podman-desktop` and `gb-studio` are on blind lists.
- **24 of the 49 have no ARM Linux version of their own that was found** (Etcher, Tropy and NethLink among the surveyed). Those are what this engine is for; the other 25 are better served by their own.
- **Six real apps were prepared to the last step** (Tropy, Motrix, Valkey Admin, Freelens, NethLink, Etcher): judged, checked, Linux modules fetched, command line made. None was started.
- **Native modules: 94 of 155 are published for Linux in the very same version**, 85 of them for ARM; 23 have their source on npm; 21 are for macOS only; 17 are nobody's but the app's.
- The image reader gave back 44,282 files of eight downloads exactly as the archives' own hashes say.

## Before any of this: the app may exist for Linux already
`native_first.py CASKS NIXPKGS OUT.tsv NEEDS` compares Homebrew's whole list with nixpkgs in 10 seconds, both read as text. A match needs the same repository, the same web page, or the same name and web domain; ten were matched by hand. 55 matches picked at random and looked through held no wrong one.

- **562 of 4,004 live Mac apps exist for Linux on ARM**, 228 more only for Intel (`native-first-2026-12-25.tsv`).
- **78 of the 219 surveyed apps, with 61 % of all installs, are among them** (`native-first-2026-12-25.skip`): Visual Studio Code, Chrome, Firefox, Blender, LibreOffice, 1Password, Signal, Telegram, VLC, OBS...
- For the main agents: copy `needs/` without the apps of the `.skip` file and run `demand.py` on that, and the order follows the apps that only Darling can bring. Little falls away altogether: 6 % of the names that the 219 need are needed by those apps alone, among them all of SpriteKit, ModelIO, GLKit, OpenAL and Tcl/Tk.

## "darwin" or "linux"?
**linux.** Measured in 70 apps, 5,762 questions about the platform answered both ways:

| The main program still reaches, without looking first | told "darwin" | told "linux" |
|---|---|---|
| Mac-only names of Electron, at every start | 40 | 13 |
| the same, when something calls for it | 437 | 286 |
| Mac programs (osascript, defaults...) | 166 | 149 |
| places like ~/Library | 442 | 332 |
| apps that load a macOS-only native module at start | 1 | 0 |
| its own code for Linux | 579 | 639 |

These are upper bounds: a condition that can't be decided from the text counts as reached. Two more reasons don't show in numbers. Windows and Node's own library read the true platform, so an app told "darwin" would get two answers. And the linux branch is one that most makers test. What "linux" still leaves is what `shim/` answers.

## Rules kept
- An app with a Mac App Store receipt stays, and so does one whose maker switched on Electron's integrity check: the check belongs to the Mac engine, and starting the app on another one would go around it.
- `launch.py add` compares an app's code with the hash in its own Info.plist and every file with the hash in its archive; any change afterwards sends it back to Darling until it has been looked at again.
- Nothing is run while judging. A module's install scripts are never run, and its download has to match the registry's sha512. Builds lying beside a GitHub release have no published hash; their sha256 is printed.
- Electron before 19 stays on this kernel: Chromium before 102 can't work with 16 KB memory pages ([Asahi's list](https://asahilinux.org/docs/sw/broken-software/)). Chromium 132 up to 133.0.6943.140 gets `--nodecommit_pooled_pages` for the same reason.

## How our Linux desktop would choose
1. **The app's own Linux version for ARM, if there is one.** The Store can offer it before the .dmg is installed at all.
2. **This engine**, if `launch.py add` says that it moves. In `macapp.py`, `publish()` calls `add` after installing (the app stays in `~/.darling/Applications`), and `launch_command()` asks `which` and returns `launch.py run ID FILES` for "engine". Window name (`mac.` + identifier) and desktop entry stay the same. A line in the app's menu, "Open with Darling", calls `forget`.
3. **Darling** otherwise, and whenever `which` says "darling": no engine yet, app changed, never added.

Each engine keeps its own data; `bring-data` copies what the app saved in Darling once. Passwords and sign-ins don't come along, because each system locks them with its own key.

## Not proven
- No app and no Electron has been started. The shim ran only against a stand-in for Electron.
- Mac helper programs through `darling shell` were only checked for the right command line.
- Modules "to build" need Electron's headers and a compiler; there is no recipe for them yet.
- Windows with Node in them, menus, drag and drop, screen capture and updates need eyes on a screen.
