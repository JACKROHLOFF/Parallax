"""What the library inside of an application (``inside/explore.m``) wrote, turned into facts and causes."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from . import causes
from .runs import START

# How a program ends isn't why: these stand between the place of a death and the signal.
_ENDING = re.compile(
    r" (?:\?$|_*linux_syscall|_*darling_bsd_syscall|_*(?:sys_)*(?:pthread_)?kill|raise$|_*abort|abort_message|_*assert_rtn|_*cxa_|_*cxxabi|_*objc_exception|_objc_(?:fatal|terminate)"
    r"|_Z\w*(?:terminate|failed_throw|_objc_)|[-+]\[NS(?:Exception|AssertionHandler) |_*NSException|_*swift_runtime_on_report|_*swift_reportError)"
)


@dataclass
class Exploration:
    """The answers of one start of an application, or of several that went on where the one before had ended."""

    loaded: bool = False  # the explorer is in the application
    started: bool = False  # the event loop ran
    finished: bool = False
    first: list[str] = field(default_factory=list)  # what could be seen before anything was tried
    effects: dict[str, list[str]] = field(default_factory=dict)  # function -> what it did
    ended: dict[str, str] = field(default_factory=dict)  # function -> how the application died in it
    left_out: dict[str, str] = field(default_factory=dict)
    causes: list[str] = field(default_factory=list)

    def read(self, text: str, over: bool) -> None:
        """Add the answers of one start. OVER: the application has ended, so a function without an answer is the one that ended it."""
        self.finished = False
        begun, frames, signal = None, [], None
        for line in text.splitlines():
            try:
                said = json.loads(line)
            except ValueError:
                continue  # the last line of a program that was ended in the middle of it
            self.loaded = True
            if "ready" in said:
                self.started = True
            elif "starts with" in said:
                self.first = self.first or said["starts with"]
            elif "begin" in said:
                begun = said["begin"]
            elif "did" in said:
                self.effects[said["did"]] = _short(said["effects"])
                begun = None
            elif "stuck" in said:
                self._cause("no longer answers", said["stuck"])
                self.effects.pop(said["stuck"], None)
                self.ended[said["stuck"]] = "no longer answers"
            elif "left out" in said:
                self.left_out[said["left out"]] = said.get("why", "")
            elif "exception" in said:
                self._cause(f"exception {said['exception']}: {causes.plain(said.get('reason', ''))}", begun)
            elif "fault" in said:
                signal = said["fault"]
            elif "frame" in said:
                frames.append(said["frame"])
            elif "finished" in said:
                self.finished = True
        if signal is not None:
            self._cause(place(signal, frames), begun)
        if begun and over:
            self.ended[begun] = "the application ended"

    def _cause(self, words: str, function: str | None) -> None:
        cause = words + (f" (in {function})" if function else "")
        if cause not in self.causes:
            self.causes.append(cause)

    def done(self) -> list[str]:
        """For PARALLAX_DONE: what isn't to be tried again, and which windows are to be opened again for what is in them."""
        opened = [name for name, some in self.effects.items() if " / " not in name and any(re.match("shows (?:window '|a window without)", one) for one in some)]
        return [*self.effects, *self.ended, *(f"+{name}" for name in opened)]

    def facts(self) -> dict[str, bool]:
        facts = {"its event loop runs": self.started}
        facts |= {f"{START}: {line}": True for line in self.first}
        for name, some in self.effects.items():
            facts[f"{name}: goes on"] = True
            facts |= {f"{name}: {effect}": True for effect in some}
        facts |= {f"{name}: goes on": False for name in self.ended}
        return facts

    @property
    def window(self) -> bool:
        return any(line.startswith(("window '", "a window without")) for line in self.first)


def _short(effects: list[str]) -> list[str]:
    """Without the contents of a window that is gone as a whole."""
    gone = [effect.removeprefix("no longer shows ") for effect in effects if re.match("no longer shows (?:window '|a window without)", effect)]
    return [effect for effect in effects if not (effect.startswith("no longer shows ") and effect.endswith(tuple(f" in {window}" for window in gone)))]


def place(signal: int, frames: list[str]) -> str:
    """Where a program died: the innermost calls, without those that only carry out the end."""
    rest = [frame for frame in frames if frame != "?"]
    while len(rest) > 1 and _ENDING.search(rest[0]):
        rest.pop(0)
    return f"dies of signal {signal}" + (f" at {' < '.join(rest[:3])}" if rest else "")
