#!/usr/bin/env python3
"""make_patches.py TREE: writes patches/NN-cause.patch from what TREE (the packed tree of ../bare, its first commit) has changed up to the tag "checked", and wip/NN-cause.patch from what was changed after that tag; one for
each cause, each with its head. Checks that patches/ in order give the tag, and wip/ after them the tree as it stands."""
import subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; tree = Path(sys.argv[1]).resolve(); X = "src/external/"; A = X + "cocotron/AppKit/"
CAUSES = {
    "01-color-from-cmyk": ([A + "NSColor.subproj/NSColor_CGColor.m"], """A color of inks could be turned into calibrated RGB and gray only; into every other space it was nil, with a line in the log for each try. The color panel asked 400 times in one walk and its sliders kept
the color before. Now all four RGB and gray spaces, with the numbers that CoreGraphics draws the color with. macOS goes through its profile of a printing press (full cyan is 0 0.64 0.86): see README, "Left"."""),
    "02-font-panel-style-stays": ([A + "NSFontPanel.m"], """macOS 27.3.1 (recorded in 25 programs): the style button of the font panel keeps what was chosen, so Bold is followed by Italic and Underline. Ours went back to the empty choice whenever the font came back
from the program, which it does after each choice."""),
    "03-mutable-character-set": ([X + "corefoundation/NSCharacterSet.m"], """[[NSMutableCharacterSet alloc] init] and [NSMutableCharacterSet new] gave a set that can't be changed: every later addCharactersIn... was dropped without a word, so whoever built a set this way (a common way)
found no character in it."""),
    "04-spell-engine": ([X + "foundation/src/NSSpellEngine.m", X + "foundation/src/NSSpellDictionary.inc"], """Darling had no spell checker behind NSSpellChecker: NSSpellEngine looked for a *.spellEngine bundle that nobody ever made, so there was no language, no wrong word and no guess in any application.
Now one is always there. It reads dictionaries in Hunspell's format, the one that macOS itself takes from Library/Spelling, and those that the Linux beside it has in /usr/share/hunspell. Our own code, 700 lines, no library.
Needs 03. No new file in the build description: the dictionary is included."""),
    "05-spell-checker": ([A + "NSSpellChecker.m", A + "NSSpellCheckerTagData.m", A + "private-include/AppKit/AKSpellEngines.h"], """What NSSpellChecker makes of it, each as observed on macOS 27.3.1 (factory/objc/learned): nothing wrong is {NSNotFound, 0} and not {0, 0}, which is the first letter; the language is "en" until one is set; the
list of languages in macOS's order; -1 words in a language that isn't there; nil for guesses outside the text and for a document without ignored words. Learned words count, are kept in Library/Spelling/LocalDictionary for all
programs and can be unlearned; ignored ones count in their document; setIgnoredWords: did nothing. Completions."""),
    "06-search-field-sends-while-typing": ([A + "NSSearchField.m"], """A search field never sent its action while the user types, only on Return: every list that filters by its search field's action stood still. Documented: with each letter (sendsSearchStringImmediately) or when the
user pauses, and on Return alone with sendsWholeSearchString. Recorded on macOS 27.3.1 in the color panel: its list is filtered letter by letter. GUESS: the pause is 0.3 s."""),
}
UNCHECKED = "NOT CHECKED BY THE WHOLE TEST RUN: compiled, its own test and the tests named after its files pass; the whole of tests.py was stopped at 262 of 2,798 programs. "
WIP = {  # after all of patches/
    "07-equal-dates-and-calendars": ([X + "corefoundation/NSDateComponents.m", X + "corefoundation/CFCalendar.c"], """NSDateComponents had neither isEqual: nor hash, so no two were ever equal (tests/src/contacts_store.m, line 182: a card with a birthday didn't equal itself read again), and a copy lost the week of the month. Two
calendars were equal whatever their locale, time zone and weeks. Which part counts for what: the 40 comparisons that macOS 27.3.1 answered (factory/objc/learned, "equal")."""),
    "08-typed-word-stays": ([A + "NSSpellingPanel.m"], """In the spelling panel a word that the user typed himself stays, with its guesses, when "Find Next" finds nothing. Seen on macOS 27.3.1 in 34 programs. Ours emptied the field; 120 of the recorded steps come after it."""),
    "09-font-panel-without-a-font": ([A + "NSFontManager.m", A + "NSFontPanel.m"], """macOS 27.3.1: a new font manager has no selected font (factory/objc/learned, NSFontManager -init), and the font panel then has an empty size and says "Please select a font." (13 of 25 programs). Ours began with
the user's font. The star in the list of typefaces is a picture named "Add to Favorites", not a text that a screen reader calls "white star". Recorded font steps 285 to 317 of 354, openings 0 to 14 of 26."""),
}
git = lambda *a, **k: subprocess.run(["git", "-C", str(tree), *a], check=True, capture_output=True, text=True, **k).stdout
FIRST = git("rev-list", "--max-parents=0", "HEAD").strip()


def write(folder, causes, old, new, before=""):
    span = [old] + ([new] if new else []); changed = set(git("diff", "--name-only", *span).split()); named = {f for files, _ in causes.values() for f in files}
    assert changed == named, (changed ^ named)
    (HERE / folder).mkdir(exist_ok=True)
    for p in (HERE / folder).glob("*.patch"): p.unlink()
    for name, (files, why) in causes.items(): (HERE / folder / f"{name}.patch").write_text(before + why + "\n\n" + git("diff", *span, "--", *files))
    with tempfile.TemporaryDirectory() as d:
        for f in changed:
            Path(d, f).parent.mkdir(parents=True, exist_ok=True); r = subprocess.run(["git", "-C", str(tree), "show", f"{old}:{f}"], capture_output=True)
            if not r.returncode: Path(d, f).write_bytes(r.stdout)
        for p in sorted((HERE / folder).glob("*.patch")): subprocess.run(["git", "apply", str(p)], check=True, cwd=d, env={"GIT_DIR": "/dev/null", "PATH": "/usr/bin:/bin"})
        for f in changed: assert Path(d, f).read_text() == (git("show", f"{new}:{f}") if new else (tree / f).read_text()), f
    print(folder, len(causes), "patches; in order they give", new or "the tree as it stands")


write("patches", CAUSES, FIRST, "checked")
write("wip", WIP, "checked", None, UNCHECKED)
