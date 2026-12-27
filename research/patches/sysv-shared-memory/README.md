# System V shared memory is missing

`shmget`, `shmat`, `shmdt` and `shmctl` ended with "Unimplemented syscall" and ENOSYS.

## What it changes

They use Linux's calls and translate `struct shmid_ds`, the owners and the errors. A segment that is marked for removal can't be reached by its id any more, as in XNU; Linux would still allow it.

In `src/external/xnu` of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

Without the change the test fails at its first call (errno 78), with it it passes. It also passes on macOS 27.3, on arm64 and as x86-64 under Rosetta. Measured by hand in a Darling that was built and started.

## Not checked

The i386 and arm64 parts were compiled on an earlier version and never run. The check for a removed segment and the attaching are two calls, so another process can come in between. `shmsys` and the `kern.sysv` sysctls aren't included.

## Where it comes from

XSI, XNU's published `bsd/kern/sysv_shm.c` and `<sys/shm.h>`, and Linux's documentation. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
