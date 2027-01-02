import ast
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from parallax import system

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
    def step(self, did):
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
            place.write_text(f'#!/bin/bash\nexport WAY=${{2:-${{{name.upper()}_WAY:-right}}}}{chr(10) + 'echo "#library stand-in"' if name == 'darling' else ''}\nbash "$1/go.sh"\n')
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
        account = system.compare(system.Recording.unpack(next((self.system / "macos").iterdir())).text, system.ask(system.System.read(self.system), "darling", 1, 60, 10, "crash"), ["told"])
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
        self.assertEqual(len(system.read(system.Recording.unpack(next((self.system / "macos").iterdir())).text)), 60 - 7)

    def test_a_recording_from_another_probe_is_not_used(self):
        self.run_it("record")
        (self.system / "probe.m").write_text("// changed")
        with self.assertRaisesRegex(ValueError, "nothing is recorded"):
            self.run_it("rules")

    def test_a_recording_that_lacks_something_or_was_changed_is_refused(self):
        self.run_it("record")
        path = next((self.system / "macos").iterdir())
        whole = system.Recording.unpack(path)
        for what, text, unsure in (("lacks", "".join(line + "\n" for line in whole.text.splitlines() if not line.startswith("7")), []), ("another number of steps", whole.text.replace("\n9.9 ", "\n#9.9 "), []), ("holds no sequence", "#end\n", list(range(60)))):
            path.write_bytes(system.Recording(text, whole.plan, unsure).pack())
            with self.subTest(what), self.assertRaisesRegex(system.NoEvidence, what):
                self.run_it("check")
        import gzip
        path.write_bytes(gzip.compress(gzip.decompress(whole.pack()).replace(b"| n3", b"| n2", 1)))
        with self.assertRaisesRegex(system.NoEvidence, "was changed"):
            self.run_it("check")

    def test_a_planned_recording_that_is_missing_is_refused(self):
        self.run_it("record")
        (self.system / "system.json").write_text(json.dumps({"fields": ["told"], "seeds": [[1, 60, 10], [2, 60, 10]]}))
        with self.assertRaisesRegex(system.NoEvidence, "nothing is recorded"):
            self.run_it("check")

    def test_what_is_kept_can_be_counted_again(self):
        self.run_it("record")
        kept = self.folder / "kept"
        said = self.run_it("check", "--layer", "wrong", "--keep", str(kept))[1]
        import argparse
        parser = argparse.ArgumentParser()
        system.arguments(parser)
        with redirect_stdout(io.StringIO()) as out:
            code = system.cmd(parser.parse_args(["recount", str(self.system), *map(str, [next(kept.glob("*.macos.*")), *sorted(kept.glob("*.here.*"))])]))
        self.assertEqual(code, 2)
        self.assertIn(out.getvalue().splitlines()[0], said)
        # What Darling answered is no reference, whatever the order in which the files are given.
        with self.assertRaisesRegex(system.NoEvidence, "another order"):
            system.cmd(parser.parse_args(["recount", str(self.system), *map(str, [*sorted(kept.glob("*.here.*")), next(kept.glob("*.macos.*"))])]))

    def test_no_answer_is_no_result(self):
        self.run_it("record")
        (self.folder / "darling").write_text("#!/bin/bash\n")
        with self.assertRaisesRegex(ValueError, "answered nothing"):
            self.run_it("check")

    def test_planted_mistakes_are_noticed_and_blind_spots_named(self):
        self.run_it("record")
        cases = list(system.read(system.Recording.unpack(next((self.system / "macos").iterdir())).text).values())
        self.assertTrue(all(caught for _, _, caught in system.blind(MODEL, cases)))
        # Sequences that never fill the stack can't tell how much it holds.
        short = [{step: fields for step, fields in case.items() if step < 2} for case in cases]
        missed = [what for _, what, caught in system.blind(MODEL, short) if not caught]
        self.assertTrue(any("4 for 3" in what for what in missed), missed)

    def test_an_endless_mistake_ends(self):
        source = MODEL.replace("return [told", "n = 3\n        while n > 0:\n            n = n - 1\n        return [told")
        ast.parse(source)
        self.run_it("record")
        cases = list(system.read(system.Recording.unpack(next((self.system / "macos").iterdir())).text).values())[:3]
        self.assertTrue(system.blind(source, cases))


if __name__ == "__main__":
    unittest.main()
