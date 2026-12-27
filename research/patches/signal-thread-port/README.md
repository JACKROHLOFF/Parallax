# Each signal leaves a reference to the thread port behind

`sigexc_handler()` and the suspend branch of `sigrt_handler()` call `mach_thread_self()` and never use the result. That call adds a reference which the caller has to give back, so each signal leaves one, and after the thread has ended its port name stays in the task. `pthread_cancel()` shows it easily, because it wakes a sleeping thread with such a signal.

## What it changes

The two calls are gone.

In `src/external/xnu` of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

500 signals each, references to the thread's port before and after: with a handler 1 → 501 without the change, 1 → 1 with it; `thread_suspend()` and `thread_resume()` the same. Measured by hand in a Darling that was built and started.

### Again, in a whole Darling

Darling `375a89756` with darling-xnu `607cfe513`, built and started, x86_64 and i386: without the change the test fails 5 of 5 times, with it alone it passes 5 of 5, and with all eight patches of that run, too. [Eight patches in a Darling that was built and started](../../whole-darling/README.md) has the recordings and the scripts.

### On macOS

macOS 27.3: the test passes 5 of 5 times, on arm64 and as x86-64 under Rosetta.

## Not checked

Not built for arm64.

## Where it comes from

The contract of `mach_thread_self()` and `mach_port_deallocate()` in the public Mach headers. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
