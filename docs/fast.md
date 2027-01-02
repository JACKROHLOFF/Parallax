# The fast lab

`parallax fast` runs Darling's own Foundation and AppKit as an ordinary Linux process. Nothing has to be built or installed besides the files that these frameworks need, so a change can be tried a few seconds after it was typed.

```sh
git clone https://github.com/JACKROHLOFF/Parallax && cd Parallax
git clone --depth 1 --recurse-submodules --shallow-submodules --jobs 8 https://github.com/darlinghq/darling ~/darling   # 8 GB

python3 -m parallax fast setup --source ~/darling     # says what is missing on your computer; then three to six minutes
python3 -m parallax fast run examples/hello.m         # any program that uses Foundation or AppKit
```

Now change something in `~/darling/src/external/foundation` or `~/darling/src/external/cocotron`, and run it again. Only what you changed is compiled.

| Command | |
|---|---|
| `fast run PROGRAM.m` | compiles what changed in Darling, then runs your program. A crash is told with Darling's function names |
| `fast prove PATCH...` | takes the test out of a patch, runs it on your source without the patch and with it, and puts your source back. *proven* means: failed before, passes after |
| `fast calls foundation` | asks 15,554 generated calls whose answers macOS 27.3 gave, and shows what differs. `fast calls foundation NSString` asks one class |
| `fast failing` | which of Darling's own tests fail here each time. `--draw 5` takes five of them by lot |
| `fast find foundation` | writes tests for methods that Darling answers otherwise than macOS, see below |
| `fast confirm FOLDER` | on a Mac: does macOS pass them? |
| `fast campaign --agent COMMAND --budget N --out FOLDER` | prioritize failures, retry edits and verify one cumulative patch |
| `fast repair TEST --agent COMMAND` | an experiment, see below |

## Measured

28 December 2026, Darling `41869cb1` unmodified, a cloud computer with 12 processors, Ubuntu 24.04, by somebody who starts with an empty home folder:

| | |
|---|---|
| `setup` | 3 minutes, 1,821 files. On GitHub's computers with 4 processors between 3 and 5½ minutes |
| `run` after nothing changed | 4 seconds |
| `run` after a change in one file | 6 seconds |
| `prove` with one patch | 16 to 23 seconds |
| `prove` with several, for each | 11 to 15 seconds |
| `calls foundation` | 14 seconds, and a minute more the first time |

## Compared with a complete Darling

What does the lab save? We measured both on the same cloud computer with 12 processors, on 28 December 2026. The complete Darling is `375a89756`, built from unmodified source for 32 and 64 bits.

| | Fast lab | Complete Darling |
|---|---|---|
| From the source to a Foundation that runs | 3 minutes | 6 minutes, if a nightly build is installed and you build only Foundation |
| The same for AppKit | the same 3 minutes | 10 minutes more |
| Everything | | 69 minutes, 33,855 steps |
| An edit in `NSString.m`, until a test has answered | 4 seconds | 5 seconds: 4 to compile, 1 to install, less than a half to run |
| An edit in `NSWindow.m` | 5 to 6 seconds | 9 seconds |
| Room, besides the source | 1 GB | 6 GB |

**So with a complete build at hand, an edit there is about as quick.** What the lab adds then is macOS's answers, `prove`, and that it needs no installation: nothing of your own Darling is touched, and it runs on GitHub's free computers.

**Does it answer the same?** We asked both 33,162 calls. In 99 of 100 the answer was the same: 99.2 % in Foundation, 98.9 % in AppKit. [examples/same-answers](../examples/same-answers/README.md) has the answers of both, and says what differs.

## From a difference to a test

Most of what differs from macOS has no test yet. `fast find` writes one, in the manner of Darling's own, from the recorded calls:

```sh
python3 -m parallax fast find foundation --draw 5 --seed 1 --out cases   # five methods by lot; without --draw all of them
python3 -m parallax fast find foundation NSString --out cases            # or one class
```

Each case is three files: `NAME.m` is the test, with up to four calls that differ and up to three that are right already. `NAME.sealed.m` holds the other calls that differ. `NAME.json` says which are which. Copy the folder to a Mac:

```sh
python3 -m parallax fast confirm cases      # needs Xcode's command line tools, and nothing of Darling
```

This compiles both programs and runs them three times each, on an Apple processor also as Intel programs (with Rosetta), because Darling's are, in a sandbox that can't write, reach a network or ask a service. Only a test that macOS passes there is worth anything. It catches answers that depend on the time, answers that were recorded wrongly, and mistakes of `fast find` itself.

`fast repair cases/NAME.m` then takes the case like one of Darling's own tests. It refuses one that no Mac has passed. After the repair it asks the sealed calls, too: if some still differ, the outcome is *repaired in part*. So a change that only learns the shown answers by heart is found out. **Keep the sealed files and the recorded answers away from the agent**: they are in this repository.

It covers Foundation. Answers that can't be written down in plain code are left out, such as objects of private classes and texts that the recording cut off. The calls are generated, so some are odd ones that no application makes. A test says what macOS does, not that it matters.

## Accumulate repairs with an agent

After fast setup, use a disposable, clean Darling checkout and a trusted coding command that reads a task from standard input, edits files in its current directory and exits zero on completion. Run in an isolated environment. Parallax restores tracked edits but does not sandbox the agent. Keep personal files, credentials and the judge's recordings out of its reach. Give each concurrent worker its own checkout, work folder and output directory.

```sh
# Set AGENT to your command first. Choose a new directory for the first run.
python3 -m parallax fast campaign --agent "${AGENT:?set AGENT}" \
  --budget 10 --attempts 2 --minutes 15 --out trial-01

# Recheck the selected patch and continue with another ten invocations.
python3 -m parallax fast campaign --agent "${AGENT:?set AGENT}" \
  --budget 10 --attempts 2 --minutes 15 --out trial-01 --resume
```

The budget counts invocations of your coding command. Each invocation may make multiple model requests. The time limit applies to each invocation. Budget separately for testing. The lab runs its full suite and recorded calls three times for a baseline and again three times to validate each proposed gain, in addition to the usual repair checks.

1. The queue starts with Darling tests that consistently fail, crash or time out. Shared diagnostic messages go first. Their frequency is a scheduling hint. Every test still gets its own verdict.
2. The agent sees the last accepted changes in the working tree and one failing test. A retry includes the previous diagnostics and a bounded excerpt of the cumulative diff.
3. If the candidate passes, Parallax restores the checkout, reapplies the complete diff and runs three full rounds. The target must pass consistently. Every previously stable passing test and matching recorded call must still pass across those rounds. Patches flagged for human review stay outside the combined patch.
4. Parallax keeps new gains as regression checks, removes cases fixed along the way and reorders remaining targets. The queue covers the original failing tests. Use `fast repair` separately for generated cases confirmed on a Mac.
5. Each completed attempt updates `campaign.json`. A failed command with a nonzero exit pauses the queue. Resume rechecks the revision, lab, selected patch and protected results. If interrupted during an edit, inspect the working tree before resuming. Runs on the same source cannot overlap.

**Review the patch named by the journal's `patch` field**, relative to the results directory. Each candidate contains the full set of proposed edits against the original revisions. Applying the files in sequence would repeat earlier changes. No patch is merged. Exit status 0 means no queued or consistently failing targets remain, 1 means work remains and 3 indicates a setup or execution error. Skips and unstable results are outside this verdict.

### Reproduce a campaign without an AI service

[The Linux replay](../research/patches/script-first-line/010fc44/campaign_replay.py) uses the [pinned Darling script checks](../research/patches/script-first-line/010fc44/README.md). It exposes each of 38 host assertions as a target and uses two prepared edits. The first raised the passing count from 25 to 34. After a checkpoint and resume, the second brought it to 38 and the original tree was restored. This tests cumulative verification. It does not measure a model's coding ability, full Darling or application compatibility.

```sh
python3 research/patches/script-first-line/010fc44/campaign_replay.py /path/to/darling-xnu
```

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

The outcome is one of *repaired*, *repaired in part*, *repaired, but others are lost*, *still fails*, *doesn't compile*, *out of reach*, *ruled out*, *declined*, *no answer* and *no case*. Every attempt is kept in `attempts/` with its patch, also those that came to nothing. Nothing is merged, and the source is put back as it was, in all of the repositories that Darling consists of.

Add `--attempts 2` to let the agent try again after a compiler error, a failed test, a partial repair or a regression. The default is one call per test. Each retry starts from the original source with the last result and up to 6,000 characters of the diff. It sees counts for held-out calls. Their IDs and answers stay out of the prompt. A repeated identical patch ends retries. A success, refusal, timeout, invalid change or missing case also stops the loop. The command saves every attempt separately and succeeds only if every requested test finishes with a full repair.

**The agent isn't walled in.** It can do whatever its command may do on your computer; run it in a container or on a machine of its own. [examples/exam/closed.py](../examples/exam/closed.py) is such a container, without git history and with no network but the model's service.

**How well does it work?** In [an exam](../examples/exam/README.md) with 11 cases a language model repaired 10 and rightly declined one. They were small, and each had a test that says what macOS does.

**A test that fails here isn't always a fault of Darling's.** The lab lacks a screen, services and some of Darling's own libraries. Try the test in a whole Darling before you believe that there is something to repair.

## What it can't tell you

- **It isn't Darling.** Its kernel interface, `launchd`, services, the window system, sound, video and the graphics card aren't there; a small stand-in answers for the system library, and windows are drawn into memory. A change that works here still has to be tried in a Darling that was built and started.
- x86-64 only.
- It uses the ICU 74, libxml2 and FreeType of Ubuntu 24.04 instead of Darling's own, so some texts and measures differ. Other distributions haven't been tried.
- `proven` says that a patch does what its own test asks. It doesn't say that nothing else broke.

The machinery is in [`lab/parallel/bare`](../lab/parallel/bare/README.md). Its insides are dense, and tidying them up is very welcome.
