"""Two versions side by side: run in turns until the judge is sure or the runs are used up.

In turns, because a computer isn't equally busy all day: runs of one version in the morning and of the other in the
evening differ for reasons that have nothing to do with either. Looking after every round is fair, see ``verdict.py``.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from . import runner, runs, verdict
from .runner import Layer


@dataclass(frozen=True)
class Side:
    """One of the two things to compare: a version of the layer, or the same one with planted damage."""

    layer: Layer
    damage: str | None = None


def unsettled(before: list[runs.Run], after: list[runs.Run], least: int) -> bool:
    """Would more runs of this application help?"""
    if min(len(before), len(after)) < least:
        return True
    # Any doubt, not only a large one: "always" against "never" in two runs each is 3 % likely a loss, and 83 % after six.
    return bool(verdict.compare(before, after).facts["open"])


def trial(apps: list[Path], before: Side, after: Side, folder: Path, least: int = 3, most: int = 12, say: Callable[[str], None] = print, **how) -> verdict.Account:
    """Compare two sides on these applications. FOLDER keeps the runs, so an interrupted trial goes on where it was. HOW: see ``runner.run``."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    sides = {"before": before, "after": after}
    files = {name: folder / f"{name}.jsonl" for name in sides}
    known = {name: runs.load(file) if file.exists() else [] for name, file in files.items()}
    of = lambda side, app: [run for run in known[side] if run.app == app.stem]
    for turn in range(most):
        at_work = [app for app in apps if min(len(of("before", app)), len(of("after", app))) < most and unsettled(of("before", app), of("after", app), least)]
        if not at_work:
            break
        say(f"round {turn + 1}: {', '.join(app.stem for app in at_work)}")
        for app in at_work:
            order = ("before", "after") if len(of("before", app)) % 2 == 0 else ("after", "before")
            for side in sorted(order, key=lambda name: len(of(name, app))):  # sorted is stable: the turns stay unless one side is behind
                run = runner.run(app, side, sides[side].layer, damage=sides[side].damage, log_to=folder / f"{app.stem}-{side}-{len(of(side, app)) + 1}.log", picture_to=folder / f"{app.stem}-{side}.png", **how)
                runs.append(files[side], run)
                known[side].append(run)
                if run.trouble:
                    say(f"  {app.stem} on {side}: not measured: {run.trouble}")
    names = {app.stem for app in apps}
    return verdict.compare(*([run for run in known[side] if run.app in names] for side in sides))


# Methods that many applications come through. Each of them does nothing in one trial of ``calibrate``.
DAMAGE = ("-[NSWindow setTitle:]", "-[NSControl setStringValue:]", "-[NSAlert runModal]", "-[NSView addSubview:]")


def calibrate(apps: list[Path], layer: Layer, folder: Path, damage: tuple[str, ...] = DAMAGE, **how) -> list[tuple[str, verdict.Account]]:
    """How good are these applications and this judge at noticing? The layer against itself, which must find nothing, then against itself with planted damage."""
    out = [("nothing planted", trial(apps, Side(layer), Side(layer), Path(folder, "same"), **how))]
    for number, method in enumerate(damage, 1):
        out.append((method, trial(apps, Side(layer), Side(layer, method), Path(folder, f"damage-{number}"), **how)))
    return out
