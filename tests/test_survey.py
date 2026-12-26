import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from parallax import survey
from parallax.__main__ import main
from tests import build

LIB = "/usr/lib/libthing.dylib"


class Survey(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root, self.app = Path(self.folder.name, "root"), Path(self.folder.name, "Test.app/Contents/MacOS/Test")
        self.put(self.root / "usr/lib/libthing.1.dylib", build.thin(install_name="/usr/lib/libthing.1.dylib", exports=["_direct"], reexports=["/usr/lib/libinner.dylib"]))
        (self.root / "usr/lib/libthing.dylib").symlink_to("libthing.1.dylib")
        self.put(self.root / "usr/lib/libinner.dylib", build.thin(install_name="/usr/lib/libinner.dylib", exports=["_inner"]))
        self.put(self.root / "usr/lib/libother.dylib", build.thin(install_name="/usr/lib/libother.dylib", exports=["_moved"]))

    def put(self, file, data):
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)

    def gaps(self, *roots, **parts):
        self.put(self.app, build.thin(**parts))
        found = survey.gaps(self.app.parents[2], survey.System.read(roots or [self.root], "x86_64"), "x86_64")
        return {(gap.kind, gap.name, gap.weak, gap.hint) for gap in found}

    def test_what_is_there_is_no_gap(self):
        self.assertEqual(self.gaps(libraries=[LIB], imports=[("_direct", 1, False), ("_inner", 1, False)]), set())

    def test_missing_moved_and_optional(self):
        found = self.gaps(libraries=[LIB], imports=[("_gone", 1, False), ("_moved", 1, False), ("_nice", 1, True)])
        self.assertEqual(found, {("symbol", "_gone", False, ""), ("elsewhere", "_moved", False, "/usr/lib/libother.dylib"), ("symbol", "_nice", True, "")})

    def test_a_missing_library_is_one_gap_and_not_one_for_each_symbol(self):
        found = self.gaps(libraries=["/usr/lib/no.dylib"], weak_libraries=["/usr/lib/maybe.dylib"], imports=[("_a", 1, False), ("_b", 1, False)])
        self.assertEqual(found, {("library", "/usr/lib/no.dylib", False, ""), ("library", "/usr/lib/maybe.dylib", True, "")})

    def test_what_the_application_brings_along_is_its_own_affair(self):
        self.assertEqual(self.gaps(libraries=["@rpath/Own.framework/Own"], imports=[("_own", 1, False)]), set())

    def test_layers(self):
        upper = Path(self.folder.name, "upper")
        self.put(upper / "usr/lib/libthing.1.dylib", build.thin(install_name="/usr/lib/libthing.1.dylib", exports=["_direct", "_new"]))
        self.assertEqual(self.gaps(upper, self.root, libraries=[LIB], imports=[("_new", 1, False)]), set())

    def test_shared_gaps_come_first(self):
        shared, own = survey.Gap("symbol", "_b", LIB), survey.Gap("symbol", "_a", LIB)
        self.assertEqual(survey.rank({"x": {shared, own}, "y": {shared}}), [(shared, ["x", "y"]), (own, ["x"])])

    def test_the_command(self):
        self.put(self.app, build.thin(libraries=[LIB], imports=[("_gone", 1, False)]))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["survey", "--system", str(self.root), str(self.app.parents[2])]), 0)
        self.assertIn("_gone", out.getvalue())

    def test_an_empty_system_is_an_error_and_not_a_long_list(self):
        with tempfile.TemporaryDirectory() as empty, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["survey", "--system", empty, str(self.app)]), 3)


if __name__ == "__main__":
    unittest.main()
