"""Did a change help, and did it break anything? Judged from repeated runs of applications that don't behave the same every time.

A *fact* is something that a run shows about an application: a window opened, a button did something. In each run
a fact holds or it doesn't. The question is always the same: does it hold more rarely, or more often, than before
the change?

Three decisions make the answer trustworthy:

* A comparison may end with "open". Two runs can't rule out a breakage that shows in one run of four, and saying so
  is better than calling the change harmless.
* Most changes break almost nothing, so a loss is only called a loss when the runs outweigh that expectation
  (``PRIOR_HARM``). Looking again after more runs doesn't raise the rate of false alarms: by Ville's inequality it
  stays below ``PRIOR_HARM / (1 - PRIOR_HARM) * (1 - SURE) / SURE`` for each fact, however often one looks.
* What no single application can prove, many can together: if eighteen lean one way and two the other, that is no
  accident. Each application has one vote, since its facts share their causes (``chance_of_lean``).
* Nothing is dropped in silence. Every fact ends in exactly one class, and what wasn't measured is listed.
"""

from __future__ import annotations

import functools
import math
from dataclasses import dataclass, field

from .runs import Run

PRIOR_HARM = 0.003  # a change breaks about three of a thousand facts
PRIOR_GAIN = 0.2  # a change wins one in five of the facts that it was made for
PRIOR_FOREIGN = 0.2  # held against macOS itself, a compatibility layer lacks far more than a change breaks
SURE = 0.95  # from here on something is called better or worse
DOUBT = 0.003  # below this nothing points towards harm
STAYS = 0.05  # a doubt above this stands in the way when no more runs are made

LEANS = 0.001  # a tilt of the applications as a whole that chance gives more rarely counts

CLASSES = ("better", "perhaps better", "worse", "open", "held", "never held", "not measured")

_RATES = [(i + 0.5) / 160 for i in range(160)]


@functools.lru_cache(None)
def bayes_factor(held_before: int, runs_before: int, held_after: int, runs_after: int) -> float:
    """How many times likelier are these runs if the fact now holds more rarely than if nothing changed?

    Every rate is possible in both worlds, rates near never and always more so (Jeffreys' prior).
    """
    density = [(p * (1 - p)) ** -0.5 for p in _RATES]
    total = sum(density)
    same = lower = share = likelihood_below = mass_below = 0.0
    for rate, weight in zip(_RATES, (d / total for d in density)):
        before = rate**held_before * (1 - rate) ** (runs_before - held_before)
        after = rate**held_after * (1 - rate) ** (runs_after - held_after)
        same += weight * before * after
        lower += weight * before * (likelihood_below + weight * after / 2)
        share += weight * (mass_below + weight / 2)
        likelihood_below += weight * after
        mass_below += weight
    return lower / share / same


def probability_of_loss(held_before: int, runs_before: int, held_after: int, runs_after: int, prior: float = PRIOR_HARM) -> float:
    """The probability that the fact holds more rarely now. Swap the two sides to ask for a gain."""
    odds = bayes_factor(held_before, runs_before, held_after, runs_after) * prior / (1 - prior)
    return odds / (1 + odds)


def classify(before: list[bool], after: list[bool], wanted: bool = False, harm: float = PRIOR_HARM) -> str:
    """The class of one fact. WANTED: the change was made to win this one. HARM: how often such a fact is lost, before anything was seen."""
    counts = sum(before), len(before), sum(after), len(after)
    if not before or not after:
        return "not measured"
    loss = probability_of_loss(*counts, prior=harm)
    if loss >= SURE:
        return "worse"
    if loss >= DOUBT:
        return "open"
    if not any(before) and not any(after):
        return "never held"
    gain = probability_of_loss(*counts[2:], *counts[:2], prior=PRIOR_GAIN if wanted else PRIOR_HARM)
    return "better" if gain >= SURE else "perhaps better" if gain >= DOUBT else "held"


def chance_to_miss(rate: float, runs: int) -> float:
    """A breakage that shows in RATE of the runs stays unseen in all of RUNS with this probability."""
    return (1 - rate) ** runs


def chance_of_lean(up: int, down: int) -> float:
    """Sign test: so uneven a split, or a more uneven one, comes about with this probability if nothing changed."""
    votes, fewer = up + down, min(up, down)
    return min(1.0, 2 * sum(math.comb(votes, k) for k in range(fewer + 1)) / 2**votes)


@dataclass
class Account:
    """Where every fact of a comparison ended."""

    facts: dict[str, list[tuple[str, str]]] = field(default_factory=lambda: {name: [] for name in CLASSES})
    doubt: dict[tuple[str, str], float] = field(default_factory=dict)
    causes_gone: dict[str, list[str]] = field(default_factory=dict)
    causes_new: dict[str, list[str]] = field(default_factory=dict)
    not_measured: dict[str, str] = field(default_factory=dict)
    leaning: dict[str, list[str]] = field(default_factory=lambda: {"better": [], "worse": []})  # applications: more, or fewer, facts held afterwards
    fewest_runs: int = 0

    @property
    def total(self) -> int:
        return sum(map(len, self.facts.values()))

    def verdict(self) -> str:
        """``harmful``, ``open`` (more runs are needed), ``better`` or ``no difference proven``. Better also if only the applications as a whole show it; single doubts are listed then."""
        up, down = len(self.leaning["better"]), len(self.leaning["worse"])
        whole = chance_of_lean(up, down) < LEANS
        if self.facts["worse"] or whole and down > up:
            return "harmful"
        if any(self.doubt[fact] >= STAYS for fact in self.facts["open"]):
            return "open"
        if self.fewest_runs == 0:
            return "open"
        return "better" if self.facts["better"] or whole else "no difference proven"


def compare(before: list[Run], after: list[Run], wanted: frozenset[str] = frozenset(), harm: float = PRIOR_HARM) -> Account:
    """Compare all runs of both sides. WANTED: applications that the change was made for. HARM: see ``classify``; ``PRIOR_FOREIGN`` if BEFORE was recorded on macOS itself."""
    account = Account()
    runs_per_app = []
    for app in sorted({run.app for run in before + after}):
        sides = [[run for run in side if run.app == app] for side in (before, after)]
        old, new = ([run for run in side if run.trouble is None] for side in sides)
        names = sorted({name for run in old + new for name in run.facts})
        if not old or not new:
            troubles = [run.trouble for side in sides for run in side if run.trouble]
            account.not_measured[app] = troubles[0] if troubles else "ran on one side only"
            account.facts["not measured"] += [(app, name) for name in names or ["(the whole application)"]]
            continue
        runs_per_app.append(min(len(old), len(new)))
        for name in names:
            # A complete run that doesn't mention a fact says that it didn't hold; one that was cut short says nothing.
            held = [[run.facts.get(name, False) for run in side if run.complete or name in run.facts] for side in (old, new)]
            kind = classify(*held, wanted=app in wanted, harm=harm)
            account.facts[kind].append((app, name))
            if kind in ("worse", "open"):
                account.doubt[app, name] = probability_of_loss(sum(held[0]), len(held[0]), sum(held[1]), len(held[1]), prior=harm)
        pairs = min(len(old), len(new))  # equally many on both sides, or the side with more runs has the better chances
        tally = [sum(run.facts[name] for run in side[:pairs] for name in run.facts) for side in (old, new)]
        if tally[0] != tally[1]:
            account.leaning["better" if tally[1] > tally[0] else "worse"].append(app)
        # A cause is gone when it was there in every run before and is in none now: a change can remove
        # it although the application still fails, because the next cause was hidden behind it.
        always, ever = (functools.reduce(op, (set(run.causes) for run in old)) for op in (set.intersection, set.union))
        always_now, ever_now = (functools.reduce(op, (set(run.causes) for run in new)) for op in (set.intersection, set.union))
        if gone := sorted(always - ever_now):
            account.causes_gone[app] = gone
        if came := sorted(always_now - ever):
            account.causes_new[app] = came
    account.fewest_runs = min(runs_per_app, default=0)
    return account


def runs_needed(rate_before: float, rate_after: float, most: int = 64) -> int | None:
    """Runs on each side until a typical outcome of such a loss is called one. For planning a comparison."""
    for runs in range(1, most + 1):
        if probability_of_loss(math.floor(rate_before * runs + 0.5), runs, math.floor(rate_after * runs + 0.5), runs) >= SURE:
            return runs
    return None
