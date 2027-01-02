"""The same questions to several Macs, from the question to the report. The Macs are played (standin_mac.py), and what differs between them was planted: exactly that has to come out."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from parallax import find, macs, mend, recording, references

from . import standin_mac as standin

quiet = lambda *_: None
PROGRAMS = {
    "same.m": "echo hello",
    "version.m": 'case $version in 15*) echo old;; *) echo new;; esac',
    "crash.m": 'case $version in 27*) kill -ABRT $$;; *) echo fine;; esac',
    "processor.m": "echo $processor",
    "chance.m": 'echo "$$"; [ -e /nonexistent ]',
    "place.m": 'pwd; echo "$HOME" "$TMPDIR" "$TZ" "$LANG" "$SECRET"',
    "slow.m": "exec sleep 30",
    "broken.m": "//broken",
    "leaves.m": 'ls; touch something; echo "in an empty folder"',
}
CALLS = '''#!/usr/bin/env python3
"""Plays a program of generated calls: @number before each call, =number, a tab and the answer after it, END"""
import os, signal, sys
cases, first, last = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
version = open(os.path.join(os.path.dirname(cases), "../version")).read().strip()
for line in open(cases):
    n = int(line.split("\\t")[0])
    if first <= n < last:
        print(f"@{n}", flush=True)
        if n == 30 and version.startswith("15"):
            os.kill(os.getpid(), signal.SIGSEGV)
        print(f"={n}\\t{'old' if n % 10 == 0 and version.startswith('15') else 'answer'} {n}", flush=True)
print("END", flush=True)
'''


def write_programs(folder: Path) -> Path:
    folder.mkdir()
    for name, text in PROGRAMS.items():
        (folder / name).write_text("#import <Foundation/Foundation.h>\n" + "\n".join("//sh " + line if not line.startswith("//") else line for line in text.splitlines()) + "\nint main(void) { return 0; }\n")
    return folder


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="p-")
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.enterContext(mock.patch.object(macs, "HOME", self.folder / "m"))
        self.enterContext(mock.patch.object(recording, "SECONDS", 1))
        self.enterContext(mock.patch.dict(os.environ, {"SECRET": "nobody may see this"}))
        self.to = self.folder / "references"

    def walls(self, text='[ "$1" = -f ] && grep -q "deny" "$2" || exit 65\nshift 2\nexec "$@"'):
        """Programs find sandbox-exec in /usr/bin on a Mac. Here it is played, and the surroundings have to lead to it"""
        standin.program(self.folder / "walls/sandbox-exec", f"#!/bin/sh\n{text}\n")
        return mock.patch.object(recording, "SURROUNDINGS", "env -i PATH=" + f"{self.folder}/walls:" + recording.SURROUNDINGS.split("PATH=", 1)[1])

    def mac(self, name, version, build, **says):
        kind = says.pop("kind", "virtual")
        its = standin.mac(self.folder, name, kind, version=version, build=build, **says)
        its.about = {"build": build, "version": version, "intel": bool(says.get("intel"))}
        its.save()
        return its

    def sweep(self, some, questions, **more):
        return recording.sweep(some, questions, self.to, say=quiet, one=standin.compiles, how=standin.how, **more)


class Programs(Base):
    def test_what_was_planted_comes_out(self):
        some = [self.mac("old", "15.6.1", "24G90", intel=True), self.mac("middle", "26.6.2", "25G83", intel=True), self.mac("new", "27.3.1", "26C91", intel=True)]
        questions = recording.suite(str(write_programs(self.folder / "q")))
        self.assertEqual(self.sweep(some, [questions], rounds=2), {})
        found = references.load(self.to)
        self.assertEqual([one.name for one in found], [f"{v}-virtual-{p}" for v in ("15.6.1-24G90", "26.6.2-25G83", "27.3.1-26C91") for p in ("arm64", "x86_64")])
        its = references.compare(found, questions.name)
        self.assertEqual({one.key: (one.causes, one.changes) for one in its.differences}, {
            "version": (["version"], [("15.6.1 24G90", "26.6.2 25G83")]),
            "crash": (["version"], [("26.6.2 25G83", "27.3.1 26C91")]),
            "processor": (["processor"], []),
        })
        self.assertEqual(its.unsteady, {"chance"})
        suite = found[0].suites[questions.name]
        self.assertEqual(json.loads(suite.answers["place"])["out"], "/<here>/work\n/<here>/work /<here>/work UTC en_US.UTF-8 ".replace("/<", "<"))
        self.assertEqual(json.loads(suite.answers["slow"])["end"], "no end")
        self.assertEqual(json.loads(suite.answers["leaves"])["out"], "in an empty folder")  # also the second and third time
        self.assertEqual(json.loads(found[-1].suites[questions.name].answers["crash"])["end"], "signal 6")
        self.assertEqual(suite.how["not built"], {"broken": "there is a mistake in it"})
        self.assertEqual(suite.rounds, 2)

    def test_only_what_is_missing_is_asked(self):
        some = [self.mac("old", "15.6.1", "24G90")]
        folder = self.folder / "q"
        write_programs(folder)
        for name in ("slow.m", "chance.m"):
            (folder / name).unlink()
        questions = recording.suite(str(folder))
        self.sweep(some, [questions])
        with mock.patch.object(recording, "record", side_effect=AssertionError("asked again")):
            self.assertEqual(self.sweep(some, [questions]), {})
        some.append(self.mac("new", "27.3.1", "26C91"))
        asked = []
        real = recording.record
        with mock.patch.object(recording, "record", side_effect=lambda mac, *rest, **more: asked.append(mac.name) or real(mac, *rest, **more)):
            self.sweep(some, [questions])
            self.assertEqual(asked, ["new"])
            (folder / "same.m").write_text((folder / "same.m").read_text().replace("hello", "goodbye"))  # other questions now
            self.sweep(some, [recording.suite(str(folder))])
            self.assertEqual(sorted(asked), ["new", "new", "old"])

    def test_one_that_fails_keeps_nobody(self):
        gone = self.mac("gone", "26.6.2", "25G83")
        gone.words = ["/bin/sh", "-c", "echo the cable is out >&2; exit 1", "{script}"]
        wrong = self.sweep([gone, self.mac("new", "27.3.1", "26C91")], [recording.suite(str(write_programs(self.folder / "q")))])
        self.assertEqual(list(wrong), ["gone: programs-q"])
        self.assertIn("the cable is out", wrong["gone: programs-q"])
        self.assertEqual([one.version for one in references.load(self.to)], ["27.3.1"])

    def test_on_somebodys_own_mac_everything_is_walled_in(self):
        folder = self.folder / "q"
        write_programs(folder)
        its = self.mac("own", "27.3.1", "26C91", **{**{key: value for key, value in standin.NATIVE.items() if key not in ("version", "build")}, "kind": "native"})
        its.spare = False
        with self.walls():
            self.sweep([its], [recording.suite(str(folder))])
        found = references.load(self.to)[0]
        self.assertEqual((found.who["kind"], found.suites["programs-q"].walled), ("native", True))
        (folder / "same.m").write_text("#import <AppKit/AppKit.h>\n" + (folder / "same.m").read_text())
        wrong = self.sweep([its], [recording.suite(str(folder))])
        self.assertIn("needs the desktop", wrong["own: programs-q"])
        # Without a sandbox there is no answer at all, rather than an answer from outside of it
        (folder / "same.m").write_text((folder / "same.m").read_text().split("\n", 1)[1] + "//\n")
        with self.walls("echo 'sandbox-exec: no such thing' >&2; exit 71"):
            self.assertIn("couldn't be started", self.sweep([its], [recording.suite(str(folder))])["own: programs-q"])


@unittest.skipUnless(recording.CALLS.is_dir(), "the lab isn't here")
class Calls(Base):
    def test_generated_calls_through_drive(self):
        """recording.py -> drive.py -> parallax mac exec -> the Mac: all of it as it is, but the program"""
        def generate(questions, folder):
            (folder / "foundation.m").write_text("// flags: \n")
            (folder / "foundation.cases").write_text("".join(f"{n}\tNSString\t-\tlength\t0\n" for n in range(100)))

        def one(source, out, processor, extra):
            standin.program(out, CALLS)
            return ""

        with mock.patch.object(recording, "generate", generate):
            some = [self.mac("old", "15.6.1", "24G90"), self.mac("new", "27.3.1", "26C91")]
            self.assertEqual(recording.sweep(some, [recording.suite("foundation")], self.to, 2, say=quiet, one=one, how=standin.how), {})
        found = references.load(self.to)
        self.assertEqual([len(one.suites["calls-foundation"].answers) for one in found], [100, 100])
        self.assertEqual(found[0].suites["calls-foundation"].answers["30"], "ends (SIGSEGV)")
        self.assertEqual(found[0].suites["calls-foundation"].answers["31"], "answer 31")
        its = references.compare(found, "calls-foundation")
        self.assertEqual([one.key for one in its.differences], [str(n) for n in range(0, 100, 10)])
        self.assertTrue(all(one.causes == ["version"] for one in its.differences))


class Confirm(Base):
    """fast confirm --on: a test is only worth a repair if every macOS passes it"""

    def case(self, name, text, sealed="exit 0"):
        folder = self.folder / "cases"
        folder.mkdir(exist_ok=True)
        find.keep(folder, find.Case(name, "foundation", "-[NSString length]", ["1"], [], ["2"], 0, "27.3.1"), f"//sh {text}\n", f"//sh {sealed}\n")
        return folder / f"{name}.m"

    def test_on_several(self):
        some = [self.mac("old", "15.6.1", "24G90"), self.mac("new", "27.3.1", "26C91")]
        paths = [self.case("a", "echo ok"), self.case("b", 'case $version in 15*) echo FAIL; exit 1;; esac'), self.case("c", "echo no; exit 1"), self.case("d", "echo ok", "exit 1")]
        with self.walls():
            said = recording.confirm(paths, some, quiet, standin.compiles, standin.how)
        self.assertEqual([one["result"] for one in said], ["passes", "depends on the version", "fails", "sealed calls: fails"])
        self.assertEqual(said[0]["macos"], "15.6.1 and 27.3.1")
        self.assertIn("passes on 27.3.1 virtual arm64; not on 15.6.1 virtual arm64: FAIL", said[1]["said"])
        # And what the repair makes of that: nothing, unless all of them passed
        for path, one in zip(paths, said):
            case = find.load(path.with_suffix(".json"))
            case.checked = one
            text = (path.read_text(), path.with_suffix(".sealed.m").read_text())
            find.keep(path.parent, case, *text)
        self.assertEqual(find.load(paths[0].with_suffix(".json")).checked["result"], "passes")
        import inspect
        self.assertIn('case.checked.get("result") != "passes"', inspect.getsource(mend))


    def test_a_program_that_never_started_has_passed_nothing(self):
        if Path("/usr/bin/sandbox-exec").exists():
            self.skipTest("this is a Mac")
        with self.assertRaisesRegex(macs.NoAnswer, "couldn't be started on new: parallax: No such file"):
            recording.confirm([self.case("a", "echo ok")], [self.mac("new", "27.3.1", "26C91")], quiet, standin.compiles, standin.how)


class CommandLine(Base):
    def run_it(self, *words, code=0):
        path = f"{standin.toolchain(self.folder / 'tools')}:{os.environ['PATH']}"
        done = subprocess.run([sys.executable, "-W", "error", "-m", "parallax", "mac", *map(str, words)], capture_output=True, text=True, cwd=recording.TOP, env={**os.environ, "PARALLAX_MACS": str(macs.HOME), "PATH": path})
        self.assertEqual(done.returncode, code, done.stderr + done.stdout)
        return done.stdout + done.stderr

    def test_record_and_differences(self):
        self.mac("old", "15.6.1", "24G90")
        self.mac("new", "27.3.1", "26C91")
        folder = self.folder / "q"
        write_programs(folder)
        for name in ("slow.m", "chance.m", "place.m"):
            (folder / name).unlink()
        self.assertIn("macOS 15.6.1 (24G90)", self.run_it("list"))
        self.run_it("record", folder, "--to", self.to, "--rounds", 2)
        page = (self.to / "REPORT.md").read_text()
        for wanted in ("**crash**", "**version**", "2 between 15.6.1 24G90 and 27.3.1 26C91", "**virtual**"):
            self.assertIn(wanted, page)
        self.assertNotIn("**same**", page)
        self.run_it("differences", "programs-q", "--references", self.to, "--json", self.folder / "d.json")
        self.assertEqual(sorted(one["key"] for one in json.loads((self.folder / "d.json").read_text())["programs-q"]["differences"]), ["crash", "version"])
        self.assertIn("everything is there already", self.run_it("record", folder, "--to", self.to, "--rounds", 2))

    def test_what_isnt_there_is_said(self):
        self.assertIn("no Mac to ask", self.run_it("record", "asked", code=3))
        self.assertIn("isn't in the list", self.run_it("make", "99", code=3))
        self.assertIn("no suite is called", self.run_it("record", "nothing", "--on", "here", code=3))


class Suites(unittest.TestCase):
    def test_flags(self):
        self.assertEqual(recording.flags("// CFLAGS: -framework AppKit -framework Foundation -fobjc-arc\n#import <AppKit/AppKit.h>\n"), ["-fobjc-arc", "-framework", "AppKit", "-framework", "Foundation"])
        self.assertEqual(recording.flags("int main(void) {}"), ["-framework", "Foundation"])
        self.assertEqual(recording.flags("// clang x.m -o /etc/passwd -Xlinker -evil -framework Cocoa && rm -rf /\n"), ["-framework", "Cocoa"])

    @unittest.skipUnless(recording.CALLS.is_dir(), "the lab isn't here")
    def test_ours(self):
        for name in ("asked", "differences"):
            its = recording.suite(name)
            self.assertGreater(len(its.sources), 100)
            self.assertEqual(len({path.stem for path in its.sources}), len(its.sources))

    def test_rounds(self):
        self.assertEqual(recording.merged([{"1": "a", "2": "b"}, {"1": "a", "2": "c"}, {"1": "a"}]), ({"1": "a"}, {"2": ["b", "c", "no answer"]}))


if __name__ == "__main__":
    unittest.main()
