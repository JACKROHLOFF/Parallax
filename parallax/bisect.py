"""Which change did it? A bisection for things that don't happen every time.

``git bisect`` believes every answer. If an application only fails in one start of three, one lucky start sends it into
the wrong half, and it ends with great certainty at an innocent change. Here every run only moves a probability:

* Each change may be the one. At first all are equally likely.
* How often the fact holds before and after that change isn't known either. All pairs of rates are weighed at once,
  so a fact that always held needs few runs, and one that held every other time gets the runs it needs.
* The next run is made where its outcome is expected to teach the most. A version that has been built already has a
  head start, since builds take longer than runs.
* It ends when one change is as good as certain (``SURE``), or says honestly that several are still possible.

The first and the last version are run as well: if the fact holds as often in one as in the other, there is nothing
to find, and that is said first (``worth_it``).
"""

from __future__ import annotations

import functools
import math
import os
import subprocess
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from . import runs, verdict

SURE = 0.95
BUILD = 0.6  # a run that needs a build first counts for so much of its lesson

_RATES = [(i + 0.5) / 24 for i in range(24)]


@functools.lru_cache(None)
def _worlds(lost: bool) -> list[tuple[float, float, float]]:
    """(rate before the change, rate after it, weight), for all pairs where the change made a difference in the right direction. Rates near never and always count more, as in ``verdict.py``."""
    weight = lambda p: (p * (1 - p)) ** -0.5
    # A step of less than a quarter isn't worth a bisection: it would take hundreds of runs.
    some = [(a, b, weight(a) * weight(b)) for a in _RATES for b in _RATES if (a - b if lost else b - a) >= 0.25]
    total = sum(w for _, _, w in some)
    return [(a, b, w / total) for a, b, w in some]


@dataclass
class Search:
    """VERSIONS: how many there are, the first and the last known ones included. Change K is the step from version K - 1 to K. LOST: the fact held at first and doesn't at the end; otherwise it is the other way round."""

    versions: int
    lost: bool = True
    seen: dict[int, list[int]] = field(default_factory=dict)  # version -> [runs where the fact held, runs]

    def add(self, version: int, held: bool) -> None:
        some = self.seen.setdefault(version, [0, 0])
        some[0] += held
        some[1] += 1

    def _joint(self) -> list[list[float]]:
        """For each change, the weight of each pair of rates after all that was seen."""
        out, worlds = [], _worlds(self.lost)
        logs = [(math.log(a), math.log(1 - a), math.log(b), math.log(1 - b), math.log(w)) for a, b, w in worlds]
        before, after = [0, 0], [sum(some[0] for some in self.seen.values()), sum(some[1] for some in self.seen.values())]
        for change in range(1, self.versions):
            held, count = self.seen.get(change - 1, (0, 0))  # this version now lies before the change
            before = [before[0] + held, before[1] + count]
            after = [after[0] - held, after[1] - count]
            (h0, n0), (h1, n1) = before, after
            out.append([h0 * la + (n0 - h0) * lna + h1 * lb + (n1 - h1) * lnb + lw for la, lna, lb, lnb, lw in logs])
        top = max(map(max, out))
        grid = [[math.exp(value - top) for value in row] for row in out]
        total = sum(map(sum, grid))
        return [[value / total for value in row] for row in grid]

    def chances(self) -> list[float]:
        """The probability of each change; the first one is change 1, from version 0 to version 1."""
        return [sum(row) for row in self._joint()]

    def next(self, built: frozenset[int] = frozenset()) -> int:
        """The version whose next run is expected to say the most about which change it is."""
        joint, worlds = self._joint(), _worlds(self.lost)
        mass = [sum(row) for row in joint]
        holds_before = [sum(p * a for p, (a, _, _) in zip(row, worlds)) for row in joint]
        holds_after = [sum(p * b for p, (_, b, _) in zip(row, worlds)) for row in joint]

        def lesson(version: int) -> float:
            # For changes up to VERSION it already has the new rate, for later ones still the old one.
            holds = [holds_after[i] if i + 1 <= version else holds_before[i] for i in range(self.versions - 1)]
            total = sum(holds)
            after = total * _entropy([h / total for h in holds]) + (1 - total) * _entropy([(m - h) / (1 - total) for m, h in zip(mass, holds)])
            return (_entropy(mass) - after) * (1 if version in built else BUILD)

        return max(range(self.versions), key=lesson)

    def suspects(self) -> list[tuple[int, float]]:
        """The likeliest changes, until together they are as good as certain."""
        out, total = [], 0.0
        for change, chance in sorted(enumerate(self.chances(), 1), key=lambda one: -one[1]):
            out.append((change, chance))
            total += chance
            if total >= SURE:
                break
        return out


def _entropy(some: list[float]) -> float:
    return -sum(p * math.log2(p) for p in some if p > 1e-15)


def worth_it(first: list[bool], last: list[bool]) -> str:
    """``lost`` or ``won`` if the two ends surely differ, otherwise ``open``."""
    counts = sum(first), len(first), sum(last), len(last)
    # Somebody saw a difference, or they wouldn't ask. So the odds start even.
    if verdict.probability_of_loss(*counts, prior=0.5) >= SURE:
        return "lost"
    if verdict.probability_of_loss(*counts[2:], *counts[:2], prior=0.5) >= SURE:
        return "won"
    return "open"


def commits(source: Path, good: str, bad: str) -> list[str]:
    """GOOD and what was merged after it up to BAD, the oldest first. Only the main line: a merge counts as one change."""
    git = lambda *words: subprocess.run(["git", "-C", str(source), *words], capture_output=True, text=True, check=True).stdout.split()
    try:
        first, last = git("rev-parse", f"{good}^{{commit}}")[0], git("rev-parse", f"{bad}^{{commit}}")[0]
        if git("merge-base", first, last)[:1] != [first]:
            raise ValueError(f"{good} isn't an ancestor of {bad}")
        return [first, *git("rev-list", "--reverse", "--first-parent", f"{first}..{last}")]
    except subprocess.CalledProcessError as error:
        raise ValueError(error.stderr.strip() or f"no history from {good} to {bad}") from error


@dataclass
class Found:
    kind: str  # "lost", "won", or "open": the two ends don't differ enough
    suspects: list[tuple[int, float]]
    skipped: list[int]
    count: int  # runs


def bisect(versions: int, look: Callable[[int], bool | None], record: Callable[[int], list[bool]] = lambda _: [], built: Callable[[], frozenset[int]] | None = None, ends: int = 30, most: int = 120, say: Callable[[str], None] = print) -> Found:
    """LOOK runs one version once and says whether the fact held, or None if it can't be built or measured. RECORD: what is known of a version from before. BUILT: which versions could be run without building them; if not given, all that ran before."""
    seen: dict[int, list[bool]] = {version: list(record(version)) for version in range(versions)}
    skipped: set[int] = set()

    def one(version: int) -> bool:
        held = look(version)
        if held is None:
            skipped.add(version)
            return False
        seen[version].append(held)
        return True

    first, last = 0, versions - 1
    while (kind := worth_it(seen[first], seen[last])) == "open" and min(len(seen[first]), len(seen[last])) < ends:
        for end in sorted((first, last), key=lambda v: len(seen[v])):
            if not one(end):
                raise ValueError(f"version {end}, one of the two ends, can't be built or run")
    count = lambda: sum(map(len, seen.values()))
    if kind == "open":
        return Found(kind, [], [], count())
    search = Search(versions, lost=kind == "lost")
    for version, some in seen.items():
        for held in some:
            search.add(version, held)
    while count() < most and search.suspects()[0][1] < SURE:
        possible = [change for change, _ in search.suspects()]
        version = search.next(built() if built else frozenset(v for v in seen if seen[v]))
        if version in skipped:  # the nearest one that can be run, among those that still tell suspects apart
            near = [v for v in range(min(possible), max(possible)) if v not in skipped]
            if not near:
                break
            version = min(near, key=lambda v: (abs(v - version), len(seen[v])))
        if one(version):
            search.add(version, seen[version][-1])
            change, chance = search.suspects()[0]
            say(f"  version {version}: {'holds' if seen[version][-1] else 'does not hold'}; change {change} is the likeliest, {chance:.0%}")
    return Found(kind, search.suspects(), sorted(skipped), count())


@dataclass
class History:
    """The commits of a source and one build of each on demand. BUILD: a command that runs in SOURCE. If LAYER has ``{commit}`` in it, every build stays; otherwise the newest takes the place of the one before."""

    source: Path
    commits: list[str]
    build: str
    layer: str
    folder: Path
    made: set[int] = field(default_factory=set)

    def __post_init__(self):
        if subprocess.run(["git", "-C", str(self.source), "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True, check=True).stdout.strip():
            raise ValueError(f"{self.source} has changes that aren't committed: the search would check out other versions over them")

    def make(self, version: int) -> str | None:
        """The layer of this version, or None if it can't be built."""
        commit = self.commits[version]
        if version not in self.made:
            log = self.folder / f"build-{commit[:12]}.log"
            with log.open("w") as file:
                for command in (["git", "checkout", "--quiet", "--detach", commit], ["sh", "-c", self.build]):
                    if subprocess.run(command, cwd=self.source, stdin=subprocess.DEVNULL, stdout=file, stderr=file, env={**os.environ, "PARALLAX_COMMIT": commit}).returncode:
                        return None
            if "{commit}" not in self.layer:
                self.made.clear()
            self.made.add(version)
        return self.layer.replace("{commit}", commit)

    def subject(self, version: int) -> str:
        return subprocess.run(["git", "-C", str(self.source), "log", "-1", "--format=%h %s", self.commits[version]], capture_output=True, text=True, check=True).stdout.strip()


def holds(run: runs.Run, fact: str, cause: str | None = None) -> bool | None:
    """What this run says about the question. CAUSE: instead of a fact, that no cause with these words shows up."""
    if run.trouble:
        return None
    if cause:
        return not any(cause in one for one in run.causes)
    return run.facts.get(fact, False) if run.complete or fact in run.facts else None
