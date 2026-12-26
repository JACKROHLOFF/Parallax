"""One cause, written up for whoever repairs it: a person or a language model. Only what was seen, and how to check a repair."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from .runs import Run


def causes(runs: list[Run]) -> list[tuple[str, list[str]]]:
    """Each cause with the applications that meet it, the most shared first. What an application did in it isn't part of a cause."""
    users: dict[str, dict[str, None]] = {}
    for run in runs:
        for cause in run.causes:
            users.setdefault(cause.split(" (in ")[0], {})[run.app] = None
    return sorted(((cause, list(apps)) for cause, apps in users.items()), key=lambda item: (-len(item[1]), item[0]))


def write(runs: list[Run], words: str, logs: Path | None = None) -> str:
    """The case of the most shared cause that contains WORDS."""
    found = [(cause, apps) for cause, apps in causes(runs) if words in cause]
    if not found:
        raise ValueError(f"no run names a cause with {words!r} in it")
    cause, apps = found[0]
    with_it = [run for run in runs if any(one.split(" (in ")[0] == cause for one in run.causes)]
    measured = Counter(run.app for run in runs if not run.trouble)
    met = Counter(run.app for run in with_it)
    where = Counter(one.split(" (in ", 1)[1].removesuffix(")") for run in with_it for one in run.causes if one.startswith(f"{cause} (in "))
    beside = Counter(one for run in with_it for one in run.causes if one.split(" (in ")[0] != cause)
    out = [f"# {cause}", "", "## Seen", ""]
    out += [f"- {app}: in {met[app]} of {measured[app]} runs" for app in apps]
    if where:
        out += ["", "While these functions were tried:", "", *(f"- {name} ({number} times)" for name, number in where.most_common(10))]
    if beside:
        out += ["", "In the same runs, which may be a consequence, another cause, or neither:", "", *(f"- {one} ({number} times)" for one, number in beside.most_common(12))]
    if excerpt := _excerpt(logs, cause, apps):
        out += ["", "## From a log", "", "```", *excerpt, "```"]
    out += [
        "", "## What a repair has to be", "",
        "- It makes the layer do what macOS does, for every application. No application is named or recognized.",
        "- Nothing reports success for something that wasn't done. If the behaviour of macOS isn't known, say so instead of guessing.",
        "- A small test program shows the difference: it fails before and passes after.",
        "", "## When it is solved", "",
        "The cause is gone in every run, although the application may still fail for the next one, and a trial finds nothing worse:", "",
        "```", f"parallax trial --before OLD --after NEW --folder trial {' '.join(f'{app}.app' for app in apps[:6])}", "```", "",
    ]
    return "\n".join(out)


def _excerpt(logs: Path | None, cause: str, apps: list[str], around: int = 12) -> list[str]:
    """The lines around the last word of the cause, from the first log that has it."""
    if not logs:
        return []
    word = cause.split(": ", 1)[-1].split(" < ")[0].split()[-1]
    for file in sorted(file for app in apps for file in Path(logs).glob(f"{app}-*.log")):
        lines = file.read_text(errors="replace").splitlines()
        if hit := next((number for number, line in enumerate(lines) if word in line), None):
            return [line[:300] for line in lines[max(0, hit - around) : hit + around]]
    return []
