import re
import runpy
import unittest
from pathlib import Path

TOP = Path(__file__).resolve().parent.parent
index = runpy.run_path(str(TOP / "research/index.py"))


class Research(unittest.TestCase):
    def test_every_folder_is_whole(self):
        self.assertEqual({folder.name: index["problems"](folder) for folder in index["folders"]() if index["problems"](folder)}, {})

    def test_the_documents_name_the_right_number(self):
        for name in ("README.md", "STATUS.md", "lab/README.md"):
            self.assertIn(str(len(index["folders"]())), re.findall(r"\b(\d+) (?:small repairs|patches for Darling)", (TOP / name).read_text()), name)


if __name__ == "__main__":
    unittest.main()
