# Independent review of the runtime repairs (`soak` and `stress` of `claude/research-runtime` at 9dbdc6e9)

25 December 2026. Read line by line by an agent that didn't write them; own tests, none of theirs. **Verdict: take most of it, but not as it stands. Two parts break something new, one is made obsolete by upstream, one does half the job on ARM.**

## What must change first

### 1. On a 16 KB page computer, a service loses its signal handling (`stress`, `sigexc_thread_exit`) — BLOCKER for the owner's Mac
The patch gives back the signal stack of *every* thread that ends, the main thread too. The main thread's isn't its own mapping: it is a static array, `sigexc_altstack`. With 4 KB pages only the array's own pages go. With 16 KB pages the length, 65,600 bytes, is rounded up to 81,920, so **16,320 bytes of other variables vanish**.
- Measured: `sigexc.c` compiled for arm64 with Darling's flags has `_sigexc_altstack` at 0x10000 and directly behind it, at 0x20040, `_kqueue_watchers` and `_kqueue_notifiers`; what is unmapped reaches to 0x24000.
- Who meets it: every program whose main thread leaves, above all through `dispatch_main()` (services, helpers). The next signal reads `_kqueue_watchers`: a crash. The crash itself is reasoned, not seen; nothing here has 16 KB pages.
- Why their tests passed: x86_64 only, and none lets the main thread go.
- Repair: in `sigexc_thread_exit`, before `sys_munmap`: `if (mapping >= sigexc_altstack && mapping < sigexc_altstack + sizeof(sigexc_altstack)) return;`
- Proof wanted: `main_thread_leaves.c` on ARM with 16 KB pages.

### 2. A call for a thread that has ended runs on another thread (`soak`, `NSThread.m`)
Making NSThreads detached is right, but now the memory of an ended thread is used again, and `performSelector:onThread:` finds the run loop by that address.
- Measured (Darling's own Foundation in a plain Linux process, `parallel/bare`): before the patch 0 of 6 such calls went astray, **with it 6 of 6 ran on a new, unrelated thread** (`thread_ended_calls.m`).
- Repair, tried there and passing: `thread-ended-calls.patch`, on top of `soak`. It also ends a fault that was there before: waiting for an ended thread never returned; now it raises `NSDestinationInvalidException`, as macOS does (known from crash logs, not recorded by us).

### 3. "It has ended" about a child that lives (`stress`, `libkqueue/proc.c`)
Every failure to open the channel becomes `ESRCH`. The server also answers with others, such as `EMFILE` when no descriptor is left (`darlingserver/src/kqchan.cpp`, `Kqchan::setup`, and `call.cpp:1247`). libdispatch then reports the end of a program that still runs. **Upstream has repaired the same fault since and keeps the true reason** (`kevent.c` in `92d42acb50`): drop both hunks and take upstream's. Test: `exit_event_without_descriptors.c`.

## What is missing

4. **`poll` on ARM.** The repair stands in the branch `#if defined(__NR_poll)`. arm64 has no such call and takes the other branch, `ppoll`, which is unchanged (`select/poll.c`).
5. **More waits are disturbed by the Objective-C repair.** With restartable ranges on, the runtime sends all threads a Linux signal whenever it frees old caches (`emulation/src/restartable.c`). Linux ends `select`, `poll` and `epoll` early then, whatever the handler's flags. `pselect.c:117` and `:198` don't take up the wait again, so `select` can answer `EINTR` though no signal came. Reasoned from the source. Test: `waits_beside_cache_sync.c`.
6. The same call gives up after 10 s if a thread doesn't answer, and the runtime then ends the program. Not seen; think of a program stopped in a debugger.
7. `bsdthread_terminate` reads the word at the 64 KB boundary below the stack to find its mark. A thread that ends on a coroutine's stack may have nothing there. Test: `thread_ends_on_a_fibre.c`.
8. `soak/proposed.patch`: its first JSON hunk fits neither our base nor the newest source; `proposed-json-in-work.patch` does. On the newest source the hunks for `libkqueue` `kevent.c` and `proc.c` fail (3 explains why that is no loss); the rest applies.

## What holds

| Repair | How checked |
|---|---|
| exception texts, JSON objects, file handles, pipes, `NSTask` copies let go | `foundation_lifetimes.m`, ours: 13 checks, before 3 failed (150 files and 50 pipe ends left open, 500 calls out of order), after 0. Nothing let go twice in 9 JSON shapes × 8 options × 40 readings and 7 broken texts × 200 |
| `performSelector` in order | same test, 500 calls |
| the deadlock between a kqueue and `fork` (`epoll_event_dump`) | **upstream repaired it on 25 December, more thoroughly (`cb768b2bb` with `62cf8b917`): take that and drop these hunks**, see `RECHECK.md`. On our base without it they are still needed |
| restartable ranges for Objective-C caches | read. A comment in `darlingserver/duct-tape/src/task.c:1400` says they aren't acted upon; that one is never asked, the guest's own `restartable.c` does the work. Right, with point 5 |
| pipes of `posix_spawn`, late signals after `fork`, port names, `mach_msg` restart | read, no fault found; needs their storms again after the changes above |

## Verification queue (whole Darling needed)

Build with the patches as proposed first (tests 1 to 4 should show the faults), then with the changes. Every test must pass on macOS too. All: `clang -o t NAME.c && ./t`.

| # | Test | Where | Proposed patch | After the change |
|---|---|---|---|---|
| 1 | `main_thread_leaves.c` | **ARM, 16 KB pages** | crash expected | passed |
| 2 | `exit_event_without_descriptors.c` | any | FAIL "nobody says that it has ended" | passed |
| 3 | `waits_beside_cache_sync.c` | any | FAIL for select and pselect, on ARM poll too | passed |
| 4 | `thread_ends_on_a_fibre.c` | any | crash expected | passed |
| 5 | `thread_ended_calls.m`, `foundation_lifetimes.m` | any | first fails, second passes | both pass |
| 6 | `runtime/stress` and `runtime/soak` again, 5 times each | x86_64 and ARM | known | as before |
