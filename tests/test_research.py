import re
import runpy
import unittest
from pathlib import Path

from parallax import find

TOP = Path(__file__).resolve().parent.parent
index = runpy.run_path(str(TOP / "research/index.py"))


class Research(unittest.TestCase):
    def test_every_folder_is_whole(self):
        self.assertEqual({folder.name: index["problems"](folder) for folder in index["folders"]() if index["problems"](folder)}, {})

    def test_the_documents_name_the_right_number(self):
        for name in ("README.md", "STATUS.md", "lab/README.md"):
            self.assertIn(str(len(index["folders"]())), re.findall(r"\b(\d+) (?:small repairs|patches for Darling)", (TOP / name).read_text()), name)

    def test_the_front_page_counts_right(self):
        text = (TOP / "README.md").read_text()
        repairs = [index["about"](folder) for folder in index["folders"]()]
        agreed = sum(one["result"].startswith("proven") and one["macos"] == "passes" for one in repairs)
        cases = list((TOP / "research/differences/tests").glob("*.json"))
        self.assertEqual(set(re.findall(r"(\d+) (?:small )?repairs", text)), {str(len(repairs))})
        self.assertEqual(set(re.findall(r"(\d+) tests", text)), {str(len(cases))})
        self.assertIn(f"{agreed} pass their own test, and macOS passes it too", text)

    def test_the_found_differences_are_whole(self):
        folder = TOP / "research/differences"
        text = (folder / "README.md").read_text()
        cases = sorted((folder / "tests").glob("*.json"))
        self.assertEqual(len(list((folder / "tests").iterdir())), 3 * len(cases))
        self.assertIn(f"# {len(cases)} methods", text)
        for path in cases:
            case = find.load(path)
            self.assertTrue(path.with_suffix(".m").is_file() and path.with_suffix(".sealed.m").is_file(), path.name)
            self.assertEqual((case.checked["result"], case.checked["machine"]), ("passes", "arm64 x86_64"), path.name)
            self.assertNotIn(0, case.darling["ends"], path.name)
            self.assertIn(f"[`{case.method}`](tests/{case.name}.m)", text)


if __name__ == "__main__":
    unittest.main()
