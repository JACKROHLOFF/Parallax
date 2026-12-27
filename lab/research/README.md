# Compatibility research, across all areas

Made on 25 December 2026 on `claude/clever-clarke-vs4j2n` at `7515f45f` (17:33 UTC), in a cloud container without Darling. Everything here runs with Python 3 alone, on the recordings that are in this repository; the tools of `farm/` and `seam/` are used, not copied.

| Start with | |
|---|---|
| `REPORT.md` | the causes in order, what not to do first, where the measuring misleads |
| `manifest.json` | the same for programs: `ranked[]` with `id`, `functions`, `apps`, `darling`, `cause`, `next`; `beneath.steps[]`, the system layer under every app; `measuring[]`; `from the other parts[]` |

Single bugs with their test results: branch `claude/darling-bug-report`, `lab/bugs/INDEX.md`.

| Tool | Question it answers | Time |
|---|---|---|
| `families/families.py demand` | which kinds of functions do people's apps have on macOS, and what lies behind each? | 1 s |
| `families/families.py unlock` | on how many functions' ways does each kind stand? | 1 s |
| `families/families.py only FAMILY 8 > only.json` | which functions, in which apps, try one repair? Then `ONLY=only.json farm/farm.py run TAG PARTS APP...` | 1 s |
| `families/families.py score NEW OLD` | what does a run do the same as macOS, by family, and which functions did the older run do that this one doesn't? Ends with 1 if one was lost | seconds |
| `forecast/get_tree.sh FOLDER` | Darling's source as last saved here, for reading | 15 s to a minute |
| `forecast/source_index.py`, `forecast/forecast.py` | which recorded functions meet a method that Darling lacks or leaves empty? | 20 s |
| `forecast/validate.py FORECAST TAG...` | is that forecast right? Held against runs | 1 s |
| `settle_gates.py GATES INDEX TREE gates.json` | which gaps of the discovery audit are still open in the newest saved source? | 10 s |
| `rank.py FORECAST [FINDINGS...]` | writes `REPORT.md` and `manifest.json` anew, with counts taken anew | 2 s |

Tests: `cd families && python3 -B -m unittest test_families` (9 s; macOS's recordings taken for a run, whole and damaged). `tests/appkit-window-validates-interface-items.m` is for the lab (`cloud/t.sh`) and for macOS; **it has run on neither yet**, only its syntax was checked.

To write the report again:

```sh
forecast/get_tree.sh /tmp/darling-read
python3 -B forecast/source_index.py /tmp/index.json /tmp/darling-read/tree/src --written /tmp/darling-read/written
python3 -B forecast/forecast.py /tmp/index.json /tmp/forecast.json
python3 -B settle_gates.py DISCOVERY/out/gates.json /tmp/index.json /tmp/darling-read gates.json
python3 -B rank.py /tmp/forecast.json DISCOVERY/findings/*.json RUNTIME/findings.json   # folders discovery-audit and runtime of the branches claude/discovery-audit and claude/research-runtime
```

The lists named in `farm/reference/BLIND` stay shut: the tools here never open them, and `farm/against.py` leaves them out too since 25 December, 16:40 UTC.

## Faster, broader, more by itself

1. **Commit every run's packed results** (about 70 KB). Without them no other session can check a number, find a regression or learn from a run.
2. **Record a few apps twice with the explorer on macOS.** Nobody knows yet how alike macOS is to itself in `functions.py`: that is the real 100 %.
3. **Begin each session with `discover.py`** (branch `claude/discovery-audit`): one worklist with lasting names, in a minute. Its gates of 24 December are partly repaired: `gates.json` here says which.
4. **After a repair, run its family, not all apps:** `only` names the functions, `score NEW OLD` says what it brought and what it broke. That can run without anybody.
5. **Count "reached" and "same once reached" apart.** The first is repaired by windows and menus, the second by answers.
6. **Choose apps to record by what they link and nobody has recorded,** not at random: new methods in each list fell from 3,065 to 155 (discovery audit).
