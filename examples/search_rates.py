"""How often does ``parallax bisect`` name the right change, and how often does ``git bisect``? Simulated: 32 changes, one of them guilty.

``git bisect`` gets two chances: one run per version, as most people use it, and as many runs per version as Parallax
needed in all, where a version counts as bad as soon as the fact fails more often than halfway between the two rates.
Nobody knows these rates in real life, so the second column is better than what a person could reach.
"""

import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from parallax.bisect import SURE, bisect

VERSIONS, TIMES = 33, 100
STEPS = 5  # versions that git bisect looks at among 32 changes


def git_bisect(change, before, after, runs, dice):
    good, bad = 0, VERSIONS - 1
    while bad - good > 1:
        middle = (good + bad) // 2
        held = sum(dice.random() < (after if middle >= change else before) for _ in range(runs))
        if held / runs > (before + after) / 2:
            good = middle
        else:
            bad = middle
    return bad


def measure(rates):
    before, after = rates
    dice, right, wrong, unsure, total, once, often = random.Random(1), 0, 0, 0, 0, 0, 0
    for _ in range(TIMES):
        change = dice.randrange(1, VERSIONS)
        found = bisect(VERSIONS, lambda version: dice.random() < (after if version >= change else before), say=lambda _: None)
        total += found.count
        if not found.suspects or found.suspects[0][1] < SURE:
            unsure += 1
        elif found.suspects[0][0] == change:
            right += 1
        else:
            wrong += 1
        once += git_bisect(change, before, after, 1, dice) == change
        often += git_bisect(change, before, after, max(1, found.count // STEPS), dice) == change
    return f"| {before:.0%} → {after:.0%} | {right / TIMES:.0%} | {wrong / TIMES:.0%} | {unsure / TIMES:.0%} | {total / TIMES:.0f} | {once / TIMES:.0%} | {often / TIMES:.0%} |"


if __name__ == "__main__":
    print("| the fact holds before → after | right | wrong | says it isn't sure | runs in all | git bisect, 1 run each | git bisect, as many runs |\n|---|---|---|---|---|---|---|")
    with ProcessPoolExecutor() as pool:
        for line in pool.map(measure, ((1.0, 0.0), (1.0, 0.5), (0.95, 0.65), (0.7, 0.1), (0.5, 0.0))):
            print(line, flush=True)
