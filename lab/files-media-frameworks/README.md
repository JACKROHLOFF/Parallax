# Files, media and system frameworks: tests, workflows and tools

For the agents that repair and test Darling. The faults themselves are in the shared bug report (branch `claude/darling-bug-report`, `lab/bugs/files-*.md`); `manifest.json` lists them by how many of the 219 surveyed apps could meet them, with the tests that show them.

    ./run.sh mac.json                                    # on a Mac: the tests must pass there first, or they prove nothing
    ./run.sh darling.json                                # in Darling, where clang and the SDK are
    BARE=.../parallel/bare TREE=... WORK=... ./run.sh bare.json     # on Darling's own code in a plain Linux process (branch claude/darling-parallel, parallel/bare)
    ./compare.py mac.json darling.json                   # check by check what macOS does and the other doesn't; ends with 1 if something differs
    ./manifest.py BUGS_FOLDER                            # writes manifest.json anew

| | |
|---|---|
| `tests/files-*`, `media-*`, `image-*`, `text-*`, `framework-*` | one fault each |
| `tests/workflow-*` | what an app does from beginning to end, on made-up data: an editor's document, a picture converter, a recorder, a film, a helper program with settings and a server, "Save as PDF" |
| `tools/cshallow.py` | C functions that apps import and that ignore an argument, always answer the same, or are stubs. No test finds these when they answer "fine" |
| `tools/unanswered.py` | generated methods that take a block and never call it: the app waits for ever |
| `tools/raises.py` | generated methods that raise on every call |

Each check prints `ok NAME` or `FAIL NAME: got ..., expected ...`; the program ends with 0, 1, or 77 when it was skipped, and `run.sh` never counts that as a pass. `framework-login-item` changes login items, so `run.sh` leaves it out: start it by hand on a test Mac with the word `really`.

**The three tools need** Darling's source with the project's patches, the generated frameworks unpacked (`factory/objc/written/*.tar.xz`, one folder each) and `compat/demand/needs-*.tar.xz` unpacked. They take under a minute, and with `JSON=file` they write what they found, so a number that grows can stop a change.

`results/`: what the tools found (`raises`, `unanswered`, `cshallow`) and the Linux trial of 11 tests on Darling's own code. No test here has run on macOS yet.
