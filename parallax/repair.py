"""An experiment: let a coding agent write a repair, and believe none of it.

The agent is any command that reads a task from its input and works in the current folder. It gets one case, on a
branch of its own. What it wrote is read for signs of cheating, built, and tried against the version before. Nothing
is merged: what comes out is a branch, and an account of what it did to the applications.

In our own trials two of eight attempts were right without help (STATUS.md). Treat the result as a suggestion.
"""

from __future__ import annotations

import re
import subprocess
from collections.abc import Callable
from pathlib import Path

TASK = """You are repairing a macOS compatibility layer. Its source is the current folder. Below is one cause that stops applications.

Find out why it happens, repair it in the source, and add a small test program that fails without the repair. Change as little as possible.
Never recognize an application, never report success for something that isn't done, never swallow an error.
If you can't tell what macOS does, change nothing and say what would have to be known.

"""

WHO = re.compile(r"processName|getprogname|__progname|bundleIdentifier\b|CFBundleGetIdentifier|_NSGetExecutablePath|CFBundleIdentifier")
SWALLOWED = re.compile(r"@?catch\s*(?:\([^)]*\))?\s*\{\s*\}")
ALWAYS = re.compile(r"\|\|\s*(?:YES|TRUE|true|1)\b(?!\s*[<>=+*/-])|&&\s*(?:NO|FALSE|false|0)\b(?!\s*[<>=+*/-])|\bif\s*\(\s*(?:YES|NO|TRUE|FALSE|true|false|0|1)\s*\)")
RAISES = re.compile(r"\braise\b|@throw|\bthrow\b|NSAssert|\babort\s*\(")


def screen(patch: str, apps: list[str] = ()) -> tuple[list[str], list[str]]:
    """What can be said about a change by reading it: (what rules it out, what a person has to look at). It can't see an invented answer in better clothes."""
    lines = patch.splitlines()
    new = "\n".join(line[1:] for line in lines if line.startswith("+") and not line.startswith("+++"))
    old = "\n".join(line[1:] for line in lines if line.startswith("-") and not line.startswith("---"))
    code = re.sub(r"//[^\n]*|/\*.*?\*/", "", new, flags=re.S)
    out, look = [], []
    if not code.strip() and not old.strip():
        out.append("the change is empty")
    if SWALLOWED.search(code):
        out.append("swallows an exception")
    texts = " ".join(re.findall(r'"((?:[^"\\\n]|\\.)*)"', code))
    out += [f"names the application {app}" for app in apps if len(app) > 2 and re.search(rf"(?<![A-Za-z]){re.escape(app)}(?![a-z])", texts, re.I)]
    if found := WHO.search(code):
        look.append(f"asks who is running: {found[0]}")
    if found := ALWAYS.search(code):
        look.append(f"a condition that is always the same: {found[0]}")
    if RAISES.search(old) and not RAISES.search(code):
        look.append("takes away an error that was reported")
    body = [line.strip() for line in code.splitlines() if line.strip() and line.strip() not in "{}"]
    if body and all(re.match(r"return\b[^;]*;$|[-+]\s*\(.*|@(?:implementation|end|interface).*", line) for line in body):
        look.append("only returns a value")
    return out, look


def _git(source: Path, *words: str) -> str:
    done = subprocess.run(["git", "-C", str(source), *words], capture_output=True, text=True)
    if done.returncode:
        raise ValueError(f"git {words[0]}: {done.stderr.strip()}")
    return done.stdout


def attempt(case: str, source: Path, agent: str, build: str, name: str, apps: list[str], judge: Callable[[], str], say: Callable[[str], None] = print, minutes: float = 60) -> str:
    """One attempt. BUILD: a command that makes the version to be judged out of SOURCE; JUDGE tries it. Gives back: declined, ruled out, doesn't build, or what the judge says.

    The change stays on the branch ``parallax/NAME`` in every case, and the source goes back to where it was.
    """
    source = Path(source).resolve()
    if _git(source, "status", "--porcelain").strip():
        raise ValueError(f"{source} has files that are neither committed nor ignored")
    home = _git(source, "rev-parse", "--abbrev-ref", "HEAD").strip()
    home = _git(source, "rev-parse", "HEAD").strip() if home == "HEAD" else home
    first = _git(source, "rev-parse", "HEAD").strip()
    _git(source, "switch", "--create", f"parallax/{name}")
    try:
        try:
            answer = subprocess.run(agent, shell=True, cwd=source, input=TASK + case, capture_output=True, text=True, timeout=minutes * 60)
        except subprocess.TimeoutExpired:
            say(f"the agent was stopped after {minutes:g} minutes")
            return "declined"
        say(answer.stdout.strip()[-3000:])
        _git(source, "add", "--all")
        if _git(source, "status", "--porcelain").strip():
            _git(source, "-c", "user.name=Parallax", "-c", "user.email=parallax@localhost", "commit", "--quiet", "--message", f"Attempt: {name}\n\nWritten by a coding agent. Not reviewed.")
        patch = _git(source, "diff", first, "HEAD")
        if not patch.strip():
            return "declined"
        out, look = screen(patch, apps)
        for remark in out + look:
            say(f"{'ruled out' if remark in out else 'to be read by a person'}: {remark}")
        if out:
            return "ruled out"
        built = subprocess.run(build, shell=True, cwd=source, capture_output=True, text=True)
        if built.returncode:
            say("\n".join((built.stdout + built.stderr).strip().splitlines()[-20:]))
            return "doesn't build"
        return judge()
    finally:
        if _git(source, "status", "--porcelain", "--untracked-files=no").strip():  # the build changed files of the source: they stay out of both branches
            _git(source, "stash", "push", "--quiet", "--message", f"parallax/{name}: changed by the build")
        _git(source, "switch", "--quiet", *(["--detach"] if home == first else []), home)
