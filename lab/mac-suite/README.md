# maclab: independent tests for our Linux desktop's Mac apps

Everything here is local. Nothing is installed, activated, pushed or signed in. Delete this folder to remove it all (the built packages then go at the next Nix clean-up).

## Run it

Test a new cloud commit in one go: fetch, build, smoke test, compare with the baseline.

    python3 -B ~/maclab-darling-lab/suite/maclab.py rerun COMMIT

Parts of it, by hand:

    suite/build.sh src/checkpoint builds/8c7ddb49
    python3 -B suite/maclab.py smoke src/checkpoint builds/8c7ddb49
    python3 -B suite/maclab.py deep src/checkpoint builds/8c7ddb49 --only firefox-darling
    python3 -B suite/maclab.py compare runs/RUN-A runs/RUN-B

Each run makes `runs/<time>-<commit>-<mode>/` with `SUMMARY.md`, `run.json` and a folder per case (steps, logs, pictures of the test desktop only).

## States

PASS, FAIL (good evidence, wrong result), INVALID (the evidence can't be trusted), BLOCKED (couldn't be tried), NOT RUN (an earlier step it needs didn't pass). Anything but PASS in a requested case keeps the whole run from passing.

## What keeps it away from your desktop

`suite/sandbox.sh` gives each case its own processes, home, /tmp, runtime folder, hidden desktop, clipboard and sound server. Your home folder and sockets don't exist in there. `separate.py` checks that before each case. A sandbox may take 6 GB of memory (`MACLAB_MEMORY`) and 256 MB of swap, all sandboxes together 14 GB and 512 MB; over that, the sandbox ends and nothing else. It doesn't start with less than 10 GB of the disk free. A run stops by itself when less than 3 GB of memory is free; builds use one job and three cores and stop below 5 GB.

## Files

- `suite/checks.py` strict checks, `suite/selftest.py` the injected failures, against the checkout's own checker too
- `suite/page/`, `suite/film.py` the numbered page and film; `suite/firefox.py` native and Mac Firefox; `suite/vlc.py`; `suite/lab.py` the checkout's own lab, read strictly
- `suite/channel_ends.py`, `channel_compare.sh`, `server_memory.py`, `server_compare.sh` how much memory Darling's server takes while programs end, on several builds at once; `server_spy.c` listens inside an unmodified server; `limit_check.sh`
- `suite/mactest.sh FILE.c FILE.m …` builds Darling's own guest tests and runs them in one Mac folder (`ARCHS="arm64 x86_64"`); `RUNNER=mactest_crash.sh` shows where one crashed, `RUNNER=mactest_stack.sh` where one stands still
- `suite/debug.sh first_look.sh APP` opens an unpacked app for some seconds: its windows, what it said, a photo, whether ⌘Q ends it. `appcrash.sh APP` where it crashed, `where.sh APP SECONDS` what it is doing, `shellrun.sh 'COMMAND'` a command inside Darling
- `lay_now.sh`, `suite/lay.sh` put freshly built parts over a package, new files too, so nothing is packaged for a try
- `suite/probes/` small Mac programs: new processes, shared pictures, Metal
- `suite/darling.nix`, `suite/build.sh` the checkout's own package, unactivated. `condition` in a build folder says whether it needed the path fix.
