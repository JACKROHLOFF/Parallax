# Examples

| File | What it is |
|---|---|
| `garden.m` | a small AppKit application to try things on: menus, a dialog, a second window. `python3 -m parallax build examples/garden.m` |
| `before.jsonl`, `after.jsonl` | recorded runs of 73 real applications on two versions of Darling |
| `planted/` | a calibration with `garden.m`: `0` nothing planted, `1` `-[NSWindow setTitle:]`, `2` `-[NSControl setStringValue:]`, `3` `-[NSAlert runModal]`, each before and after |
| `rates.py` | the error rates of the judge, simulated |
| `search_rates.py` | how often `bisect` names the right change, and how often `git bisect` does, simulated |
| `repair-trial/` | `fast repair` with five stand-ins for the agent: does it judge rightly? |
| `exam/` | `fast repair` with a language model, 11 cases: what it repaired, what it declined, and why that proves less than it seems |
| `same-answers/` | does the fast lab answer like a complete Darling? 33,162 calls, asked on both sides |
| `check.py` | do the recordings still give the numbers that the documents name? |

## The 73 applications

Both versions are Darling with the work of the research project that Parallax comes from: "after" is some days of repairs later than "before". Neither is a Darling release, so don't read the numbers as a statement about Darling.

The applications are free to download, most of them open source. They were drawn by lot, and no code names one of them. But between the two versions the failures of many were read, and what was repaired came from there. So the recordings show progress on *known* problems. **They say nothing about how an application would do that nobody has looked at**; that takes a set that stays sealed. We measured one, and found no gain that chance couldn't explain: see [STATUS.md](../STATUS.md#not-shown).

Each ran up to three times on each side, on one x86-64 Linux computer without a graphics card, and the versions one after the other rather than in turns, which is weaker than what `trial` does.

There is one fact for each application, "works at first sight": it starts, shows a window with something in it, doesn't say that it can't run, and goes on without a crash. That is a low bar. It doesn't mean that the application can be used.

These runs come from the research project's own runner, which writes the same format; Parallax's runner is a new one. So the recordings show what the judge does with real data, not what the explorer finds.

What they say, with `python3 -m parallax compare examples/before.jsonl examples/after.jsonl`:

- 17 of them worked at least once before, 36 after; in every run, 15 and 26
- For no single application is that proven: three runs aren't enough, and the judge says "perhaps better" and "open". For all of them together it says "better": 19 lean one way and 3 the other. That is just inside of the limit (a chance of 0.09 %, the limit is 0.1 %).
- Half of them still don't work. `python3 -m parallax case examples/after.jsonl` lists why.

![The first lines of compare in a terminal](../docs/compare.png)
