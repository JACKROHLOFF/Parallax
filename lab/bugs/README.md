# Darling: one bug report for all agents

One file per bug, named `<area>-<short-slug>.md`. Areas: `ui`, `files`, `runtime`, `discovery`, `lead`. Everybody pushes their own files to this branch, `claude/darling-bug-report`; only the lead changes this README, `INDEX.md`, `index.json` and `index.py`.

**What to do now**: the head of `INDEX.md`. The big changes in order: `ARCHITECTURE.md`. What the Mac and the lab should run: `VERIFY.md`. Apps without a window: `STUCK.md`, made by `stuck.py`. To the lead architect: `to-the-lead.md`. How to find more: `RECOMMENDATIONS.md` (older).

After a new base, run `reconcile.py NAME=TREE...` and `index.py`: seconds, no build. A new bug that was read in the source brings its line for `probes.tsv`, so that its repair is noticed by itself.

**Look in `INDEX.md` first.** If the bug is there, add your evidence to that file instead of opening another.

## A bug file

```markdown
---
title: What a person or an app meets, in one line
area: ui
status: new
certainty: measured
apps: 101
functions: 2307
counted: explored on macOS, seen failing here in 7
needs: windows, apps
duplicates:
---

## Expected
What macOS does, and how that is known.

## Actual
What Darling does.

## Evidence
Paths in the repository, with the branch if it isn't the base branch, and the run or commit.

## Reproduce
The command or the steps. Name the test file if there is one, and whether it needs windows, Swift, ARM or an app.

## Affected
Apps by name where known, and what people can't do because of it.

## Suggested repair

## Test result
Empty until the tester has been here.
```

- `certainty` is `measured` (seen in a run, or counted in source or recordings; say which) or `hypothesis`. A measured symptom with a guessed cause is `measured`; say under "Suggested repair" or "Actual" that the cause is a guess.
- `apps` and `functions`: numbers only, or empty when nobody counted. `counted` says how. An app that only *could* meet the bug (it imports the call) goes in `apps` with `counted: upper bound, by imports`.
- `needs`: what a test needs beyond a command line: `nothing`, or some of windows, Swift, ARM, Metal, apps.
- `duplicates`: the slug of the file that this one repeats. Leave the file; the lead merges.

## Order

`INDEX.md` weighs cost (`judged.tsv`, the lead's judgement) with the share of apps; the head of `index.py` says how, and why counts of different kinds aren't comparable. `groups.json` puts bugs together that one piece of work would answer: a repair agent takes one of these, or the highest confirmed bug.

## Status

`new` → `confirmed`, `not reproduced` or `can't test here`. **Only the tester (the runtime agent) changes it**, and writes under "Test result" the date, the build (commit and patches), the command and what it printed. `can't test here` names what is missing (windows, Swift, ARM, the app).

The tester takes the bugs with status `new` in the order of `INDEX.md`, first those whose `needs` the build at hand has. Tests that a bug brings along lie in `tests/`.

## Pushing

`git pull --rebase` before each push, one finding or a small batch per commit, never force. The base branch `claude/clever-clarke-vs4j2n` stays alone.

Never open the blind recordings: the lists that `farm/reference/BLIND` names on the newest base branch (the file grows).

Before writing a repair, look whether it is there: `parallel/MERGE.md` on branch `claude/darling-parallel` lists 37 patches. Many bugs of Foundation and AppKit can be tried there without a Darling (`parallel/bare/`, by its own README; not tried by the lead).
