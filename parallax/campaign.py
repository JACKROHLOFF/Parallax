"""Keep one reviewable patch across a queue of measured Darling failures."""

from __future__ import annotations

import hashlib
import os
import json
import math
from dataclasses import asdict
from pathlib import Path

from . import causes, mend


def prioritized(names: list[str], diagnostics: dict[str, str]) -> list[str]:
    """One representative per shared symptom before revisiting the same symptom."""
    groups = {}
    for name in names:
        clues = causes.from_log(diagnostics.get(name, "").replace(" | ", "\n"))
        groups.setdefault(clues[0] if clues else name, []).append(name)
    ranked = sorted(groups.values(), key=lambda group: -len(group))
    return [group[0] for group in ranked] + [name for group in ranked for name in group[1:]]


def losses(previous: mend.State, current: mend.State) -> list[str]:
    lost = ["test " + name for name in sorted(previous.passing - current.passing)]
    for group, numbers in previous.calls.items():
        lost.extend(f"call {group} {number}" for number in sorted(set(numbers) - set(current.calls[group])))
    return lost


def replay(measure: mend.Measure, patch: str) -> mend.State:
    """No agent present. Require all three full rounds to agree before protecting a gain."""
    with mend.applied(measure.lab, patch):
        return measure.state(mend.TIMES)


def write(path: Path, data: dict) -> None:
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")
    temp.replace(path)


def run(measure: mend.Measure, agent: str, out: Path, budget: int, attempts: int = 2,
        minutes: float = 30, resume: bool = False, say=print) -> dict:
    """A budget is for this invocation. Resume between calls from a matching checkout."""
    import fcntl  # Linux host. Lock the directory without writing into the source.
    fd = os.open(measure.lab.source, os.O_RDONLY | os.O_DIRECTORY)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("another campaign is using this source") from None
        return _run(measure, agent, out, budget, attempts, minutes, resume, say)
    finally:
        os.close(fd)


def _run(measure, agent, out, budget, attempts, minutes, resume, say):
    if min(budget, attempts) < 1 or not math.isfinite(minutes) or minutes <= 0:
        raise ValueError("budget, attempts and minutes must be positive")
    lab, out = measure.lab, out.resolve()
    if out.is_relative_to(lab.source.resolve()):
        raise ValueError("keep campaign results outside Darling's source")
    journal = out / "campaign.json"
    identity = mend.key(lab)
    seed = ""
    if resume:
        log = json.loads(journal.read_text())
        if log["key"] != identity:
            raise ValueError("source or lab changed since this campaign")
        current = mend.State(**log["state"])
        if log["patch"]:
            data = (out / log["patch"]).read_bytes()
            if hashlib.sha256(data).hexdigest() != log["sha256"]:
                raise ValueError("the selected patch changed")
            seed = data.decode(errors="surrogateescape")
        if losses(current, replay(measure, seed)):
            raise ValueError("saved results did not reproduce on resume")
    else:
        if out.exists():
            raise ValueError(f"{out} exists. Use --resume or a fresh folder")
        lab.compile(quiet=True)
        current = measure.state(mend.TIMES)
        if not current.tests:
            raise ValueError("no stable test results")
        out.mkdir(parents=True)
        log = dict(key=identity, state=asdict(current), queue=prioritized(current.failing, measure.diagnostics), history=[], patch=None,
                   calls=0, retry={}, initial_passes=len(current.passing), initial_matches=sum(map(len, current.calls.values())))
        write(journal, log)

    left = budget
    while log["queue"] and left:
        name = log["queue"][0]
        progress = mend.Retry(**log["retry"])
        say(f"{name} ({left} agent calls left)")
        promoted = None

        def check(note):
            nonlocal promoted
            one = mend.judged(name, measure, current, agent, minutes, say, note=note, seed=seed)
            if one.outcome == "repaired":
                if one.remarks:
                    one.outcome, one.detail = "ruled out", "requires human review before stacking"
                    return one
                fresh = replay(measure, one.patch)
                one.lost = losses(current, fresh)
                if one.lost:
                    one.outcome, one.detail = "repaired, but others are lost", "regression on clean replay"
                elif name not in fresh.passing:
                    one.outcome, one.detail = "still fails", "target did not pass every clean replay"
                else:
                    promoted = fresh
            return one

        while left:
            one = check(progress.note)
            if one.outcome != "no case":
                left -= 1
                log["calls"] += 1
            # Never write a command that might include credentials to the record.
            record = mend.record(out / "attempts", one, "[campaign agent]")
            entry = dict(test=name, outcome=one.outcome, record=str(record.relative_to(out)))
            if promoted is not None:
                entry["gained"] = sorted(promoted.passing - current.passing)
                current, seed = promoted, one.patch
                change = record.with_suffix(".patch")
                log.update(state=asdict(current), patch=str(change.relative_to(out)),
                           sha256=hashlib.sha256(change.read_bytes()).hexdigest())
            log["history"].append(entry)
            say(f"{one.outcome}: {record}")
            # A provider outage must not drain the queue or discard a pending retry.
            stop = one.outcome == "no answer" or one.detail.startswith("it changed the lab")
            again = not stop and progress.again(one, say) and len(progress.seen) < attempts
            if not stop and not again:
                log["queue"].pop(0)
            if promoted is not None:
                # Re-rank all remaining targets from the last clean measurement.
                pending = set(log["queue"])
                log["queue"] = prioritized([t for t in current.failing if t in pending], measure.diagnostics)
            log["retry"] = asdict(progress) if again or stop else {}
            write(journal, log)
            if not again:
                break
        if stop:
            break
    gain = len(current.passing) - log["initial_passes"]
    calls = sum(map(len, current.calls.values())) - log["initial_matches"]
    say(f"{gain} additional passing tests, {calls} additional matching calls, {len(log['queue'])} queued")
    say(f"Review {out / log['patch']}" if log["patch"] else "No combined patch accepted")
    return log
