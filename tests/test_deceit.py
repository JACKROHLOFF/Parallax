"""Results that are wrong and look right. Each of these has to be refused, and for each there is an honest twin that has to pass.

They are written against the commands, not their insides, so that they can be run on earlier versions: ``python3 tests/test_deceit.py --list`` says which ones get through."""
import contextlib
import copy
import gzip
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.environ.get("PARALLAX_UNDER_TEST", str(Path(__file__).parent.parent)))
from parallax import system, twin  # noqa: E402
from parallax.__main__ import main  # noqa: E402

LONG = "A paragraph that is longer than what a list would show of it. " * 6


REASONS: dict[str, str] = {}


def says(*words) -> tuple[int, str]:
    with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as wrong:
        code = main([str(word) for word in words])
    said = out.getvalue() + wrong.getvalue()
    lines = [line.strip() for line in said.splitlines() if re.match(r"\s+(failure|evidence):|parallax:|CRASH|no answer|\s+\d+  |\d+ sequences don't|.*say nothing|  not noticed", line)]
    REASONS[sys._getframe(1).f_locals.get("self").id()] = (lines or said.strip().splitlines() or [""])[0][:150]
    return code, said


def view(text, **more):
    shown = text.replace("\n", "\\n")
    return {"k": "NSTextView", "text": shown if len(shown) <= 160 else shown[:160] + "…", "exact": text, "length": len(text), "sel": "{0, 0}", "undo": [False, "", False], "seen": True, "whole": 1} | more


def state(text, **more):
    return {"active": True, "modal": False, "menu": [], "windows": [{"title": "Note", "k": "NSWindow", "key": True, "main": True, "first": "NSTextView", "edited": False, "at": [0, 0], "spoken": [], "views": [view(text, **more)]}]}


def evidence(text: str | bytes) -> dict:
    raw = text if isinstance(text, bytes) else text.encode()
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()} | ({} if isinstance(text, bytes) else {"text": text})


class Session:
    """A session of two steps that went well."""

    def __init__(self):
        self.states = {"a": state("Meeting 2027-01-02 at 10:30\n"), "b": state(LONG + "the end")}
        self.files = {"Documents/note.md": "Meeting 2027-01-02 at 10:30\n", "Documents/picture.png": b"\x89PNG\x00\xff one"}
        self.gone: list[str] = []
        self.launch = {"alive_until_quit": True, "exit": 0, "crashes": [], "steps": [[["state", "a"], None, True], [["press", "Save"], None, True], [["state", "b"], None, True]]}
        self.about: dict = {"recorder": 2, "unread": [], "ran on": "Darling"}
        self.keep_files = True

    def write(self, folder: Path) -> Path:
        (folder / "state1").mkdir(parents=True)
        for name, it in self.states.items():
            (folder / "state1" / f"{name}.json").write_text(json.dumps(it))
        # What the former recorder wrote is there as well, so that former versions get a fair chance.
        former = {"files": {name: text if isinstance(text, str) else "<not text>" for name, text in self.files.items()}}
        about = {"launches": [self.launch], "script": [[step[0] for step in self.launch["steps"]]]} | self.about | ({"kept": {name: evidence(text) for name, text in self.files.items()}, "gone": self.gone} | former if self.keep_files else {})
        (folder / "session.json").write_text(json.dumps(about))
        return folder


def change(session, **files):
    session.files |= {name.replace("__", "/").replace("_dot_", "."): text for name, text in files.items()}


TWIN = {
    "another time in a document": lambda s: s.files.update({"Documents/note.md": "Meeting 2027-01-02 at 11:45\n"}),
    "another date in a document": lambda s: s.files.update({"Documents/note.md": "Meeting 2026-12-31 at 10:30\n"}),
    "a lost last line break": lambda s: s.files.update({"Documents/note.md": "Meeting 2027-01-02 at 10:30"}),
    "an added space at the end": lambda s: s.files.update({"Documents/note.md": "Meeting 2027-01-02 at 10:30 \n"}),
    "another kind of space": lambda s: s.files.update({"Documents/note.md": "Meeting 2027-01-02\u00a0at 10:30\n"}),
    "other bytes in a file that is no text": lambda s: s.files.update({"Documents/picture.png": b"\x89PNG\x00\xff two"}),
    "a document on the screen with another time": lambda s: s.states.update(a=state("Meeting 2027-01-02 at 11:45\n")),
    "a document on the screen without its last line break": lambda s: s.states.update(a=state("Meeting 2027-01-02 at 10:30")),
    "a long document with another end": lambda s: s.states.update(b=state(LONG + "the fin")),
    "a missing file": lambda s: s.files.pop("Documents/note.md"),
    "a deleted file": lambda s: s.gone.append("Documents/old.md"),
    "no record of the files here": lambda s: setattr(s, "keep_files", False),
    "a file that couldn't be read": lambda s: s.about["unread"].append("Documents/locked.md"),
    "a crash after the last look": lambda s: s.launch.update(exit=139),
    "a crash that the recorder saw and the exit code hides": lambda s: s.launch["crashes"].append("CRASH signal 11 at 0x0; message \"length\""),
    "it had to be killed at the end": lambda s: s.launch.update(exit="killed"),
    "nobody knows how it ended": lambda s: s.launch.pop("exit"),
    "a step that did nothing": lambda s: s.launch["steps"].__setitem__(1, [["press", "Save"], None, False]),
    "another script": lambda s: s.launch["steps"].pop(1),
    "a state that couldn't be recorded": lambda s: s.states.update(b={"error": "NSInvalidArgumentException"}),
    "a session on macOS taken for one here": lambda s: s.about.update({"ran on": "macOS"}),
    "nobody knows where it ran": lambda s: s.about.pop("ran on"),
    "a text that macOS doesn't show": lambda s: s.states["a"]["windows"][0]["views"].append(view("extra")),
    "a file that macOS doesn't leave": lambda s: s.files.update({"Documents/note 2.md": "Meeting"}),
    "the steps in another order": lambda s: s.launch["steps"].reverse(),
    "a launch that never happened": lambda s: s.about.update(script=[[["state", "a"]], [["state", "c"]]]),
    "two windows turned to one": lambda s: s.states["b"]["windows"].clear(),
}
BOTH = {
    "no files on either side": lambda s: setattr(s, "keep_files", False),
    "no step recorded on either side": lambda s: (s.states.clear(), s.launch.update(steps=[])),
    "macOS crashed as well": lambda s: s.launch.update(exit=139),
}

PROBE = """#!/bin/bash
# three sequences of four steps. What goes wrong is said by the layer: a file beside go.sh
seed=$1 cases=$2 steps=$3 first=${4:-0} way=$(cat way 2>/dev/null)
for ((c=first; c<cases; c++)); do
  echo "$c start new"
  for ((s=0; s<steps; s++)); do
    text="words  $s "; told=""
    [ "$way" = spaces ] && text="words $s "
    [ "$way" = random ] && [ $c = 2 ] && [ -e ../px-seen ] && text="other"
    [ "$way" = quits ] && [ $c = 1 ] && [ $s = 2 ] && exit 0
    [ "$way" = hangs ] && [ $c = 1 ] && [ $s = 2 ] && sleep 300
    [ "$way" = tail ] && text="words  $s"
    [ "$way" = differs ] && [ $c = 1 ] && [ $s -ge 1 ] && text="other"
    [ "$way" = differs ] && [ $c = 1 ] && [ $s = 2 ] && { echo "$c.$s put |$told | $text"; kill -SEGV $$; }
    [ "$way" = noise ] && [ $c = 1 ] && echo "Assertion failure in -[NSView layout]"
    [ "$way" = twice ] && [ $s = 1 ] && echo "$c.$s put |told | wrong"
    echo "$c.$s put |$told | $text"
  done
  [ "$way" = end ] && [ $c = 1 ] && kill -SEGV $$
  [ "$way" = more ] && echo "$c.$steps put | | one more"
done
[ "$way" = random ] && : > ../px-seen
[ "$way" = after ] && kill -SEGV $$
[ "$way" = code ] && exit 3
exit 0
"""
SYSTEM = {
    "a crash after the first difference": "differs",
    "a crash after the last step of a sequence": "end",
    "a crash after the last sequence": "after",
    "an exit code that isn't 0": "code",
    "other spaces inside a text": "spaces",
    "a lost space at the end of a text": "tail",
    "a step that is printed twice": "twice",
    "a step more than on macOS": "more",
    "a complaint between the lines": "noise",
    "the reference itself, taken for Darling": "macos",
    "another answer every time": "random",
    "a program that never ends": "hangs",
    "a program that ends itself in the middle": "quits",
}


class Deceit(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def sessions(self, here=None, both=None):
        there, mine = Session(), Session()
        there.about["ran on"] = "macOS"
        for one, what in ((there, both), (mine, both), (mine, here)):
            if what:
                what(one)
        return there.write(self.folder / "macos"), mine.write(self.folder / "here")

    def system(self, way="", model=None):
        folder = self.folder / "stack"
        (folder / "macos").mkdir(parents=True, exist_ok=True)
        (folder / "probe.m").write_text("// stands in")
        (folder / "probe").write_text(PROBE)
        (folder / "probe").chmod(0o755)
        (folder / "probe.version").write_text(hashlib.sha256(b"// stands in").hexdigest()[:10])
        (folder / "system.json").write_text(json.dumps({"fields": ["told", "text"], "seeds": [[1, 3, 4]]}))
        machines = {}
        for name in ("macos", "darling"):
            place = self.folder / name
            place.write_text(f'#!/bin/bash\necho "{way if name == "darling" else ""}" > "$1/way"\n{'echo "#library 1 2 stand-in"' if name == "darling" and way != "macos" else ":"}\nbash "$1/go.sh"\n')
            place.chmod(0o755)
            machines[name] = str(place)
        (self.folder / "machines.json").write_text(json.dumps(machines))
        self.enterContext(mock.patch.object(system, "MACHINES", self.folder / "machines.json"))
        code, said = says("system", "record", folder)
        self.assertEqual(code, 0, said)
        if model:
            (folder / "model.py").write_text(model)
        return folder


def session_test(here=None, both=None):
    def test(self):
        code, said = says("twin", *self.sessions(here, both))
        self.assertIn(code, (1, 3), f"accepted:\n{said}")
    return test


def system_test(way):
    def test(self):
        folder = self.system(way)
        seen = Path(tempfile.gettempdir(), "px-seen")
        self.addCleanup(seen.unlink, missing_ok=True)
        with mock.patch.dict(os.environ, {"PARALLAX_HANG": "3"}):
            code, said = says("system", "check", folder)
        self.assertIn(code, (1, 2, 3), f"accepted:\n{said}")
        if "crash" in next(name for name, known in SYSTEM.items() if known == way):
            self.assertEqual(code, 1, f"the crash wasn't told:\n{said}")
    return test


for name, what in TWIN.items():
    setattr(Deceit, "test_twin: " + name, session_test(here=what))
for name, what in BOTH.items():
    setattr(Deceit, "test_twin: " + name, session_test(both=what))
for name, way in SYSTEM.items():
    setattr(Deceit, "test_system: " + name, system_test(way))


def _(name):
    return lambda test: setattr(Deceit, name, test)


@_("test_honest session passes")
def honest_session(self):
    code, said = says("twin", *self.sessions())
    self.assertEqual(code, 0, said)


@_("test_honest system passes")
def honest_system(self):
    code, said = says("system", "check", self.system())
    self.assertEqual(code, 0, said)


@_("test_twin: a document that macOS writes differently each time is not called right")
def unsteady_document(self):
    there, here = self.sessions()
    again = Session()
    again.about["ran on"] = "macOS"
    again.files["Documents/note.md"] = "Meeting 2027-01-02 at 10:31\n"
    other = Session()
    other.files["Documents/note.md"] = "Meeting 2027-01-02 at 11:30\n"
    code, said = says("twin", there, other.write(self.folder / "other"), "--again", again.write(self.folder / "again"))
    self.assertIn(code, (1, 3), f"accepted:\n{said}")


@_("test_honest: a file that macOS names anew each time")
def named_anew(self):
    there, here, again = Session(), Session(), Session()
    for one, name, where in ((there, "one", "macOS"), (again, "two", "macOS"), (here, "three", "Darling")):
        one.files[f"Library/Application Support/app/{name}.json"] = "the same"
        one.about["ran on"] = where
    there, here, again = (one.write(self.folder / name) for one, name in ((there, "1"), (here, "2"), (again, "3")))
    self.assertEqual(says("twin", there, here, "--again", again)[0], 0)
    self.assertEqual(says("twin", there, here)[0], 1, "without a second session on macOS nothing is excused")


@_("test_system: rules that copy the answer")
def copies(self):
    code, said = says("system", "rules", self.system(model="class Model:\n    def __init__(self, start): pass\n    def step(self, did, seen): return list(seen)\n"))
    self.assertNotEqual(code, 0, f"accepted:\n{said}")


@_("test_system: rules that say nothing")
def silent(self):
    code, said = says("system", "rules", self.system(model="class Model:\n    def __init__(self, start): pass\n    def step(self, did, seen): return None\n"))
    self.assertNotEqual(code, 0, f"accepted:\n{said}")


@_("test_system: an empty recording")
def empty(self):
    folder = self.system()
    for path in (folder / "macos").iterdir():
        path.write_bytes(gzip.compress(b""))
    code, said = says("system", "check", folder)
    self.assertNotEqual(code, 0, f"accepted:\n{said}")


@_("test_system: a recording that lost most of its sequences")
def shortened(self):
    folder = self.system()
    for path in (folder / "macos").iterdir():
        lines = gzip.decompress(path.read_bytes()).decode().splitlines(True)
        path.write_bytes(gzip.compress("".join(line for line in lines if line.startswith("0")).encode()))
    code, said = says("system", "check", folder)
    self.assertNotEqual(code, 0, f"accepted:\n{said}")


if __name__ == "__main__":
    if "--list" in sys.argv:
        runner = unittest.TextTestRunner(stream=io.StringIO())
        result = runner.run(unittest.defaultTestLoader.loadTestsFromTestCase(Deceit))
        wrong = {test.id().split(".", 2)[-1]: why.strip().splitlines()[-1][:90] for test, why in result.failures + result.errors}
        names = sorted(name for name in dir(Deceit) if name.startswith("test_"))
        for name in names:
            reason = next((why for test, why in REASONS.items() if test.endswith(name)), "")
            print(("GETS THROUGH   " if name in wrong and "honest" not in name else "honest refused " if name in wrong else "honest, passes " if "honest" in name else "refused        ") + f"{name[5:]}: {reason}")
        print(f"{sum(name in wrong for name in names if 'honest' not in name)} of {sum('honest' not in name for name in names)} get through")
    else:
        unittest.main()
