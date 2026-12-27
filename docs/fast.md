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
| `fast failing` | which of Darling's own tests fail here each time. `--draw 5` takes five of them by lot |
| `fast repair TEST --agent COMMAND` | an experiment, see below |

## Measured

27 December 2026, Darling `ade0a52cb` unmodified, 4 processors, Ubuntu 24.04:

| | |
|---|---|
| `setup` | 2 minutes 27 seconds, 1,808 files |
| `run` after nothing changed | 3.4 seconds |
| `run` after a change in one file | about a second more |
| `prove`, a change in one or two files | about 7 seconds |

## An agent repairs, the lab judges

`fast repair` takes one of Darling's own failing tests, hands it to a coding agent, and judges what the agent did, with nobody in between:

```sh
python3 -m parallax fast failing --draw 1
python3 -m parallax fast repair external/foundation/tests/some-test.m --agent 'your-agent --its-options'
```

The agent is any command that reads the task from its input and works in the current folder, which is Darling's source. It is believed in nothing:

1. The test has to fail three times in a row before anything is asked of the agent.
2. A change to any test, to the lab, or with a trick that [reading finds](../parallax/repair.py) is ruled out.
3. After the change the test has to pass three times in a row.
4. Then all of Darling's tests and the recorded answers of macOS run again. What worked before and doesn't now is asked three times, then named as lost.

The outcome is one of *repaired*, *repaired, but others are lost*, *still fails*, *doesn't compile*, *out of reach*, *ruled out*, *declined*, *no answer* and *no case*. Every attempt is kept in `attempts/` with its patch, also those that came to nothing. Nothing is merged, and the source is put back as it was, in all of the repositories that Darling consists of.

**The agent isn't walled in.** It can do whatever its command may do on your computer; run it in a container or on a machine of its own. [examples/exam/closed.py](../examples/exam/closed.py) is such a container, without git history and with no network but the model's service.

**How well does it work?** In [an exam](../examples/exam/README.md) with 11 cases a language model repaired 10 and rightly declined one. They were small, and each had a test that says what macOS does.

**A test that fails here isn't always a fault of Darling's.** The lab lacks a screen, services and some of Darling's own libraries. Try the test in a whole Darling before you believe that there is something to repair.

## What it can't tell you

- **It isn't Darling.** Its kernel interface, `launchd`, services, the window system, sound, video and the graphics card aren't there; a small stand-in answers for the system library, and windows are drawn into memory. A change that works here still has to be tried in a Darling that was built and started.
- x86-64 only.
- It uses the ICU 74, libxml2 and FreeType of Ubuntu 24.04 instead of Darling's own, so some texts and measures differ. Other distributions haven't been tried.
- `proven` says that a patch does what its own test asks. It doesn't say that nothing else broke.

The machinery is in [`lab/parallel/bare`](../lab/parallel/bare/README.md). Its insides are dense, and tidying them up is very welcome.
