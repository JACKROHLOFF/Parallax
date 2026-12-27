# darlingserver took all of the computer's memory, 22 December 2026

**What happened.** At 01:42:41 a `darlingserver` in a test sandbox began to grow. 21 seconds later it had 17 GB of memory and 18.5 GB of swap, and the kernel ended it, together with the desktop's apps (`kernel.txt`). The sandbox had no memory limit then.

**Cause.** `MessageQueue::receiveMany()` reads a socket until a batch comes back short or empty. An event channel (`Kqchan`, a SOCK_SEQPACKET pair) whose other end has closed never does that: the kernel answers every read with an empty message, so each batch of 16 is full and there is never an `EAGAIN`. When a Mac program ends between the server's `epoll_wait()` and its `recvmmsg()`, the server never leaves the loop. It answers nobody any more, and queues empty messages.

**What grows** (`*-stopped.txt`; per empty message, all from `receiveMany()` called by the handler in `Kqchan::setup()`):

| Bytes | What |
|---|---|
| 512 | a block of the queue, `std::deque<Message>` |
| 256 | the message's receive buffer |
| 64 | its control header |

About 1 to 2 GB a second.

**Whose bug.** Darling's own. The unmodified build does it, and none of our patches touches `message.cpp` or `kqchan.cpp`. The new QuartzCore has no part in it: the server doesn't load it.

**Same work on every build** (`endings.jsonl`): small programs that wait for messages, 12 at a time, ended over and over. "Runs away" is with the seconds until the server passed 400 MB; otherwise how many programs ended without harm.

| How the program ends | Unmodified | Our 548b0140 | with the new QuartzCore | with the fix |
|---|---|---|---|---|
| closes its queue first, then ends | fine, 3096 | fine, 3060 | fine, 3036 | fine |
| quits: `exit()` | runs away, 6.0 s | runs away, 0.5 s | runs away, 0.3 s | fine, 13452 |
| SIGTERM | runs away, 0.9 s | runs away, 0.3 s | runs away, 0.6 s | fine, 1740 |
| SIGKILL | runs away, 1.2 s; one run of 22 s without | runs away, 1.9 s | runs away, 3.9 s; one run of 22 s without | fine, 12360 |

So an ordinary quit is no safer than a forced one. It is a matter of chance: under real apps we have seen it once.

With a real app on the fixed server: VLC opened a film, played it and quit normally 20 times in one Mac folder (`suite/cycles.py`, 20 of 20). All of Darling's processes together held 538 MB in the first round and 524 MB in the last, with 19 to 20 processes and 419, then 398 open files: nothing grows. Twelve starts in a row ended by SIGKILL left it healthy as well.

**Not proven.** The server that crashed the computer left no picture of its memory. How fast it grew, that its memory was densely filled, that it had a disk image and a new Mac folder to serve with many short programs, and that it answered nobody all fit this cause; nothing else was found that does.

**Tests**

- `tests/run-host.sh message_recv_closed` in darlingserver (part of `closed-channel.patch`): the real function on a closed socket. Fails without the fix after one second and 566 MB, passes with it. `host-test.txt`
- `python3 -B suite/maclab.py smoke SOURCE BUILD --only server-ends`: programs that end in a real Darling. FAIL on 548b0140, PASS with the fix. It relies on chance, with hundreds of tries a second.
- `suite/channel_compare.sh stopped 8 1`: no chance involved. A listener inside the unmodified server ends every Mac program at the critical moment.

**Limits now.** Every sandbox has a limit for memory and one for swap, and all sandboxes together have one too (`suite/sandbox.sh`). `suite/limit_check.sh` checks that `darlingserver` is under them.
