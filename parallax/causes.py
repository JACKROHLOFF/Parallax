"""Name what stopped an application, in words that are the same in every run.

The words have to be stable: comparing two versions of the compatibility layer asks whether a cause is *gone*, and a
cause that carries an address or a process number would always be gone.
"""

from __future__ import annotations

import re

# (kind, pattern). The order is the order in which they are worth looking at.
PATTERNS = [
    ("missing library", r"Library not loaded: (\S+)"),
    ("missing symbol", r"Symbol not found: (\S+)"),
    ("missing symbol", r"dyld: going on without (\S+?),"),
    ("unknown method", r"([-+]\[.+? \S+?\]): unrecognized selector sent to"),
    ("uncaught exception", r"Terminating app due to uncaught exception:? (.+)"),
    ("Swift stopped", r"^(?:\S+: )?Fatal error: (.+)"),
    ("assertion", r"[Aa]ssertion failed: (.+)"),
    ("not implemented", r"^(.*\b[Uu]nimplemented\b.*)"),
    ("placeholder", r"^STUB: (\S+)"),
]


# What NSLog puts in front of a line: time, program, process and thread
_STAMP = re.compile(r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d+(?:[+-]\d{4})? .{1,80}?\[\d+:\w+\] ", re.M)


def plain(text: str) -> str:
    """Take out what differs from run to run: addresses, long numbers, identifiers."""
    text = re.sub(r"\b[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}\b", "N", text)
    text = re.sub(r"0x[0-9a-fA-F]+|\b(?=[0-9a-f]*\d)[0-9a-f]{8,}\b|\b\d{4,}\b", "N", text)
    return re.sub(r"\s+", " ", text).strip()[:200]


def from_log(log: str) -> list[str]:
    """All causes that a log names, the likeliest first, each once."""
    found, log = {}, _STAMP.sub("", log)
    for kind, pattern in PATTERNS:
        for words in re.findall(pattern, log, re.M):
            found.setdefault(f"{kind}: {plain(words)}")
    return list(found)


def from_exit(code: int | None) -> list[str]:
    """A process that a signal ended says so in its exit status: negative, or 128 and more behind a shell."""
    if code is None:
        return []
    signal = -code if code < 0 else code - 128 if 128 < code < 160 else 0
    return [f"ended by signal {signal}"] if signal else []
