---
title: An empty shell would score 62.5 % where Darling scores 91.1 %
area: discovery
status: confirmed
certainty: measured
apps: 
functions: 
counted: 
needs: Foundation
duplicates:
---

## Expected
A share of right answers says how much works.

## Actual
44 % of the questions of real apps have an answer that an object without any behaviour can't give; the rest is nil, 0, void or a fresh object. By the same rule AppKit's right answers of the generated calls are 54 % nil, 0 or "nothing changed". After its first wrong answer the rest of a program also leaves the count, so a worse implementation is asked less.

## Evidence
Branch `claude/discovery-audit`, folder `lab/discovery-audit`: `null_baseline.py`, findings/answers.json

## Reproduce
Without Darling: `python3 -B null_baseline.py real`.

With one (Foundation is enough): `RECORDING=learned/real SAYS=-real python3 -B factory/objc/ask.py here Foundation`, then on `claude/discovery-audit` `python3 -B null_baseline.py real --answers $LAB/factory/objc`. Wanted: the informative score beside the raw one.

## Affected
The choice of what to repair next: frameworks are ranked by these scores (`factory/repair.py`).

## Suggested repair
Report the informative share; count what is never reached.

## Test result
2026-12-25, **confirmed**. Build: none needed: only the tools of the repository, base branch files of `claude/darling-bug-report` against `claude/discovery-audit` 89400f17.

Command: `python3 -B null_baseline.py real`, once, 48 s: of 57,774 questions 37.4 % are informative; an object that does nothing but exist would get 62 % of all questions right. The score of a real Darling (`ask.py here Foundation`) wasn't run: it needs the lab of `cloud/new.sh`.
