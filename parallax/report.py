"""One page to look at: what works, what changed, what stops the rest. A single file without anything from the network.

Everything on it comes from records that other people's applications had a say in. So all words are escaped, and the page
forbids itself to load anything.
"""

from __future__ import annotations

import base64
from collections.abc import Iterable
from dataclasses import dataclass, field
from html import escape
from pathlib import Path

from . import case, verdict
from .runs import Run

# What the marks show, the most telling first. The first one that the records have is taken.
TELLING = ("works at first sight", "draws something in its windows", "opens a window", "its event loop runs", "goes on or ends by itself without an error")

GROUPS = (
    ("won", "Works now, didn't before"),
    ("lost", "Worked before, doesn't now"),
    ("rarer", "Works more rarely"),
    ("oftener", "Works more often"),
    ("works", "Works as before"),
    ("fails", "Doesn't work yet"),
    ("unknown", "Not measured"),
)
ALONE = {"works": "Works in every run", "oftener": "Works in some runs"}  # with one version only


@dataclass
class Row:
    app: str
    group: str
    marks: list[list[bool | None]]  # for each side, for each run: held, didn't hold, not measured
    causes: list[list[str]]
    pictures: list[str | None]
    lost: list[str] = field(default_factory=list)
    won: list[str] = field(default_factory=list)


def telling(runs: Iterable[Run]) -> str:
    names = {name for run in runs for name in run.facts}
    return next((name for name in TELLING if name in names), min(names, default=TELLING[-1]))


def rows(sides: list[list[Run]], folders: list[Path], fact: str, account: verdict.Account | None) -> list[Row]:
    out = []
    for app in sorted({run.app for side in sides for run in side}, key=str.lower):
        mine = [[run for run in side if run.app == app] for side in sides]
        marks = [[None if run.trouble or not run.complete and fact not in run.facts else run.facts.get(fact, False) for run in side] for side in mine]
        known = [[mark for mark in side if mark is not None] for side in marks]
        if not all(known):
            group = "unknown"
        elif len(sides) == 1:
            group = "works" if all(known[0]) else "oftener" if any(known[0]) else "fails"
        else:
            before, after = (sum(side) / len(side) for side in known)
            group = "won" if after and not before else "lost" if before and not after else "oftener" if after > before else "rarer" if after < before else "works" if after else "fails"
        causes = [list(dict.fromkeys(cause for run in side for cause in run.causes)) for side in mine]
        pictures = [picture(folders, app, side[0].version if side else "") for side in mine]
        of = lambda *kinds: [name for kind in kinds for one, name in account.facts[kind] if one == app and name != fact] if account else []
        out.append(Row(app, group, marks, causes, pictures, of("worse"), of("better")))
    return out


def picture(folders: list[Path], app: str, version: str) -> str | None:
    for folder in folders:
        file = Path(folder) / f"{app}-{version}.png"
        if file.is_file():
            return "data:image/png;base64," + base64.b64encode(file.read_bytes()).decode()
    return None


def page(sides: list[list[Run]], folders: list[Path] = [], title: str = "What works on this version") -> str:
    """SIDES: the runs of one version, or of two, the older one first."""
    if not any(sides):
        raise ValueError("there are no runs in these records")
    fact = telling(run for side in sides for run in side)
    account = verdict.compare(*sides) if len(sides) == 2 else None
    some = rows(sides, folders, fact, account)
    worked = [sum(any(row.marks[side]) for row in some) for side in range(len(sides))]
    measured = [sum(any(mark is not None for mark in row.marks[side]) for row in some) for side in range(len(sides))]
    names = [side[0].version if side else "?" for side in sides]
    tiles = [("Applications that worked at least once", " → ".join(map(str, worked)), "of " + (str(measured[0]) if len(set(measured)) == 1 else " and ".join(map(str, measured))) + " that could be measured")]
    if account:
        up, down = (len(account.leaning[way]) for way in ("better", "worse"))
        tiles.append(("Applications that lean one way", f"{up} better, {down} worse", f"so uneven by chance: {verdict.chance_of_lean(up, down):.1g}" if up + down else "no application leans"))
        if account.fewest_runs:
            tiles.append(("A breakage would have been missed", f"{verdict.chance_to_miss(0.5, account.fewest_runs):.0%}", f"if it shows in half of the runs; {verdict.chance_to_miss(0.25, account.fewest_runs):.0%} if in a quarter"))
    told = {"better": "Better", "harmful": "Harmful", "open": "Open: more runs are needed", "no difference proven": "No difference proven"}
    parts = [f'<p class="verdict">{told[account.verdict()]}</p>' if account else ""]
    parts.append('<div class="tiles">' + "".join(f'<div class="tile"><div class="label">{escape(label)}</div><div class="value">{escape(value)}</div><div class="note">{escape(note)}</div></div>' for label, value, note in tiles) + "</div>")
    parts.append(_stops(sides[-1], names[-1]))
    parts.append(f'<h2>Every application</h2><p class="note">Each mark is one run. The question: <b>{escape(fact)}</b>. <span class="key">{_mark(True)} yes {_mark(False)} no {_mark(None)} not measured</span></p>')
    present = [(key, words) for key, words in GROUPS if any(row.group == key for row in some)]
    if len(sides) == 1:
        present = [(key, ALONE.get(key, words)) for key, words in present]
    parts.append('<div class="filter"><input type="search" placeholder="Find an application or a cause" aria-label="Find an application or a cause"></div>')
    for key, words in present:
        mine = [row for row in some if row.group == key]
        parts.append(f'<section><h3>{escape(words)} <span class="count">{len(mine)}</span></h3>' + "".join(_row(row, names) for row in mine) + "</section>")
    return _PAGE.format(title=escape(title), names=escape(" → ".join(names)), body="\n".join(parts))


def _stops(runs: list[Run], name: str, most: int = 12) -> str:
    """The causes that the most applications share: what is worth repairing next."""
    shared = [(cause, apps) for cause, apps in case.causes(runs) if len(apps) > 1][:most]
    if not shared:
        return ""
    top = len(shared[0][1])
    lines = "".join(f'<tr title="{escape(", ".join(apps))}"><td class="number">{len(apps)}</td><td class="bar"><div style="width:{len(apps) / top:.1%}"></div></td><td class="cause">{escape(cause)}</td></tr>' for cause, apps in shared)
    return f'<h2>Causes that several applications share <span class="count">{escape(name)}</span></h2><table class="stops"><thead><tr><th>Applications</th><th></th><th>Cause</th></tr></thead><tbody>{lines}</tbody></table>'


def _mark(held: bool | None) -> str:
    return f'<i class="{ {True: "yes", False: "no", None: "none"}[held] }" title="{ {True: "yes", False: "no", None: "not measured"}[held] }"></i>'


def _row(row: Row, names: list[str]) -> str:
    marks = '<span class="arrow">→</span>'.join(f'<span class="marks" aria-label="{sum(m is True for m in side)} of {sum(m is not None for m in side)}">{"".join(map(_mark, side)) or "–"}</span>' for side in row.marks)
    first = next(iter(row.causes[-1]), "")
    inside = []
    if any(row.pictures):
        inside.append('<div class="pictures">' + "".join(f'<figure>{f"<img loading=lazy alt={chr(34)}{escape(row.app)} on {escape(name)}{chr(34)} src={chr(34)}{data}{chr(34)}>" if data else "<div class=empty>no window</div>"}<figcaption>{escape(name)}</figcaption></figure>' for name, data in zip(names, row.pictures)) + "</div>")
    for words, some in (("Lost", row.lost), ("Won", row.won)):
        if some:
            inside.append(f"<h4>{words}</h4>" + _list(some))
    for name, some in zip(names, row.causes):
        inside.append(f"<h4>Causes, {escape(name)}</h4>" + (_list(some) if some else '<p class="note">none seen</p>'))
    return f'<details data-group="{row.group}"><summary><span class="name">{escape(row.app)}</span><span class="runs">{marks}</span><span class="first">{escape(first)}</span></summary><div class="inside">{"".join(inside)}</div></details>'


def _list(some: list[str], most: int = 30) -> str:
    more = f'<li class="note">{len(some) - most} more</li>' if len(some) > most else ""
    return "<ul>" + "".join(f"<li>{escape(one)}</li>" for one in some[:most]) + more + "</ul>"


_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>{title}</title>
<style>
:root {{ color-scheme: light dark; --page: light-dark(#fff, #191919); --raised: light-dark(#f6f6f6, #232323); --line: light-dark(#e2e2e2, #383838); --ink: light-dark(#191919, #efefef); --soft: light-dark(#666, #9c9c9c); --mark: light-dark(#257de0, #338ced); }}
* {{ box-sizing: border-box }}
body {{ margin: 0 auto; max-width: 1080px; padding: 40px 20px 80px; background: var(--page); color: var(--ink); font: 15px/1.5 system-ui, sans-serif }}
h1 {{ font-size: 28px; line-height: 1.2; margin: 0 }}
h2 {{ font-size: 18px; margin: 44px 0 8px }}
h3 {{ font-size: 15px; margin: 28px 0 6px }}
h4 {{ font-size: 13px; margin: 14px 0 2px; color: var(--soft); font-weight: 600 }}
.sub, .note, .count {{ color: var(--soft) }} .count {{ font-weight: 400 }}
.sub {{ margin: 4px 0 0; overflow-wrap: anywhere }}
.verdict {{ font-size: 22px; margin: 28px 0 14px }}
.tiles {{ display: flex; flex-wrap: wrap; gap: 12px }}
.tile {{ flex: 1 1 240px; background: var(--raised); border-radius: 8px; padding: 14px 16px }}
.label, .tile .note {{ font-size: 13px }} .label {{ color: var(--soft) }}
.value {{ font-size: 32px; line-height: 1.3; font-weight: 600 }}
.stops {{ border-collapse: collapse; width: 100%; font-size: 14px }}
.stops th {{ text-align: left; font-size: 13px; color: var(--soft); font-weight: 400 }}
.stops td, .stops th {{ padding: 4px 12px 4px 0; vertical-align: middle }}
.number {{ width: 1%; text-align: right; font-variant-numeric: tabular-nums }}
.bar {{ width: 22% }} .bar div {{ height: 12px; background: var(--mark); border-radius: 0 4px 4px 0; min-width: 3px }}
.cause, li {{ overflow-wrap: anywhere }}
.filter input {{ font: inherit; width: 100%; max-width: 360px; padding: 7px 10px; border: 1px solid var(--line); border-radius: 6px; background: var(--page); color: inherit }}
details {{ border-top: 1px solid var(--line) }}
summary {{ display: grid; grid-template-columns: minmax(120px, 200px) minmax(90px, auto) minmax(0, 1fr); gap: 16px; align-items: center; padding: 7px 4px; cursor: pointer; list-style: none }}
summary::-webkit-details-marker {{ display: none }}
summary:hover {{ background: var(--raised) }}
.name {{ font-weight: 600; overflow-wrap: anywhere }}
.runs {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; min-width: 90px }} .marks {{ display: inline-flex; flex-wrap: wrap; gap: 3px }} .arrow {{ color: var(--soft) }}
.first {{ color: var(--soft); font-size: 13px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis }}
i {{ display: inline-block; width: 11px; height: 11px; border-radius: 50%; border: 2px solid var(--mark); vertical-align: -1px }}
i.yes {{ background: var(--mark) }} i.none {{ border: 0; height: 2px; border-radius: 0; background: var(--soft); align-self: center; vertical-align: 4px }}
.key {{ white-space: nowrap }} .key i {{ margin-left: 10px }}
.inside {{ padding: 4px 4px 18px }} ul {{ margin: 2px 0; padding-left: 20px; font-size: 13px }}
.pictures {{ display: flex; flex-wrap: wrap; gap: 16px }} figure {{ margin: 6px 0; flex: 1 1 320px; min-width: 0 }}
img {{ max-width: 100%; border: 1px solid var(--line); border-radius: 4px; display: block }}
.empty {{ min-height: 120px; display: grid; place-items: center; color: var(--soft); border: 1px dashed var(--line); border-radius: 4px }}
figcaption {{ font-size: 13px; color: var(--soft); margin-top: 4px }}
footer {{ margin-top: 56px; color: var(--soft); font-size: 13px }} a {{ color: inherit }}
@media (max-width: 640px) {{ summary {{ grid-template-columns: 1fr auto }} .first {{ grid-column: 1 / -1 }} }}
</style></head><body>
<h1>{title}</h1><p class="sub">{names}</p>
{body}
<footer>Made with <a href="https://github.com/JACKROHLOFF/Parallax">Parallax</a>.</footer>
<script>
const field = document.querySelector("input");
field.addEventListener("input", () => {{
  const words = field.value.toLowerCase();
  for (const section of document.querySelectorAll("section")) {{
    let left = 0;
    for (const row of section.querySelectorAll("details")) left += !(row.hidden = !row.textContent.toLowerCase().includes(words));
    section.hidden = !left;
  }}
}});
</script>
</body></html>
"""
