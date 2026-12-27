import sys; sys.path.insert(0,'/srv/lab/bugs'); from result import *
N='none needed: only the tools of the repository, base branch files of `claude/darling-bug-report` against `claude/discovery-audit` 89400f17'
W=BUILD+'. The real `mactest_run.py` and `alltests.py` ran in it, with a stand-in for the desktop and the sandbox (no screen)'
result('discovery-skips-count-as-passes','confirmed',"""The four programs of the steps above, three runs with each file; the same each time:

| program | base branch | commit 0a3582d9 |
|---|---|---|
| prints only SKIP, ends with 0 | ok | SKIP |
| ends with 77 | FAIL | SKIP |
| prints SKIP, then PASS | ok | ok |
| `nsfilemanager-copypath-handler` as root: only SKIP | ok | SKIP |

So the bug is real and **the repair works**. Two more of Darling's tests came out as SKIP in the same way: `appkit-quickdraw-view` (only SKIP) and `cfcopyusername-count` (77). The other 25 that only said SKIP need windows and don't start here.""",W)
result('discovery-vanished-tests-unreported','confirmed',"""Two real runs of 41 and 10 tests, then a binary was deleted. `compare a b` with the base branch's file: 0 and 0 differences. With commit 0a3582d9 it names the three that had passed and were gone. `again c a b` runs those that still exist and doesn't stop at the missing one; the old one runs none. **The repair works.**

One thing to put right in it: tests that failed in A and are gone in B are listed under "only in B they pass".""",W)
result('discovery-regression-check-cant-read-baseline','confirmed',"Command: the one above, once on each branch. Base branch: `ValueError: results-x86_64.tsv:1 invalid or duplicate record`. With commit 78afaf8a: `needs_review: false`. **The repair works.**",N)
result('discovery-recordings-hidden','confirmed',"Command: `python3 -B health.py` on `claude/discovery-audit`: `packs` ok, 0 apps lose functions. With the base branch's `farm/against.py` in its place: `BROKEN packs`. **The repair works.**",N)
result('discovery-measured-runs-not-committed','confirmed',"Command: `python3 -B health.py`, once: `BROKEN explored_runs ... none: 20.3 % and 21.0 % can't be computed again from the repository`.",N)
result('discovery-second-screen-hides-failures','confirmed',"Command: `python3 -B findings_tests.py`, once, on made-up results: \"fails on Retina, passes at scale 1\" is written down as `ok`. With real screens it wasn't tried.",N)
result('discovery-answer-scores-flattered','confirmed',"Command: `python3 -B null_baseline.py real`, once, 48 s: of 57,774 questions 37.4 % are informative; an object that does nothing but exist would get 62 % of all questions right. The score of a real Darling (`ask.py here Foundation`) wasn't run: it needs the lab of `cloud/new.sh`.",N)
