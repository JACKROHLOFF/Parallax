"""Do the recorded runs still give the numbers that the documents name? Ends with 1 if not."""

import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from parallax import runs, verdict

wrong = 0


def check(what, is_, should):
    global wrong
    wrong += is_ != should
    print(f"{'ok   ' if is_ == should else 'WRONG'} {what}: {is_}" + ("" if is_ == should else f", the documents say {should}"))


sides = [runs.load(HERE / f"{name}.jsonl") for name in ("before", "after")]
measured = [[run for run in side if not run.trouble] for side in sides]
worked = [{run.app for run in side if run.facts["works at first sight"]} for side in measured]
check("applications", len({run.app for side in sides for run in side}), 73)
check("worked at least once before, after", [len(some) for some in worked], [17, 36])
failed = [{run.app for run in side} - some for side, some in zip(sides, worked)]
lacking = [{run.app for run in side if any(cause.startswith(("missing library", "missing symbol", "missing function")) for cause in run.causes)} for side in sides]
check("never worked before, after, and of these with something missing", [[len(some), len(some & lack)] for some, lack in zip(failed, lacking)], [[56, 16], [37, 4]])
account = verdict.compare(*sides)
check("applications that lean towards better, worse", [len(account.leaning[way]) for way in ("better", "worse")], [19, 3])
check("facts of single applications called better, worse", [len(account.facts[kind]) for kind in ("better", "worse")], [0, 0])

for number, (damage, lost) in enumerate((("nothing planted", 0), ("-[NSWindow setTitle:]", 31), ("-[NSControl setStringValue:]", 9), ("-[NSAlert runModal]", 13))):
    account = verdict.compare(*(runs.load(HERE / f"planted/{number}-{name}.jsonl") for name in ("before", "after")))
    check(f"facts called lost, {damage}", len(account.facts["worse"]), lost)
count = runpy.run_path(str(HERE / "same-answers/count.py"))["count"]
for group, same, asked in (("foundation", 15377, 15507), ("appkit", 17468, 17655)):
    check(f"calls to {group} that the fast lab and a complete Darling answer the same, of", list(count(group)[:2]), [same, asked])
sys.exit(bool(wrong))
