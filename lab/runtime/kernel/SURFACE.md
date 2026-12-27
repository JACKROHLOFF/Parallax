# The kernel boundary: what is behind it, and what it answers wrongly

`demand.py`, `stubs.py`, `unwritten.py`, `methods.py`, `dead.py` and `inert.py` ask whether a **name** is there and whether its function has a body ("STUB: ... called", a lone `ret`). Every syscall wrapper of libsystem_kernel is there and has a body, so they call it present. They cannot see a table slot without an entry, a syscall that returns 0 and does nothing, a flag that is dropped, a flavor that is zeroes, or a number in the wrong unit. These two do:

    python3 surface.py SOURCE NEEDS           reads the source (2 s), writes surface.json   CLASS=silent TOP=n KIND=... lists; FAIL_ON=n for a watchman
    ../guest.sh build contract.c OUT && ../guest.sh run OUT        594 questions to a running Darling, 15 s; "OUT acl mmap" asks two groups only

surface.py knows 3334 entries: 62 silent, 14 partly, 74 only fail, 2050 missing (1594 of them sysctl names, most of XNU's inner life), 40 harmless, the rest done ("done" is no proof: contract.c asks). contract.c measured on 2026-12-25 (Darling c84a55145e and patches, x86_64, rootless, guest uid 0): **487 ok, 107 BAD**, the same in three runs, no group crashed or hung; every line is in contract-2026-12-25.txt. No Mac was asked: "right" is POSIX, Apple's manual or XNU's source, named beside each check.

Apps = surveyed apps (of 219) that import a function that leads there. Imports don't show flags, so for flags and options it is an **upper bound**. E = src/external/xnu/darling/src/libsystem_kernel/emulation/src, B = E/xnu_syscall/bsd/impl, D = src/external/darlingserver/duct-tape/src. "Measured" is contract.c's answer; what an app or a user would notice is a HYPOTHESIS unless it says "certain".

| # | apps | what | where | measured | noticed |
|--|--|--|--|--|--|
| 1 | 117 | `madvise(MADV_DONTNEED)`, `posix_madvise` too, **wipes private memory**: Darwin's 4 is a hint, Linux's 4 throws the pages away | B/mman/madvise.c:201 | 'D' written, 0 read back; a changed private file page falls back to the file | certain: data loss in any program that gives this hint and reads on. Which apps do: HYPOTHESIS (caches, allocators, databases) |
| 2 | 209 | `O_EXLOCK`, `O_SHLOCK` take no lock | E/conversion/fcntl/open.c:7 | second exclusive open: descriptor 4 instead of EWOULDBLOCK | "is another copy running" always says no; two writers of one file |
| 3 | 169 | `chown`, `fchown`, `lchown`, `fchownat` return 0 always, for a closed descriptor and a missing file too (`#if 0`) | B/unistd/fchown.c:7, fchownat.c:15, lchown.c:10 | `fchown(-1)` = 0; owner after chown(12345) is 0 | certain: "changed" without change. Failing where the host may not would break installers: better EBADF/ENOENT first, and keep the wanted owner as the flags are kept |
| 4 | 107 | `thread_policy_set` stores and checks nothing | D/thread.c:2562 | real-time 10/2/5 ms set, default read back; flavor 9999 is a success | HYPOTHESIS: audio threads run as ordinary ones, crackling under load |
| 5 | 74 | `getpriority` hands out Linux's raw 20 - nice | B/process/getpriority.c:4 | 20 for a new process; after setpriority(5): 15; `nice(2)` then makes 17 of it instead of 7 | certain: libc's nice(n) adds to that number, so the first `nice(5)` of a process ends at 19, the lowest priority (measured: Linux says 1, which is 20 - 19) |
| 6 | 78 | `setpriority(PRIO_DARWIN_PROCESS / _THREAD)` | B/process/setpriority.c:4 | EINVAL | background mode is refused |
| 7 | 110 | `MACH_TASK_BASIC_INFO.resident_size_max` is never written; `TASK_VM_INFO` min/max_address and region_count are 0; `TASK_ABSOLUTETIME_INFO` is refused | D/task.c:964, :1152 | max 0 with 41 MB resident | memory displays and self-tuning caches read 0 |
| 8 | 100 | `ru_maxrss` in kilobytes (macOS: bytes), `wait4` too | B/misc/getrusage.c:11, B/process/wait4.c:63 | 77772 after 64 MB | certain: 1024 times too little |
| 9 | 92 | `proc_pidinfo` pti_resident_size in pages; PROC_PIDTHREADINFO all 0 but the name | B/misc/proc_info.c:1617, :440 | 10327 for 41 MB | process lists show kilobytes for megabytes |
| 10 | 104 | `host_statistics(64)`: inactive, faults, page-ins, compressor 0; the page cache counts as active | D/host.c:368 | 495035 active, 0 inactive | "memory full" in monitors; apps that size caches by it hold back |
| 11 | 90 | `thread_info` cpu_usage is 0 | D/thread.c:2307 | 0 for a busy loop | CPU displays show 0 % |
| 12 | 39 | `LOCAL_PEERCRED`, `getpeereid`: every peer is root ("Simulate euid 0") | E/conversion/network/getsockopt.c:13 | a peer with uid 501: uid 0; no groups | a helper that lets only its own user in refuses everyone, one that trusts root trusts everyone |
| 13 | 76 | `UF_IMMUTABLE`, `UF_APPEND` are shown, not obeyed (said in the header) | E/../include/xnu_syscall/bsd/helper/misc/bsdflags.h:6 | locked file written, renamed, deleted | certain: "Locked" in Finder protects nothing |
| 14 | 1+5 | `acl_set_file` makes the file **mode 01777**: mode -1 goes to chmod, then chown to a made-up uid; `acl_set_fd`, `fchmodx_np` return 0 and do nothing, not even the mode | B/unistd/chmod_extended.c:27, fchmod_extended.c:15 | 0600 becomes 01777 | certain: a private file is writable by all |
| 15 | 46 | `mach_vm_purgable_control`: trap 11 has no slot (memory.c:1871 speaks of one) | E/xnu_syscall/mach/mach_syscall_table.c:7 | KERN_FAILURE and "Unimplemented mach trap (11)" on stderr | purgeable buffers (image caches) can't be used or are reported as errors |
| 16 | 25 | `shmget`, `shmat`, `shmdt`, `shmctl`: missing; `msgget` family too (semaphores are there) | E/xnu_syscall/bsd/bsd_syscall_table.c:248 | ENOSYS (265, 259) | Python's, Tk's and X11's shared pictures fail |
| 17 | 54 | `waitid`: si_status is Linux's signal number | B/process/waitid.c:59 | USR1 = 10, STOP = 19 | "crashed with bus error" for a USR1 |
| 18 | 153 | `execve` runs a file without x bit, and text without `#!`, with /bin/sh | B/process/execve.c:310 | a 0644 script ran | certain: "permission denied" never comes for a script |
| 19 | 132 | kevent: NOTE_EXITSTATUS (status 0), NOTE_LOWAT, NOTE_FUNLOCK, NOTE_SIGNAL are ignored; a missing pid is EBADF, not ESRCH | src/external/darlingserver/src/process.cpp:1775; libkqueue/src/linux/{read,vnode,proc}.c | exit code 7 read as 0 | a failed helper counts as a success |
| 20 | 132 | EVFILT_USER: a trigger while disabled, or together with EV_ENABLE, is lost | libkqueue/src/linux/user.c:198, common/kevent.c:234 | no event | own event loops (not libdispatch's) sleep on |
| 21 | 195 | sysctl: 63 often-asked names missing (hw.byteorder, hw.tbfrequency, hw.nperflevels, kern.clockrate, kern.ngroups, kern.ipc.somaxconn ...); **setting** a value with no old one asked for kills the program | B/misc/sysctl.c (ENOENT); include/.../bsd/impl/misc/sysctl.h:9 (writes through a NULL oldlen) | ENOENT; signal 11 | feature checks take the slow or old way; a tool that sets a value dies |
| 22 | 158 | socket options: SO_NREAD, TCP_NOPUSH, TCP_NOTSENT_LOWAT, TCP_CONNECTIONTIMEOUT, TCP_CONNECTION_INFO, LOCAL_PEERPID refused; SO_RCVBUF/SNDBUF read back doubled; an unknown one is EINVAL, not ENOPROTOOPT | E/conversion/network/getsockopt.c:7-187 | ENOTSUP; 131072 for 65536 | connect timeouts of apps not kept |
| 23 | 140 | thread names end after 15 characters for everyone but the thread itself | B/misc/proc_info.c:101 | 'a name that has' | crash reports and samplers |
| 24 | 47 | setattrlist: creation date, Finder info refused; `fsgetpath` ENOTSUP; F_GETPATH_NOFIRMLINK EINVAL | E/../include/.../setattrlist_generic.c:38; B/misc/fsgetpath.c:8; B/fcntl/fcntl.c:488 | EINVAL, 45, EINVAL | copies lose their creation date |
| 25 | 209 | O_NOFOLLOW_ANY dropped; F_SETNOSIGPIPE on a pipe forgotten by the first write; minherit missing; clock_sleep, semaphore_signal_thread only fail; getlogin() is $USER; getentropy(257) works; guards not kept | open.c:7; B/unistd/write.c:51; mach_traps.c:357, :262; B/misc/getlogin.c:17 | each measured | O_NOFOLLOW_ANY and SIGPIPE: certain, the rest rare |

Cheap and worth most: 1, 5, 8, 9, 17 are one line each; 2 is `flock()` after the open; 14 is two `if`s; 15 one table entry (even one that only says NONVOLATILE); 20 one condition. 3 and 4 need a decision.

Deliberate in Darling and therefore notes: maximum protections off (mman.c), clonefile without reflink, no IPv6 in the test machine.

Not covered: arm64; Rosetta-like modes; what only a Mac can say (si_code of kill, order of kevents, timings under load); ioctl and sysctl *values*; the 1094 "done" entries that contract.c doesn't ask; whether an app really passes a flag (that takes a trace, XTRACE).
