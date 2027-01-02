# Script launches on darling-xnu 010fc44

[This patch](change.patch) replaces the [earlier version](../change.patch) for [darling-xnu 010fc449](https://github.com/darlinghq/darling-xnu/tree/010fc4492e85ca562b9a4e672f83bb0654230264). Apply it to an unmodified checkout. The earlier patch already handled multiple arguments, comments and a longer first line. This revision fixes short plain text scripts, rejects embedded NULs and restores the Linux test broken by changes to the Apple IIgs launch path.

## What ran

The same 38 checks ran against all three versions on x86-64 Linux with GCC 14.2. The original test runner exited before compilation because it could no longer find the script branch. The revised runner reads each version's actual buffer size and includes its short-file guard.

| Runtime source | Checks passed | Scripts with expected exit status |
|---|---:|---:|
| Upstream 010fc44 | 25/38 | 0/5 |
| Original Parallax patch on 010fc44 | 34/38 | 2/5 |
| Revised patch | 38/38 | 5/5 |

| Input | Upstream | Original patch | Revised |
|---|---|---|---|
| `#!/usr/bin/env sh -e` | env exited 127 | 37 | 37 |
| `#!/bin/sh # comment` | sh exited 2 | 38 | 38 |
| `true` | ENOEXEC | ENOEXEC | 0 |
| `exit 42` with newline | ENOEXEC | ENOEXEC | 42 |
| `exit 123` with newline | ENOEXEC | ENOEXEC | 123 |

The first two programs deliberately return 37 and 38 after checking their caller's argument. The first also checks that the shell received `-e`. The other three exercise Darling's existing text fallback. It inserted a ten-byte interpreter line but searched only the original four to nine bytes, missing its newline. The new code uses the replacement length. The original four-byte minimum stays in place.

The host test compiles the actual script branch of `execve.c` and the virtual-root lookup code. It checks the loader arguments and maps the interpreter and script paths to Linux paths for five child processes. Other cases cover symlinks, file permissions, the 512-byte boundary, 249 arguments and malformed input. All 38 also passed with AddressSanitizer and UndefinedBehaviorSanitizer. Leak detection was disabled because LeakSanitizer could not run in the traced environment.

## Reproduce with Parallax

From the Parallax root on Linux with Python 3.11+, Git, Bash, a C compiler, /usr/bin/env and /bin/sh, point this at a trusted, unmodified checkout of the pinned darling-xnu source. A Darling checkout contains it under `src/external/xnu`.

```sh
python3 research/patches/script-first-line/010fc44/replay.py /path/to/darling-xnu
```

[The replay](replay.py) copies eight source and test files into a temporary repository. It feeds two prepared production changes through Parallax's repair loop with a Linux host test in place of the Foundation lab. The first change must fail. The second is offered only if the retry received the actual failure for `exit 42`. The loop runs the original and each candidate three times, checks the final version again and verifies that the temporary tree is clean. No model call or download occurs.

To exercise just the upstream runner in a disposable checkout, from the Parallax root run

```sh
patch_file="$PWD/research/patches/script-first-line/010fc44/change.patch"
cd /path/to/disposable/darling-xnu
git apply --check "$patch_file" && git apply "$patch_file" &&
  bash darling/tests/run-execve-script-interpreter-host.sh
```

## Limits

This establishes the behavior of the script branch and host interpreters. It skips the full syscall, Mach-O loader, Darling server and GUI applications. No new macOS run was made. The plain text fallback is a Darling behavior. Rejecting embedded NULs is a defensive choice without a macOS comparison. The [earlier evidence](../README.md) describes the four first lines previously checked on a Mac. The replay tests feedback and verdicts with fixed candidates and cannot estimate a model's repair rate. This AI-assisted revision still needs human review.
