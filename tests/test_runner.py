import contextlib
import io
import plistlib
import sys
import tempfile
import unittest
from pathlib import Path

from parallax import causes, runner, runs
from parallax.__main__ import main
from parallax.runner import Layer


class Runner(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.app = Path(self.folder.name, "Test.app")
        (self.app / "Contents/MacOS").mkdir(parents=True)
        (self.app / "Contents/Info.plist").write_bytes(plistlib.dumps({"CFBundleExecutable": "program"}))

    def run_it(self, source, seconds=5):
        """The stand-in for an application is a Python program, the stand-in for the compatibility layer is Python."""
        (self.app / "Contents/MacOS/program").write_text(source)
        return runner.run(self.app, "test", Layer(f"{sys.executable} {{executable}}"), seconds)

    def test_an_application_that_goes_on(self):
        self.assertTrue(self.run_it("import time; time.sleep(60)", 1).facts["goes on or ends by itself without an error"])

    def test_a_crash_with_its_cause(self):
        result = self.run_it("import os; print('dyld: Symbol not found: _foo', flush=True); os.abort()")
        self.assertEqual(result.causes, ["ended by signal 6", "missing symbol: _foo"])
        self.assertFalse(result.facts["goes on or ends by itself without an error"])

    def test_a_launcher_that_is_missing_measures_nothing(self):
        (self.app / "Contents/MacOS/program").touch()
        result = runner.run(self.app, "test", Layer("/no/such/launcher {executable}"))
        self.assertIn("can't be started", result.trouble)
        self.assertEqual(result.facts, {})

    def test_run_then_compare(self):
        record = {}
        for version, source in (("old", "raise SystemExit(0)"), ("new", "raise SystemExit(1)")):
            (self.app / "Contents/MacOS/program").write_text(source)
            record[version] = str(Path(self.folder.name, version))
            command = ["run", str(self.app), "--record", record[version], "--version", version, "--times", "8", "--seconds", "5", "--no-explore"]
            with contextlib.redirect_stdout(io.StringIO()):
                main([*command, "--layer", f"{sys.executable} {{executable}}"])
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["compare", record["old"], record["new"]]), 1)
            self.assertEqual(main(["compare", record["old"], record["old"]]), 0)
        self.assertIn("harmful", out.getvalue())

    def test_a_layer_that_doesnt_start_isnt_the_applications_fault(self):
        (self.app / "Contents/MacOS/program").touch()
        layer = Path(self.app).parent / "darling"
        layer.write_text("#!/bin/sh\necho no prefix >&2\nexit 1\n")
        layer.chmod(0o755)
        result = runner.run(self.app, "test", Layer.darling(str(layer)), 5)
        self.assertEqual(result.trouble, "the layer itself doesn't start: no prefix")
        layer.write_text("#!/bin/sh\n[ $2 = /usr/bin/true ]\n")
        self.assertIsNone(runner.run(self.app, "test", Layer.darling(str(layer)), 5).trouble)

    def test_the_time_of_a_message_isnt_part_of_its_cause(self):
        lines = [f"2026-12-26 20:29:{second}.455 My App[{process}:0] -[NSTextView copyRuler:] unimplemented" for second, process in ((16, 888), (31, 1024))]
        self.assertEqual([causes.from_log(line) for line in lines], [["not implemented: -[NSTextView copyRuler:] unimplemented"]] * 2)

    def test_causes_are_the_same_in_every_run(self):
        text = "-[Foo bar]: unrecognized selector sent to instance {}\n"
        self.assertEqual(causes.from_log(text.format("0x7f1234")), causes.from_log(text.format("0x600000")))
        self.assertEqual(causes.plain("at 0x1f in 550e8400-e29b-41d4-a716-446655440000 of 123456"), "at N in N of N")

    def test_words_are_not_taken_for_addresses(self):
        self.assertEqual(causes.plain("effaced facade deadbeef defaced"), "effaced facade deadbeef defaced")

    def test_records_are_checked(self):
        file = Path(self.folder.name, "bad")
        file.write_text('{"app": "a", "version": "b", "facts": {"x": "yes"}}\n')
        with self.assertRaisesRegex(ValueError, "bad:1"):
            runs.load(file)


class FolderTest(unittest.TestCase):
    def test_the_folder_of_a_run_isnt_part_of_what_it_showed(self):
        """The explorer writes # for digits, so the name in its answers isn't the name on the disk."""
        import tempfile

        from parallax.runner import _ANY

        for name in ("parallax-j#jms#v_", "parallax-abc12xyz"):
            self.assertEqual(_ANY.sub("/parallax", f"shows field: /Volumes/SystemRoot{tempfile.gettempdir()}/{name}/run/home/a.pdf"), "shows field: /Volumes/SystemRoot/parallax/run/home/a.pdf")


if __name__ == "__main__":
    unittest.main()
