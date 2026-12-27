# Parallel work for the Darling agents

A branch of its own, `claude/darling-parallel`: new files in this folder only, so it merges into `claude/clever-clarke-vs4j2n` without a conflict. `LANES.md` says who does what and why. **Start with `FINDINGS.md`**: what was found, newest first, with the evidence and how to use it.

| Tool | What it says | Time |
|---|---|---|
| `tools/combined-tree.sh FOLDER` | makes the Darling source that the main agents build, without a lab | 10 min |
| `gates/index.py TREE OUT.json [GENERATED...]` | every method and C function a Darling source tree writes, and whether its body does anything | 25 s |
| `gates/gates.py INDEX.json ../farm/reference [TOP]` | what genuine macOS did for all recorded apps (446, blind lists left out) and Darling has no code for: all gates of this kind at once, no app is run | 15 s |
| `gates/callbacks.py TREE ../farm/reference [TOP]` | calls that macOS made into those apps and that nothing in Darling makes | 20 s |
| `shaders/judge.py MSLC OUT.tsv NAME=FOLDER...` | published Metal source of Dawn, Skia, naga and SPIRV-Cross through Darling's shader compiler, and the causes behind what fails | 45 s |
| `shaders/probes.py`, `shaders/spvcheck.py` | mslc's own probes and a SPIR-V check without spirv-val | 15 s |

Read `gates.py`'s list with care: a class of the web engine, or one that a private class of macOS's stands for, can be named though nothing is wrong. It tells where to look.
