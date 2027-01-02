import ast
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from parallax import system, twin

# A subsystem that stands in for one of macOS: a stack that holds three things at most. The probe is a script, both machines are this computer.
PROBE = """#!/usr/bin/env python3
import random, sys
seed, cases, steps, first = (*map(int, sys.argv[1:4]), int(sys.argv[4]) if len(sys.argv) > 4 else 0)
import os
way = os.environ.get("WAY", "right")
for case in range(first, cases):
    dice, held = random.Random(seed * 1000 + case), []
    if way == "leak" and case > first: held = [0]
    print(f"{case} start empty")
    for step in range(steps):
        if dice.random() < .7:
            did, told = f"push({step})", ""
            if len(held) < (4 if way == "wrong" else 3): held.append(step)
            else: told = "full"
        else:
            did, told = "pop", ""
            if held: held.pop()
            elif way == "crash": sys.stdout.flush(); os._exit(139)
            else: told = "raises"
        if way == "clock" and case % 9 == 0: told += str(random.SystemRandom().random())
        print(f"{case}.{step} {did} |{told} | {','.join(map(str, held))} | n{len(held)}")
"""
MODEL = '''
class Model:
    def __init__(self, start):
        self.held = []
    def step(self, did, seen):
        told = ""
        if did.startswith("push"):
            if len(self.held) < 3:
                self.held.append(did[5:-1])
            else:
                told = "full"
        elif self.held:
            self.held.pop()
        else:
            told = "raises"
        return [told, ",".join(self.held), f"n{len(self.held)}"]
'''


class SystemTest(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.system = self.folder / "stack"
        system.new(self.system)
        (self.system / "system.json").write_text(json.dumps({"fields": ["told", "held", "count"], "seeds": [[1, 60, 10]]}))
        (self.system / "probe").write_text(PROBE)
        (self.system / "probe").chmod(0o755)
        (self.system / "probe.version").write_text(system.System.read(self.system).version)
        (self.system / "model.py").write_text(MODEL)
        machines = {}
        for name in ("macos", "darling"):
            place = self.folder / name
            place.write_text(f'#!/bin/bash\nWAY=${{2:-${{{name.upper()}_WAY:-right}}}} bash "$1/go.sh"\n')
            place.chmod(0o755)
            machines[name] = str(place)
        (self.folder / "machines.json").write_text(json.dumps(machines))
        self.enterContext(mock.patch.object(system, "MACHINES", self.folder / "machines.json"))

    def run_it(self, *words):
        import argparse
        parser = argparse.ArgumentParser()
        system.arguments(parser)
        with redirect_stdout(io.StringIO()) as out:
            code = system.cmd(parser.parse_args([words[0], str(self.system), *words[1:]]))
        return code, out.getvalue()

    def test_record_prove_and_check(self):
        self.assertEqual(self.run_it("record")[0], 0)
        self.assertEqual(self.run_it("rules"), (0, next(iter([self.run_it("rules")[1]]))))
        self.assertIn("60 of 60", self.run_it("rules")[1])
        self.assertEqual(self.run_it("check")[0], 0)

    def test_the_first_difference_is_named_and_later_ones_are_not(self):
        self.run_it("record")
        code, said = self.run_it("check", "--layer", "wrong")
        self.assertEqual(code, 2)
        self.assertIn("push: told and held and count", said)
        self.assertNotIn("pop:", said)

    def test_a_crash_fails_and_costs_only_its_own_sequence(self):
        self.run_it("record")
        code, said = self.run_it("check", "--layer", "crash")
        self.assertEqual(code, 1)
        account = system.compare(system.stored(next((self.system / "macos").iterdir())), system.ask(system.System.read(self.system), "darling", 1, 60, 10, "crash"), ["told"])
        self.assertTrue(account.crashes)
        self.assertTrue(account.exact)

    def test_what_got_lost_is_named(self):
        self.run_it("record")
        code, said = self.run_it("check", "--layer", "wrong", "--before", "right")
        self.assertEqual(code, 1)
        self.assertIn("no longer are", said)

    def test_a_probe_that_leaks_between_sequences_is_refused(self):
        with mock.patch.dict(os.environ, {"MACOS_WAY": "leak"}):
            code, said = self.run_it("record")
        self.assertEqual(code, 2)
        self.assertIn("depends on those before it", said)
        self.assertEqual(list((self.system / "macos").iterdir()), [])

    def test_sequences_in_which_macos_is_unsteady_are_left_out(self):
        with mock.patch.dict(os.environ, {"MACOS_WAY": "clock"}), mock.patch.object(system, "UNSTEADY", 0.2):
            code, said = self.run_it("record")
        self.assertEqual(code, 0)
        self.assertEqual(len(system.read(system.stored(next((self.system / "macos").iterdir())))), 60 - 7)

    def test_a_recording_from_another_probe_is_not_used(self):
        self.run_it("record")
        (self.system / "probe.m").write_text("// changed")
        with self.assertRaisesRegex(ValueError, "nothing is recorded"):
            self.run_it("rules")

    def test_no_answer_is_no_result(self):
        self.run_it("record")
        (self.folder / "darling").write_text("#!/bin/bash\n")
        with self.assertRaisesRegex(ValueError, "answered nothing"):
            self.run_it("check")

    def test_planted_mistakes_are_noticed_and_blind_spots_named(self):
        self.run_it("record")
        cases = list(system.read(system.stored(next((self.system / "macos").iterdir()))).values())
        self.assertTrue(all(caught for _, _, caught in system.blind(MODEL, cases)))
        # Sequences that never fill the stack can't tell how much it holds.
        short = [{step: fields for step, fields in case.items() if step < 2} for case in cases]
        missed = [what for _, what, caught in system.blind(MODEL, short) if not caught]
        self.assertTrue(any("4 for 3" in what for what in missed), missed)

    def test_an_endless_mistake_ends(self):
        source = MODEL.replace("return [told", "n = 3\n        while n > 0:\n            n = n - 1\n        return [told")
        ast.parse(source)
        self.run_it("record")
        cases = list(system.read(system.stored(next((self.system / "macos").iterdir()))).values())[:3]
        self.assertTrue(system.blind(source, cases))


def state(text, title="Note", sel="{0, 0}"):
    view = {"k": "NSTextView", "text": text, "length": len(text), "sel": sel, "undo": [False, "", False], "seen": True, "whole": 1}
    return {"active": True, "modal": False, "windows": [{"title": title, "k": "NSWindow", "key": True, "first": "NSTextView", "edited": False, "views": [view]}], "menu": []}


class TwinTest(unittest.TestCase):
    def session(self, states, files, alive=True):
        return twin.Session(states, files, [] if alive else ["launch 1"])

    def test_a_title_alone_is_a_difference_and_no_failure(self):
        account = twin.compare(self.session({"1.a": state("words")}, {}), self.session({"1.a": state("words", "Other")}, {}))
        self.assertEqual(account.failures, [])
        self.assertEqual(len(account.differences), 1)

    def test_lost_words_a_missing_file_and_a_crash_are_failures(self):
        there = self.session({"1.a": state("all the words"), "1.b": state("more")}, {"note.md": "all the words"})
        here = self.session({"1.a": state("the words")}, {"other.md": "all the words"}, alive=False)
        said = "\n".join(twin.compare(there, here).failures)
        for part in ("ended by itself", "1.b: not reached", "should read 'all the words', but reads 'the words'", "note.md is missing; its content is in other.md", "macOS doesn't leave: other.md"):
            self.assertIn(part, said)

    def test_a_lasting_difference_is_told_once(self):
        there = self.session({"1.a": state("x"), "1.b": state("x")}, {})
        here = self.session({"1.a": state("x", sel="{1, 0}"), "1.b": state("x", sel="{1, 0}")}, {})
        self.assertEqual([step for step, _, _ in twin.compare(there, here).differences], ["1.a"])

    def test_clock_times_in_names_are_no_difference(self):
        self.assertEqual(twin.plain("Versions/Trip-4f031713bbdd04de/2027-01-02T07-26-25Z.md"), twin.plain("Versions/Trip-c0271ce34d28db5c/2027-01-02T07-41-01Z.md"))


if __name__ == "__main__":
    unittest.main()
