import json
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from parallax import build, runner, trial
from parallax.explorer import Exploration, place
from parallax.runner import Layer

PYTHON, STANDIN = shlex.quote(sys.executable), shlex.quote(str(Path(__file__).with_name("standin.py")))
LAYER = Layer(f"/usr/bin/env {{environment}} {PYTHON} {STANDIN} {{executable}}")


class StandIn(unittest.TestCase):
    """The whole way from an application to facts, with a program that answers like the explorer."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.library = self.folder / "explore.dylib"
        self.library.touch()
        if sys.platform == "darwin":  # there the loader really puts it into the stand-in, and ends that if it is no library
            subprocess.run(["clang", "-dynamiclib", "-arch", "arm64", "-arch", "x86_64", "-x", "c", "/dev/null", "-o", str(self.library)], check=True)

    def app(self, name="app", **script):
        file = self.folder / name
        file.touch()
        Path(f"{file}.json").write_text(json.dumps(script))
        return file

    def look(self, seconds=10, **script):
        return runner.run(self.app(**script), "test", LAYER, seconds, explorer=self.library)

    def test_functions_and_what_they_did(self):
        result = self.look(functions={"menu File > New": ["shows window 'Untitled'"], "menu Edit > Copy": []})
        self.assertTrue(result.complete)
        self.assertTrue(result.facts["menu File > New: shows window 'Untitled'"])
        self.assertTrue(result.facts["menu Edit > Copy: goes on"])
        self.assertTrue(result.facts["at the start: window 'Main'"])
        self.assertEqual(result.causes, [])

    def test_after_a_death_the_rest_is_tried(self):
        result = self.look(functions={"one": [], "two": "dies", "three": ["shows text"]})
        self.assertTrue(result.complete)
        self.assertFalse(result.facts["two: goes on"])
        self.assertTrue(result.facts["three: shows text"])
        self.assertFalse(result.facts["goes on or ends by itself without an error"])
        self.assertIn("dies of signal 11 at libobjc.A.dylib objc_msgSend < AppKit -[NSThing go] < test main (in two)", result.causes)

    def test_after_a_hang_the_rest_is_tried(self):
        result = self.look(functions={"one": "hangs", "two": []})
        self.assertFalse(result.facts["one: goes on"])
        self.assertTrue(result.facts["two: goes on"])
        self.assertIn("no longer answers (in one)", result.causes)

    def test_each_run_has_a_home_of_its_own(self):
        """An application that remembers how often it was started: the first time, every time."""
        program = self.folder / "counts"
        program.write_text("import os\nwith open(os.environ['HOME'] + '/starts', 'a+') as f:\n f.write('x'); f.seek(0); print('STUB:', f.read(), os.environ['HOME'])\n")
        layer = Layer(f"/usr/bin/env {{environment}} {PYTHON} {{executable}}")
        for _ in range(2):
            self.assertEqual(runner.run(program, "test", layer, 5, log_to=self.folder / "log").causes, ["placeholder: x"])
        self.assertEqual((self.folder / "log").read_text(), "STUB: x /parallax/run/home\n")

    def test_a_run_that_was_cut_short_says_so(self):
        result = self.look(seconds=2, functions={"one": [], "two": "slow"})
        self.assertFalse(result.complete)
        self.assertTrue(result.facts["one: goes on"])
        self.assertNotIn("two: goes on", result.facts)

    def test_an_application_that_never_starts(self):
        result = self.look(**{"never starts": True, "functions": {}})
        self.assertTrue(result.complete)
        self.assertFalse(result.facts["its event loop runs"])
        self.assertIn("missing symbol: _foo", result.causes)

    def test_damage_that_cant_be_planted_measures_nothing(self):
        result = runner.run(self.app(functions={}), "test", LAYER, 5, explorer=self.library, damage="-[No such]")
        self.assertIn("can't be broken", result.trouble)

    def test_an_application_that_refuses_the_explorer_isnt_measured(self):
        self.assertIn("couldn't get into", self.look(seconds=30, protected=True, functions={}).trouble)

    def test_the_explorer_needs_a_way_in(self):
        result = runner.run(self.app(functions={}), "test", Layer(f"{PYTHON} {{executable}}"), 5, explorer=self.library)
        self.assertIn("{environment}", result.trouble)

    def test_a_trial_finds_planted_damage_and_nothing_else(self):
        app = self.app(functions={"menu File > New": ["-[NSWindow show]", "shows window 'Untitled'"], "menu Edit > Copy": ["wants to open x"]})
        accounts = dict(trial.calibrate([app], LAYER, self.folder / "trial", ("-[NSWindow show]",), least=2, most=8, say=lambda _: None, seconds=10, explorer=self.library))
        self.assertEqual(accounts["nothing planted"].verdict(), "no difference proven")
        self.assertEqual(accounts["-[NSWindow show]"].facts["worse"], [("app", "menu File > New: shows window 'Untitled'")])

    def test_a_trial_goes_on_where_it_was(self):
        app, sides = self.app(functions={"one": []}), [trial.Side(LAYER)] * 2
        for least in (2, 3):
            trial.trial([app], *sides, self.folder / "trial", least=least, say=lambda _: None, seconds=10, explorer=self.library)
        self.assertEqual(len((self.folder / "trial/before.jsonl").read_text().splitlines()), 3)


class Answers(unittest.TestCase):
    def test_the_end_isnt_the_place(self):
        frames = ["libsystem_kernel.dylib linux_syscall", "libsystem_kernel.dylib sys_pthread_kill", "libsystem_c.dylib abort", "libobjc.A.dylib objc_exception_throw", "CoreFoundation -[NSException raise]", "AppKit -[NSDisplay init]", "app main"]
        self.assertEqual(place(6, frames), "dies of signal 6 at AppKit -[NSDisplay init] < app main")
        self.assertEqual(place(6, []), "dies of signal 6")

    def test_a_half_line_and_a_death_without_a_word(self):
        some = Exploration()
        some.read('{"ready": "x"}\n{"begin": "a"}\n{"did": "a", "effe', over=True)
        self.assertEqual(some.ended, {"a": "the application ended"})

    def test_windows_are_opened_again_for_what_is_in_them(self):
        some = Exploration()
        some.read('{"did": "menu A", "effects": ["shows window \'B\'"]}\n{"did": "menu C", "effects": []}\n', over=False)
        self.assertEqual(some.done(), ["menu A", "menu C", "+menu A"])

    def test_a_closed_window_is_said_once(self):
        some = Exploration()
        gone = ["no longer shows window 'B'", "no longer shows button X in window 'B'", "no longer shows field: y in window 'C'"]
        some.read(json.dumps({"did": "a", "effects": gone}), over=False)
        self.assertEqual(some.effects["a"], [gone[0], gone[2]])


@unittest.skipUnless(shutil.which("clang") and shutil.which("ld64.lld", path="/usr/bin:/usr/lib/llvm-18/bin:/usr/lib/llvm-19/bin:/usr/lib/llvm-20/bin"), "needs clang and lld")
class Building(unittest.TestCase):
    def test_the_explorer_and_the_example(self):
        with tempfile.TemporaryDirectory() as folder:
            for arch, processor in (("x86_64", 0x01000007), ("arm64", 0x0100000C)):
                for source, kind in ((build.INSIDE / "explore.m", 6), (Path(__file__).parents[1] / "examples/garden.m", 2)):
                    head = build.build(source, Path(folder, "out"), arch).read_bytes()[:16]
                    self.assertEqual([int.from_bytes(head[i : i + 4], "little") for i in (0, 4, 12)], [0xFEEDFACF, processor, kind])


if __name__ == "__main__":
    unittest.main()
