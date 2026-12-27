# An ending thread leaves memory and a port name behind

Each thread that ended left two memory regions (its signal stack and the guard page) and a dead Mach port name. It also told the joiner that it was over while it still ran on the stack that the application had given it, so a program that unmaps this stack after `pthread_join()` could crash.

## What it changes

`sys_bsdthread_terminate()` moves to the thread's signal stack and follows the order of `_bsdthread_terminate()` in libpthread: free the stack, tell the joiner, drop the port name. The signal stack goes last. It is marked with Linux's `SS_AUTODISARM`; where that can't be set, the old way is used.

In `src/external/xnu` of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

500 threads of each of five kinds: 1000 regions left without the change, 0 or 1 with it; port names 500 and 0. **A cancelled thread still leaves its port name** unless `signal-thread-port` is there, too: the test passes completely only with both. The test also passes on macOS 27.3, on arm64 and as x86-64 under Rosetta. Measured by hand in a Darling that was built and started.

## Not checked

The i386 and arm64 parts were compiled on an earlier version and never run. A thread that ends in a handler on the application's own signal stack still leaves its stack.

## Where it comes from

Apple's published libpthread source, which is part of Darling, POSIX, and Linux's sigaltstack(2). The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
