# The fast lab

`parallax fast` runs Darling's own Foundation and AppKit as an ordinary Linux process. Nothing has to be built or installed besides the files that these frameworks need, so a change can be tried a few seconds after it was typed.

```sh
git clone https://github.com/JACKROHLOFF/Parallax && cd Parallax
git clone --depth 1 --recurse-submodules --shallow-submodules --jobs 8 https://github.com/darlinghq/darling ~/darling   # some GB

python3 -m parallax fast setup --source ~/darling     # says what is missing on your computer; then two to three minutes on 4 processors
python3 -m parallax fast run examples/hello.m         # any program that uses Foundation or AppKit
```

Now change something in `~/darling/src/external/foundation` or `~/darling/src/external/cocotron`, and run it again. Only what you changed is compiled.

| Command | |
|---|---|
| `fast run PROGRAM.m` | compiles what changed in Darling, then runs your program. A crash is told with Darling's function names |
| `fast prove PATCH...` | takes the test out of a patch, runs it on your source without the patch and with it, and puts your source back. *proven* means: failed before, passes after |
| `fast calls foundation` | asks 15,554 generated calls whose answers macOS 27.3 gave, and shows what differs. `fast calls foundation NSString` asks one class |

## Measured

27 December 2026, Darling `ade0a52cb` unmodified, 4 processors, Ubuntu 24.04:

| | |
|---|---|
| `setup` | 2 minutes 27 seconds, 1,808 files |
| `run` after nothing changed | 3.4 seconds |
| `run` after a change in one file | about a second more |
| `prove`, a change in one or two files | about 7 seconds |

## What it can't tell you

- **It isn't Darling.** Its kernel interface, `launchd`, services, the window system, sound, video and the graphics card aren't there; a small stand-in answers for the system library, and windows are drawn into memory. A change that works here still has to be tried in a Darling that was built and started.
- x86-64 only.
- It uses the ICU 74, libxml2 and FreeType of Ubuntu 24.04 instead of Darling's own, so some texts and measures differ. Other distributions haven't been tried.
- `proven` says that a patch does what its own test asks. It doesn't say that nothing else broke.

The machinery is in [`lab/parallel/bare`](../lab/parallel/bare/README.md). Its insides are dense, and tidying them up is very welcome.
