import tempfile
import unittest
from pathlib import Path

from parallax import macho
from tests import build


def read(data):
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder, "x")
        file.write_bytes(data)
        return macho.read(file)


class MachO(unittest.TestCase):
    def test_imports_name_their_library(self):
        for chained in (False, True):
            with self.subTest(chained=chained):
                data = build.thin(["/a", "/b"], [("_one", 1, False), ("_two", 2, True)], chained=chained)
                image = read(data)["x86_64"]
                self.assertEqual(image.imports, [macho.Import("_one", "/a"), macho.Import("_two", "/b", weak=True)])

    def test_special_ordinals_belong_to_no_library(self):
        for ordinal in (0, 0xFE, 0xFF):
            self.assertIsNone(read(build.thin(["/a"], [("_one", ordinal, False)]))["x86_64"].imports[0].library)

    def test_exports_and_names_of_libraries(self):
        image = read(build.thin(install_name="/me", exports=["_one", "_other"], reexports=["/c"], weak_libraries=["/w"]))["x86_64"]
        self.assertEqual((image.install_name, image.exports), ("/me", {"_one", "_other"}))
        self.assertEqual((image.libraries, image.reexports, image.optional), (["/w", "/c"], ["/c"], {"/w"}))

    def test_fat_files_have_an_image_for_each_architecture(self):
        images = read(build.fat((0x01000007, build.thin(exports=["_x"])), (0x0100000C, build.thin(exports=["_y"], cpu=0x0100000C))))
        self.assertEqual({arch: image.exports for arch, image in images.items()}, {"x86_64": {"_x"}, "arm64": {"_y"}})

    def test_a_powerpc_slice_does_not_hide_the_others(self):
        old = b"\xfe\xed\xfa\xce" + b"\0" * 60  # big-endian, as Darling's libraries for PowerPC programs
        images = read(build.fat((0x00000012, old), (0x01000007, build.thin(exports=["_x"]))))
        self.assertEqual({arch: image.exports for arch, image in images.items()}, {"x86_64": {"_x"}})

    def test_damaged_files_are_refused(self):
        whole = build.thin(["/a"], [("_one", 1, False)], exports=["_x"])
        for data in (b"", b"\xcf\xfa\xed\xfe", whole[:40], whole[:-20], b"MZ" + whole):
            with self.subTest(length=len(data)), self.assertRaises(macho.NotMachO):
                read(data)

    def test_a_java_class_is_no_fat_file(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, "A.class")
            file.write_bytes(b"\xca\xfe\xba\xbe\x00\x00\x00\x41" + b"\0" * 40)
            self.assertFalse(macho.is_macho(file))


if __name__ == "__main__":
    unittest.main()
