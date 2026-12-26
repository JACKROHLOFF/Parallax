"""The table in docs/evidence.md: how often does the judge call a fact worse or open? Simulated, with a fixed seed."""

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from parallax import verdict

TIMES = 2000
chance = random.Random(1)


def draw(rate, count):
    return [chance.random() < rate for _ in range(count)]


for runs in (3, 8, 16):
    for before, after in ((1, 1), (0.97, 0.97), (0.9, 0.9), (0.5, 0.5), (1, 0), (0.9, 0.3), (1, 0.5), (1, 0.75)):
        kinds = [verdict.classify(draw(before, runs), draw(after, runs)) for _ in range(TIMES)]
        print(f"{runs:2} + {runs:2} runs, holds {before:.0%} -> {after:.0%}: {kinds.count('worse') / TIMES:6.1%} worse, {kinds.count('open') / TIMES:6.1%} open")
