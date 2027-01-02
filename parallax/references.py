"""What Macs answered, kept so that it can be compared: one folder for each Mac that is different in a way that may matter.

    references/27.3.1-26C91-virtual-arm64/about.json          which Mac, how each part was recorded, what wasn't steady
    references/27.3.1-26C91-virtual-arm64/SUITE.tsv.xz        one line for each question: its name, a tab, the answer

Two answers can differ for other reasons than the version of macOS: one Mac was virtual, one ran the question as an Intel program, one had it
walled in. So a difference is only ever put down to something if two Macs differ in that *alone*. Otherwise it is called unclear,
and a further recording can settle it.
"""

from __future__ import annotations

import json
import lzma
import re
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
from itertools import combinations
from pathlib import Path

from .machines import order
from .macs import KINDS

FORMAT = 1
AXES = ("version", "kind", "processor", "walled", "language", "zone")  # by what two recordings can differ, besides chance
WORDS = {"version": "macOS's version", "kind": "virtual or native", "processor": "the processor", "walled": "the sandbox", "language": "the language", "zone": "the time zone"}


# Where a Mac keeps its files says who was asked and not what macOS answers. The same list as in lab/compat/calls/against.py, which holds Darling's answers against macOS's.
TRACES = [(re.compile(pattern, flags), word) for pattern, flags, word in (
    (r"/Volumes/SystemRoot/probes/calls-\d+|/Users/[\w./-]*?/work-calls|(?:/private)?/tmp/calls-\w+", 0, "<here>"), (r"/Volumes/SystemRoot", 0, ""), (r"/private(?=/(?:var|tmp|etc)\b)", 0, ""),
    (r"/Users/\w+", 0, "~"), (r"<here>/home", 0, "~"), (r"/var/folders/[^\"\\ ]*?/[TCX](?=[/\"])", 0, "/tmp"), (r"[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}", re.I, "UUID"), (r"<\w+: 0x\*>", 0, "<>"))]


def plain(answer: str) -> str:
    for pattern, word in TRACES:
        answer = pattern.sub(word, answer)
    return answer


@dataclass
class Suite:
    """One set of questions, as one Mac answered it"""

    questions: str  # a digest of the questions: only answers to the same ones can be compared
    answers: dict[str, str]
    rounds: int = 1
    unsteady: dict[str, list[str]] = field(default_factory=dict)  # question -> the answers that came. They aren't among the answers
    walled: bool = False
    program: str = ""  # a digest of what ran, if it was one program
    how: dict = field(default_factory=dict)  # compiler, SDK, date: to be known, not compared

    def told(self) -> dict:
        return {key: value for key, value in asdict(self).items() if key != "answers"} | {"count": len(self.answers)}


@dataclass
class Reference:
    who: dict  # macs.Who.told(), and which processor the questions ran as
    suites: dict[str, Suite] = field(default_factory=dict)
    origin: str = ""  # of one that wasn't recorded by Parallax itself

    @property
    def version(self) -> str:
        return self.who["version"]

    @property
    def name(self) -> str:
        return "-".join((self.version.replace(" ", ""), self.who["build"], self.who["kind"], self.who["machine"]))

    def axis(self, axis: str, suite: str) -> str:
        """A build counts as a version of its own: 27.3 has more than one"""
        return {"version": f"{self.version} {self.who['build']}", "kind": self.who["kind"], "processor": self.who["machine"], "walled": str(self.suites[suite].walled),
                "language": self.who.get("locale", ""), "zone": self.who.get("zone", "")}[axis]


def write(folder: Path, one: Reference) -> Path:
    """Parts that were recorded anew take the place of the old ones, the others stay"""
    if one.who["kind"] not in (*KINDS, "simulated"):
        raise ValueError(f"{one.who['kind']} is no Mac")
    at = folder / one.name
    if (at / "about.json").exists():
        one = Reference(one.who, {**read(at).suites, **one.suites}, one.origin)
    at.mkdir(parents=True, exist_ok=True)
    for name, suite in one.suites.items():
        if bad := next((key for key, answer in suite.answers.items() if re.search(r"[\t\n\r]", key) or re.search(r"[\n\r]", answer)), None):
            raise ValueError(f"the answer to {bad!r} has more than one line")
        text = "".join(f"{key}\t{answer}\n" for key, answer in sorted(suite.answers.items(), key=lambda pair: natural(pair[0])))
        new = at / f"{name}.tsv.xz.new"
        new.write_bytes(lzma.compress(text.encode("utf-8", "surrogateescape"), preset=9 | lzma.PRESET_EXTREME))
        new.replace(at / f"{name}.tsv.xz")
    about = {"format": FORMAT, "who": one.who, "origin": one.origin, "suites": {name: suite.told() for name, suite in sorted(one.suites.items())}}
    (at / "about.json.new").write_text(json.dumps(about, indent=1, ensure_ascii=False) + "\n")
    (at / "about.json.new").replace(at / "about.json")
    return at


def natural(key: str):
    return [(0, int(part), "") if part.isdigit() else (1, 0, part) for part in re.split(r"(\d+)", key)]


def lines(text: str) -> dict[str, str]:
    """Split at line ends only: an answer may hold other characters that Python takes for one"""
    return dict(line.split("\t", 1) for line in text.split("\n") if "\t" in line)


def read(at: Path) -> Reference:
    about = json.loads((at / "about.json").read_text())
    if about["format"] != FORMAT:
        raise ValueError(f"{at} was written by another version of Parallax (format {about['format']})")
    suites = {}
    for name, told in about["suites"].items():
        answers = lines(lzma.decompress((at / f"{name}.tsv.xz").read_bytes()).decode("utf-8", "surrogateescape"))
        if len(answers) != told.pop("count"):
            raise ValueError(f"{at / name}.tsv.xz doesn't hold as many answers as were recorded")
        suites[name] = Suite(answers=answers, **told)
    return Reference(about["who"], suites, about["origin"])


def load(folder: Path) -> list[Reference]:
    """All of them, the oldest macOS first"""
    return sorted((read(path.parent) for path in folder.glob("*/about.json")), key=lambda one: (order(one.version), one.name))


# ---- what differs between Macs, and why ----

@dataclass
class Difference:
    key: str
    causes: list[str]  # of AXES: two Macs differ in this alone, and in the answer. Empty: unclear
    answers: dict[str, str]  # Reference.name -> answer
    changes: list[tuple[str, str]] = field(default_factory=list)  # the last version with the old answer, the first with the new one
    could_be: list[str] = field(default_factory=list)  # if it is unclear: what would have to be told apart


@dataclass
class Comparison:
    suite: str
    macs: list[Reference]
    same: int = 0
    differences: list[Difference] = field(default_factory=list)
    unsteady: set[str] = field(default_factory=set)  # somewhere, so nothing is said about them
    partly: set[str] = field(default_factory=set)  # not every Mac has answered these
    left_out: dict[str, str] = field(default_factory=dict)  # Reference.name -> why it isn't compared
    remarks: list[str] = field(default_factory=list)

    def caused(self, by: str) -> list[Difference]:
        return [one for one in self.differences if by in one.causes] if by != "unclear" else [one for one in self.differences if not one.causes]


def compare(some: Iterable[Reference], suite: str) -> Comparison:
    """Holds all Macs that answered this suite against each other"""
    having = [one for one in some if suite in one.suites]
    if not having:
        raise ValueError(f"no Mac has answered {suite} yet")
    counted = Counter(one.suites[suite].questions for one in having)
    questions = max(counted, key=lambda one: (counted[one], max(other.suites[suite].how.get("date", "") for other in having if other.suites[suite].questions == one)))
    out = Comparison(suite, [one for one in having if one.suites[suite].questions == questions])
    out.left_out = {one.name: "it was asked other questions" for one in having if one not in out.macs}
    if len(programs := {one.suites[suite].program for one in out.macs if one.suites[suite].program}) > 1:
        out.remarks.append(f"{len(programs)} different programs asked, built at different times: a difference can come from the compiler, too. Record again in one go to rule that out")
    if thin := [one.name for one in out.macs if one.suites[suite].rounds < 2]:
        out.remarks.append(f"asked only once, so chance isn't ruled out: {', '.join(thin)}")
    axes = {one.name: [one.axis(axis, suite) for axis in AXES] for one in out.macs}
    apart = {(a.name, b.name): [axis for axis, x, y in zip(AXES, axes[a.name], axes[b.name]) if x != y] for a, b in combinations(out.macs, 2)}
    for key in sorted({key for one in out.macs for key in (*one.suites[suite].answers, *one.suites[suite].unsteady)}, key=natural):
        if any(key in one.suites[suite].unsteady for one in out.macs):
            out.unsteady.add(key)
            continue
        answers = {one.name: plain(one.suites[suite].answers[key]) for one in out.macs if key in one.suites[suite].answers}
        if len(answers) < len(out.macs):
            out.partly.add(key)
        if len(set(answers.values())) == 1:
            out.same += len(answers) == len(out.macs)
            continue
        between = [axes for (a, b), axes in apart.items() if a in answers and b in answers and answers[a] != answers[b]]
        causes = [axis for axis in AXES if [axis] in between]
        one = Difference(key, causes, answers)
        if "version" in causes:
            one.changes = changes(out.macs, suite, answers)
        if not causes:
            one.could_be = [axis for axis in AXES if any(axis in axes for axes in between)]
        out.differences.append(one)
    return out


def changes(some: list[Reference], suite: str, answers: dict[str, str]) -> list[tuple[str, str]]:
    """Between which neighbouring versions the answer changed, among Macs that are alike otherwise"""
    alike = defaultdict(list)
    for one in some:
        if one.name in answers:
            alike[tuple(one.axis(axis, suite) for axis in AXES[1:])].append(one)
    found = {(a.axis("version", suite), b.axis("version", suite)) for group in alike.values() for a, b in zip(group, group[1:]) if answers[a.name] != answers[b.name]}
    return sorted(found, key=lambda pair: order(pair[0]))


# ---- what that means for Darling ----

VERDICTS = {
    "right": "answers as every Mac that was asked",
    "right for some": "answers as some versions of macOS do. Not a fault before somebody says which version Darling should be like",
    "wrong": "every version of macOS gives the same answer, and Darling another: the best place to begin",
    "wrong for all": "macOS's answer changed from version to version, and Darling gives none of them",
    "right on a virtual Mac only": "the answer depends on the Mac being virtual, and Darling gives that one",
    "no measure": "the answer depends on the Mac (virtual or native, processor, sandbox), or it wasn't steady, or it is unclear why it differs",
}


@dataclass
class Judged:
    key: str
    verdict: str
    darling: str | None
    answers: dict[str, str]
    goal: str | None = None  # what it should answer, if that is known. An empty text is an answer, too
    versions: list[str] = field(default_factory=list)  # which ones answer like the goal


def judge(some: list[Reference], suite: str, darling: dict[str, str], like: str = "", skip=lambda key: False) -> list[Judged]:
    """Darling's answers against all versions at once. like: the version that Darling should be like (27, 15.6), where they differ"""
    real = [one for one in some if one.who["kind"] in KINDS]
    if not real:
        raise ValueError("none of these recordings comes from a real macOS")
    comparison = compare(real, suite)
    differs = {one.key: one for one in comparison.differences}
    names = {one.name: one for one in comparison.macs}
    wanted = like.split(".") if like else None
    if wanted and not any(one.version.split(".")[: len(wanted)] == wanted for one in comparison.macs):
        raise ValueError(f"no macOS {like} has answered {suite}. There are: {', '.join(sorted({one.version for one in comparison.macs}, key=order))}")
    out = []
    for key in sorted({key for one in comparison.macs for key in (*one.suites[suite].answers, *one.suites[suite].unsteady)}, key=natural):
        if skip(key):
            continue
        answers = {one.name: plain(one.suites[suite].answers[key]) for one in comparison.macs if key in one.suites[suite].answers}
        mine = plain(darling[key]) if key in darling else None
        one = Judged(key, "no measure", mine, answers)
        out.append(one)
        if key in comparison.unsteady or not answers:
            continue
        kinds = {answer: {names[name].who["kind"] for name, its in answers.items() if its == answer} for answer in answers.values()}
        why = set(differs[key].causes) if key in differs and len(kinds) > 1 else set()
        if len(kinds) == 1:
            one.goal = next(iter(answers.values()))
            one.verdict = "right" if mine == one.goal else "wrong"
        elif why == {"version"}:
            fitting = {answers[name] for name, its in names.items() if name in answers and wanted and its.version.split(".")[: len(wanted)] == wanted}
            if len(fitting) == 1:
                one.goal = fitting.pop()
                one.verdict = "right" if mine == one.goal else "wrong"
            else:
                one.verdict = "right for some" if mine in kinds else "wrong for all"
        elif why == {"kind"} and kinds.get(mine) == {"virtual"}:
            one.verdict = "right on a virtual Mac only"
        if one.goal is not None:
            one.versions = sorted({names[name].version for name, its in answers.items() if its == one.goal}, key=order)
    return out


def settled(judged: Iterable[Judged]) -> dict[str, list[str]]:
    """question -> the versions behind it, for those where it is known what Darling should answer"""
    return {one.key: one.versions for one in judged if one.goal is not None}


# ---- to be read ----

def span(versions: Iterable[str]) -> str:
    some = sorted(set(versions), key=order)
    return some[0] if len(some) == 1 else f"{', '.join(some[:-1])} and {some[-1]}" if some else "none"


def told(answer: str, width: int = 160) -> str:
    """An answer on one line. Programs answer with an end and a text"""
    if answer.startswith('{"end"'):
        what = json.loads(answer)
        answer = (f"[{what['end']}] " if what["end"] != "exit 0" else "") + what["out"].replace("\n", " | ")
    return answer if len(answer) <= width else answer[: width - 3] + "..."


def apart(answers: list[str]) -> list[str]:
    """Of long answers only the lines that aren't in all of them"""
    if not all(answer.startswith('{"end"') for answer in answers):
        return [told(answer) for answer in answers]
    parts = [json.loads(answer) for answer in answers]
    common = set.intersection(*(set(part["out"].split("\n")) for part in parts))
    return [told((f"[{part['end']}] " if len({one["end"] for one in parts}) > 1 else "") + " | ".join(line for line in part["out"].split("\n") if line not in common) or "(the same lines in another order)") for part in parts]


def page(comparison: Comparison, limit: int = 20, name=lambda key: key) -> str:
    """Markdown, for people"""
    macs = comparison.macs
    out = [f"## {comparison.suite}", "", "| Mac | version | kind | processor | rounds | walled in | answers | not steady |", "|---|---|---|---|---|---|---|---|"]
    for one in macs:
        suite = one.suites[comparison.suite]
        out.append(f"| {one.name} | {one.version} ({one.who['build']}) | **{one.who['kind']}** | {one.who['machine']} | {suite.rounds} | {'yes' if suite.walled else 'no'} | {len(suite.answers)} | {len(suite.unsteady)} |")
    out += ["", *(f"- {remark}" for remark in comparison.remarks), *(f"- not compared: {who}, {why}" for who, why in comparison.left_out.items())]
    if any(one.who["kind"] == "simulated" for one in macs):
        out += ["", "**Some of these are no Macs but stand-ins from a test. Nothing here says anything about macOS.**"]
    if len(macs) < 2:
        return "\n".join([*out, "", "One Mac alone can't differ from itself: a second recording is needed.", ""])
    out += ["", f"{comparison.same} answers are the same on all {len(macs)}, {len(comparison.differences)} differ, {len(comparison.unsteady)} weren't steady somewhere, {len(comparison.partly)} weren't answered by all.", ""]
    at = {one.name: one for one in macs}
    for cause in (*AXES, "unclear"):
        if not (found := comparison.caused(cause)):
            continue
        title = f"Depends on {WORDS[cause]}" if cause in WORDS else "Unclear: these Macs differ in more than one thing"
        out += [f"### {title}: {len(found)}", ""]
        if cause == "version":
            counted = Counter(change for one in found for change in one.changes)
            out += [*(f"- {count} between {a} and {b}" for (a, b), count in sorted(counted.items(), key=lambda pair: order(pair[0][0]))), ""]
        for one in found[:limit]:
            also = [WORDS[other] for other in one.causes if other != cause]
            out.append(f"- **{name(one.key)}**" + (f" (also on {' and '.join(also)})" if also else "") + (f" (could be {' or '.join(WORDS[other] for other in one.could_be)})" if not one.causes else ""))
            groups = defaultdict(list)
            for who, answer in one.answers.items():
                groups[answer].append(at[who])
            for who, text in zip(groups.values(), apart(list(groups))):
                out.append("    - " + ", ".join(" ".join((mac.version, mac.who["kind"], mac.who["machine"])) for mac in who) + f": `{text}`")
        if len(found) > limit:
            out.append(f"- ... and {len(found) - limit} more")
        out.append("")
    return "\n".join(out)
