# An ending thread leaves memory and a port name behind

> **Not proven. Please don't adopt it as it is.** This page said otherwise until it was measured again on 27 December 2026, in Darling `375a89756` with darling-xnu `607cfe513`:
> - **x86-64: it still crashes now and then.** Signal 11 in 3 of 40 runs with this patch alone, and in 5 of 40 together with the others, each time in the last check, where the program unmaps a thread's stack right after `pthread_join()`. That is one of the faults that the patch is meant to repair.
> - **i386: it does harm.** `sigaltstack()` in the destructors of an ending thread fails (520 errors) in 10 of 10 runs with the patch and in 0 of 5 without it. The memory still leaks.
> - The cause isn't known. A guess that nobody tested: after the joiner was woken, the ending thread still runs code that may use its thread data, which the joiner may free.
>
> The leaks on x86-64 do look repaired. Finding the rest of the crash would be a real help.

Each thread that ended left two memory regions (its signal stack and the guard page) and a dead Mach port name. It also told the joiner that it was over while it still ran on the stack that the application had given it, so a program that unmaps this stack after `pthread_join()` could crash.

## What it changes

`sys_bsdthread_terminate()` moves to the thread's signal stack and follows the order of `_bsdthread_terminate()` in libpthread: free the stack, tell the joiner, drop the port name. The signal stack goes last. It is marked with Linux's `SS_AUTODISARM`; where that can't be set, the old way is used.

In `src/external/xnu` of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

The first measurement, on Darling `ade0a52cb` with x86-64 only. It doesn't say how often the test was run, and the crash above wasn't seen:

500 threads of each of five kinds: 1000 regions left without the change, 0 or 1 with it; port names 500 and 0. **A cancelled thread still leaves its port name** unless `signal-thread-port` is there, too: the test passes completely only with both. The test also passes on macOS 27.3, on arm64 and as x86-64 under Rosetta. Measured by hand in a Darling that was built and started.

[Eight patches in a Darling that was built and started](../../whole-darling/README.md) has the recordings and the scripts.

## Not checked

The arm64 part was compiled on an earlier version and never run. A thread that ends in a handler on the application's own signal stack still leaves its stack.

## Where it comes from

Apple's published libpthread source, which is part of Darling, POSIX, and Linux's sigaltstack(2). The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
