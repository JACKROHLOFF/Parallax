# The first line of a script is one word too few

**[Updated patch and replay for darling-xnu 010fc44](010fc44/README.md)** — This revision also handles short text scripts and runs five shell programs on Linux. The original patch and its results are preserved below.

What follows the interpreter in a script's first line was handed on as one argument, as Linux does it. `#!/usr/bin/env bash -e` ended with "env: bash -e: No such file or directory", and `#!/bin/sh # comment` gave the comment to the shell. Only 256 bytes were read.

## What it changes

The line is split as in XNU: it ends at a line feed or a `#`, spaces and tabs separate the words, and 512 bytes are read. A line without an interpreter is `ENOEXEC`.

In `src/external/xnu` of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

`darling/tests/run-execve-script-interpreter-host.sh` runs on Linux without a build of Darling. Five of its eight new cases fail without the change; with it all pass, and so do the old ones.

Repeated once on darling-xnu `607cfe513` with the same result. [Eight patches in a Darling that was built and started](../../whole-darling/README.md) has the recordings and the scripts.

### On macOS

macOS 27.3 reads four first lines as this patch does: one without arguments, one with several between spaces and tabs, one with a comment, and `#!/usr/bin/env` with an argument.

## Not checked

Not tried in a running Darling. Noticed and left alone: a text file shorter than ten bytes without `#!` is still refused.

## Where it comes from

`exec_shell_imgact()` and `exec_extract_strings()` in XNU's published `bsd/kern/kern_exec.c`, which is part of Darling. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
