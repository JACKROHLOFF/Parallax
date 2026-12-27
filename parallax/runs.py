"""What one run of one application showed. Written by any runner, read by everything else.

One JSON object per line::

    {"app": "example", "version": "before", "facts": {"opens a window": true}, "causes": ["missing symbol: _foo"], "trouble": null}

``trouble`` says why a run measured nothing (the sandbox failed, the download was broken). Such a run is no evidence
about the application, neither for nor against it. ``complete`` is false if the run was cut short, by the clock for
example: what such a run doesn't mention is unknown, while a complete run says by silence that something wasn't there.
``Run.says`` answers what a run says about a fact; nothing else should read silence.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

START = "at the start"  # what the explorer saw before it tried anything


@dataclass
class Run:
    app: str
    version: str
    facts: dict[str, bool] = field(default_factory=dict)
    causes: list[str] = field(default_factory=list)
    trouble: str | None = None
    complete: bool = True

    def __post_init__(self):
        if not self.app or not self.version:
            raise ValueError("a run needs an app and a version")
        if bad := [name for name, held in self.facts.items() if not isinstance(held, bool)]:
            raise ValueError(f"{self.app}: facts must be true or false: {', '.join(bad)}")

    def says(self, name: str) -> bool | None:
        """Did this fact hold? ``None``: the run doesn't tell.

        Effects are only written down when they were seen. So a run that was cut short would seem to have nothing but successes if only what it mentions
        counted. But where it did try a function ("menu File > New: goes on", true or false), or looked at the start, it does say by silence what wasn't seen there.
        """
        if name in self.facts:
            return self.facts[name]
        if self.complete:
            return False
        parts = name.split(": ")
        if any(": ".join([*parts[:end], "goes on"]) in self.facts for end in range(1, len(parts))):
            return False
        return False if parts[0] == START and any(fact.startswith(f"{START}: ") for fact in self.facts) else None


def load(path: Path) -> list[Run]:
    runs = []
    for number, line in enumerate(Path(path).read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            runs.append(Run(**json.loads(line)))
        except (TypeError, ValueError) as error:
            raise ValueError(f"{path}:{number}: {error}") from error
    return runs


def append(path: Path, run: Run) -> None:
    with open(path, "a") as file:
        file.write(json.dumps(asdict(run), ensure_ascii=False) + "\n")
