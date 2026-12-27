#!/usr/bin/env python3
"""panel_table.py: writes NSSystemPanelParts.inc, from which NSSystemPanelParts.m builds the views of the system's own panels, out of panel-facts.json.

    panel_table.py [FILE]      default: generated/NSSystemPanelParts.inc beside this file
    panel_table.py measured ANSWER.macos   the same, with every place taken from the Mac's answer to ask/panel-places.m where it has one

Kinds, titles, actions, accessibility names and their order: as recorded. Sizes of the panels: as recorded, for programs built before the SDK of macOS 26 ("old") and since ("now").
Places: M = measured on macOS (the recorder's "places", taken back to the panel's own size), L = laid by hand inside the measured size, until ask/panel-places.m is answered."""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KINDS = ["Label", "Field", "Button", "Check", "PopUp", "Table", "Search", "Segments", "Well", "Custom"]
TITLE_BAR = {"old": 19, "now": 24}  # a utility panel's
OFF, SMALL, WRAPS, IMAGE, PLAIN, BOLD, CENTER, GRAY, RIGHT = (1 << i for i in range(9))

# key, kind, title, action, accessibility name, how it follows the panel's size (w h: grows, r: stays at the right, b: at the bottom), flags, place old, place now ([x, y from the top, width, height]; "M": measured)
PANELS = {
    "Spelling": {"old": (431, 242), "now": (431, 265), "facts": "spelling", "parts": [
        ("word", "Field", "", "performClick:", "", "w", 0, "M", "M"),
        ("findNext", "Button", "Find Next", "_findNext:", "", "r", SMALL, "M", "M"),
        ("guess", "Button", "Guess", "_guess:", "", "r", SMALL | OFF, "M", "M"),
        ("learn", "Button", "Learn", "_learn:", "", "r", SMALL | OFF, "M", "M"),
        ("define", "Button", "Define", "_define:", "", "r", SMALL | OFF, "M", "M"),
        ("ignore", "Button", "Ignore", "_ignore:", "", "r", SMALL | OFF, "M", "M"),
        ("change", "Button", "Change", "_correct:", "", "r", SMALL, "M", "M"),
        ("grammar", "Check", "Check grammar", "_changeGrammar:", "", "rb", SMALL | OFF, "M", "M"),
        ("guesses", "Table", "", "_chooseGuess:", "suggested corrections", "wh", 0, "M", "M"),
        ("hint", "Label", "", "", "", "w", SMALL | WRAPS | GRAY, "M", "M"),
        ("language", "PopUp", "", "_changeLanguage:", "", "wb", SMALL, "M", "M")]},
    "Substitutions": {"old": (348, 122), "now": (359, 126), "facts": "substitutions", "parts": [
        ("quotes", "Check", "Smart Quotes", "_changeSubstitutions:", "", "", SMALL, (18, 12, 134, 18), (18, 14, 134, 16)),
        ("dashes", "Check", "Smart Dashes", "_changeSubstitutions:", "", "", SMALL, (18, 34, 134, 18), (18, 36, 134, 16)),
        ("replacement", "Check", "Text Replacement", "_changeSubstitutions:", "", "", SMALL, (18, 56, 134, 18), (18, 58, 134, 16)),
        ("links", "Check", "Smart Links", "_changeSubstitutions:", "", "r", SMALL | OFF, (187, 34, 143, 18), (195, 36, 146, 16)),
        ("all", "Button", "Replace All", "checkTextInDocument:", "", "r", SMALL | OFF, (246, 84, 91, 28), (252, 91, 89, 20)),
        ("selection", "Button", "Replace in Selection", "checkTextInSelection:", "", "r", SMALL | OFF, (112, 84, 139, 28), (117, 91, 129, 20)),
        ("settings", "Button", "Text Settings…", "_openSystemPreferences:", "", "", SMALL, (11, 84, 106, 28), (18, 91, 93, 20)),
        ("double", "PopUp", "“abc”", "_changeQuotes:", "", "r", SMALL | OFF, (184, 9, 73, 22), (195, 12, 70, 20)),
        ("single", "PopUp", "‘abc’", "_changeQuotes:", "", "r", SMALL | OFF, (260, 9, 73, 22), (271, 12, 70, 20))]},
    # The pane of the colour panel that holds the opacity, below the picker, and the one with the colour itself. Measured where the panel had been made 53 wider and 60 higher.
    "Opacity": {"old": (266, 46), "now": (266, 46), "facts": "colours", "parts": [
        ("title", "Label", "Opacity", "", "", "", SMALL, (18, 1, 60, 14), (18, 1, 60, 14)),
        ("slider", "Custom", "", "_opacityChanged:", "", "w", 0, (20, 18, 166, 18), (20, 18, 166, 18)),
        ("percent", "Field", "100%", "_resetOpacity:", "", "r", SMALL | CENTER, (196, 16, 50, 22), (196, 16, 50, 22))]},
    "Swatch": {"old": (266, 42), "now": (266, 42), "facts": "colours", "parts": [
        ("well", "Well", "", "_colorWellAcceptedColor:", "", "", 0, (20, 0, 32, 28), (20, 0, 32, 28)),
        ("loupe", "Button", "", "_magnify:", "pick color", "", IMAGE | PLAIN, (20, 2, 32, 40), (20, 2, 32, 40)),
        ("swatches", "Custom", "", "", "", "w", 0, (57, 0, 189, 42), (57, 0, 189, 42))]},
    "Wheel": {"old": (266, 254), "now": (266, 254), "facts": "colours", "parts": [
        ("wheel", "Custom", "", "", "", "wh", 0, (32, 8, 202, 202), (32, 8, 202, 202)),
        ("slider", "Custom", "", "", "", "wb", 0, (20, 222, 226, 18), (20, 222, 226, 18))]},
    "Sliders": {"old": (266, 218), "now": (266, 218), "facts": "colours", "parts": [
        ("model", "PopUp", "Grayscale Slider", "", "", "w", SMALL, (16, 4, 194, 22), (18, 5, 190, 20)),
        ("profile", "PopUp", "", "", "color profile", "r", SMALL | IMAGE, (213, 4, 37, 22), (214, 5, 34, 20)),
        ("place", "Custom", "", "", "", "wh", 0, (0, 30, 266, 188), (0, 30, 266, 188))]},
    "Palettes": {"old": (266, 254), "now": (266, 254), "facts": "colours", "parts": [
        ("lists", "PopUp", "Apple", "switchList:", "", "w", SMALL, (16, 4, 194, 22), (18, 5, 190, 20)),
        ("options", "PopUp", "", "", "", "r", SMALL | IMAGE, (213, 4, 37, 22), (214, 5, 34, 20)),
        ("addRemove", "Segments", "|", "addOrRemoveColor:", "", "b", SMALL, (18, 229, 55, 20), (18, 229, 55, 20)),
        ("colors", "Table", "", "selectColor:", "", "wh", 0, (19, 33, 228, 188), (19, 33, 228, 188)),
        ("filter", "Search", "", "filterChanged:", "Search", "wb", SMALL, (80, 229, 168, 20), (80, 229, 168, 20))]},
    "Images": {"old": (266, 206), "now": (266, 206), "facts": "colours", "parts": [
        ("palettes", "PopUp", "Spectrum", "", "", "w", SMALL, (16, 180, 150, 22), (18, 181, 148, 20)),
        ("options", "PopUp", "Palette", "", "", "r", SMALL, (168, 180, 82, 22), (170, 181, 78, 20)),
        ("image", "Custom", "", "", "", "wh", 0, (18, 6, 230, 166), (18, 6, 230, 166))]},
    "Pencils": {"old": (266, 256), "now": (266, 256), "facts": "colours", "parts": [
        ("pencils", "Custom", "", "", "", "wh", 0, (11, 16, 243, 236), (11, 16, 243, 236)),
        ("name", "Label", "", "", "", "w", SMALL | CENTER, (11, 0, 243, 14), (11, 0, 243, 14))]},
    "Rename": {"old": (248, 119), "now": (248, 123), "facts": "colours", "parts": [
        ("cancel", "Button", "Cancel", "endSheetReturningTag:", "", "", 0, (68, 79, 82, 32), (76, 83, 74, 24)),
        ("rename", "Button", "Rename", "endSheetReturningTag:", "", "", 0, (150, 79, 84, 32), (156, 83, 76, 24)),
        ("title", "Label", "New name for color palette:", "", "", "w", 0, (18, 18, 212, 17), (16, 18, 216, 17)),
        ("name", "Field", "", "performClick:", "", "w", 0, (20, 45, 208, 22), (16, 45, 216, 24))]},
    "Fonts": {"old": (470, 270), "now": (470, 270), "facts": "fonts", "parts": [
        ("collection", "PopUp", "", "_onCollectionsButtonChange:", "", "", 0, (12, 10, 212, 25), (12, 11, 212, 24)),
        ("size", "Field", "", "", "", "r", 0, (392, 11, 48, 22), (392, 11, 48, 24)),
        ("sizes", "Custom", "", "", "", "r", 0, (442, 12, 16, 20), (442, 13, 16, 20)),
        ("style", "PopUp", "", "onSelectionChange:", "", "r", 0, (240, 10, 140, 25), (240, 11, 140, 24)),
        ("faces", "Table", "", "updateSelectedFontName", "", "rh", 0, (240, 44, 218, 214), (240, 44, 218, 214)),
        ("none", "Label", "Please select a font.", "", "", "rh", SMALL | CENTER | GRAY, (250, 140, 198, 14), (250, 140, 198, 14)),
        ("families", "Table", "", "updateSelectedFamilyName", "", "wh", 0, (12, 44, 220, 214), (12, 44, 220, 214))]},
    "About": {"old": (284, 138), "now": (284, 138), "facts": "about", "parts": [
        ("icon", "Custom", "", "", "application icon", "", 0, (110, 8, 64, 64), (110, 8, 64, 64)),
        ("name", "Label", "", "", "", "", BOLD | CENTER, (16, 82, 252, 17), (16, 82, 252, 17)),
        ("version", "Label", "", "", "", "", SMALL | CENTER, (16, 104, 252, 14), (16, 104, 252, 14)),
        ("credits", "Custom", "", "", "", "", 0, (16, 124, 252, 0), (16, 124, 252, 0)),
        ("copyright", "Label", "", "", "", "", SMALL | CENTER | WRAPS, (16, 124, 252, 0), (16, 124, 252, 0)),
        ("note", "Label", "", "", "", "", SMALL | CENTER, (16, 118, 252, 0), (16, 118, 252, 0))]},  # an empty text that stands last in every one of the 192
}
# What stands in the menus. A name in brackets was not recorded: the recorder tries the first three choices only, and these follow them.
MENUS = {
    "DoubleQuotes": ["“abc”", "„abc“", "„abc”", "”abc”", "(«abc»)", "(»abc«)", "(「abc」)"],
    "SingleQuotes": ["‘abc’", "‚abc‘", "‚abc’", "’abc’", "(‹abc›)", "(›abc‹)", "(『abc』)"],
    "SliderModels": ["Grayscale Slider", "RGB Sliders", "CMYK Sliders", "HSB Sliders"],
    "PaletteOptions": ["", "New", "Open…", "Rename…", "Remove"],
    "FontCollections": ["(Collections)", "All Fonts", "English", "Favorites"],  # their numbers were recorded: 1, 2, 3
    "FontStyles": [" ", "Bold", "Italic", "-", "Underline"],  # 0, 1, 2, 4
    "ImageOptions": ["Palette", "New from File...", "Rename...", "Remove"],
}
# The sliders of each model: its texts and what its fields say
SLIDERS = {"Gray": [("Brightness", "%")], "RGB": [("Red", ""), ("Green", ""), ("Blue", ""), ("Hex Color #", "x")], "CMYK": [("Cyan", "%"), ("Magenta", "%"), ("Yellow", "%"), ("Black", "%")], "HSB": [("Hue", "°"), ("Saturation", "%"), ("Brightness", "%")]}
# The palettes. Their names, their order in the menu and their lengths (216, 48 and 51 rows) were recorded; so were the rows for five colours: Licorice 0, Snow 11, Ocean 19, Cantaloupe 37, and
# in the web safe list the greys first (white 0, black 5). The crayons' values are the ones that Apple's pencils are known for. The order of the other web safe colours, and which 51
# colours the third list holds, are open questions of ask/panel-places.m; here it holds the colours that NSColor documents.
CRAYONS = """Licorice 000000 Lead 212121 Tungsten 424242 Iron 5E5E5E Steel 797979 Tin 919191 Nickel 929292 Aluminum A9A9A9 Magnesium C0C0C0 Silver D6D6D6 Mercury EBEBEB Snow FFFFFF
Cayenne 941100 Mocha 945200 Asparagus 929000 Fern 4F8F00 Clover 008F00 Moss 009051 Teal 009193 Ocean 005493 Midnight 011993 Eggplant 531B93 Plum 942193 Maroon 941751
Maraschino FF2600 Tangerine FF9300 Lemon FFFB00 Lime 8EFA00 Spring 00F900 Sea_Foam 00FA92 Turquoise 00FDFF Aqua 0096FF Blueberry 0433FF Grape 9437FF Magenta FF40FF Strawberry FF2F92
Salmon FF7E79 Cantaloupe FFD479 Banana FFFC79 Honeydew D4FB79 Flora 73FA79 Spindrift 73FCD6 Ice 73FDFF Sky 76D6FF Orchid 7A81FF Lavender D783FF Bubblegum FF85FF Carnation FF8AD8""".split()
DEVELOPER = """label secondaryLabel tertiaryLabel quaternaryLabel quinaryLabel link placeholderText windowFrameText selectedMenuItemText alternateSelectedControlText headerText separator grid
windowBackground underPageBackground controlBackground selectedContentBackground unemphasizedSelectedContentBackground findHighlight text textBackground textInsertionPoint selectedText
selectedTextBackground unemphasizedSelectedTextBackground unemphasizedSelectedText keyboardFocusIndicator control controlText selectedControl selectedControlText disabledControlText
controlAccent highlight shadow systemRed systemGreen systemBlue systemOrange systemYellow systemBrown systemPink systemPurple systemGray systemTeal systemIndigo systemMint systemCyan""".split()
plain = lambda s: s[1:-1] if s.startswith("(") else s


def titled(holds):
    """"button 'Learn' off" -> ("button", "Learn", True)"""
    m = re.fullmatch(r"(\w+) '(.*)'( off)?", holds, re.S)
    return m[1], m[2], bool(m[3])


def measured(panel, look, part, facts):
    """The place of a part in the panel's own size, from one that was seen after the panel had grown"""
    kind = {"Label": "text", "Field": "field", "Button": "button", "Check": "button", "Table": "table", "PopUp": "choice"}[part[1]]
    for seen in facts[panel["facts"]]["places"]:
        w, h = panel[look]; grown = (seen["now"][0] - w, seen["now"][1] - h)
        if (seen["now"][1] > 290) != (look == "now"): continue  # 279 or 305 high
        if look == "old": grown = (grown[0], grown[1] - 1)  # this program's panel is 243 high
        for holds, (x, y, ww, hh) in seen["of"]:
            k, text, _ = titled(holds)
            if k != kind or not (text == part[2] or text == part[4] and text or kind in ("field", "choice") or (kind == "text" and text == "")): continue
            follows = part[5]; y -= TITLE_BAR[look]
            if kind == "table": x, y, ww, hh = x - 1, y - 1, ww + 2, hh + 2  # what is seen of the table, inside its frame
            return (x - grown[0] * ("r" in follows), y - grown[1] * ("b" in follows), ww - grown[0] * ("w" in follows), hh - grown[1] * ("h" in follows))
    raise SystemExit(f"no place for {part[0]}")


def places(facts, answer=None):
    """{panel: [part with both places as numbers, and the letter of where each comes from]}"""
    out = {}
    for name, panel in PANELS.items():
        out[name] = []
        for part in panel["parts"]:
            got = []
            for look, place in zip(("old", "now"), part[7:9]):
                told = (answer or {}).get((look, name, part[0]))
                got.append((told, "A") if told else (measured(panel, look, part, facts), "M") if place == "M" else (place, "L"))
            out[name].append((*part[:7], *got))
    return out


def answers(path):
    """The lines of ask/panel-places.macos: LOOK PANEL KEY x y width height"""
    return {tuple(l.split()[:3]): tuple(float(v) for v in l.split()[3:7]) for l in Path(path).read_text().splitlines() if re.match(r"(old|now) \w+ \w+( -?[\d.]+){4}$", l)}


def mask(follows):
    return (2 if "w" in follows else 1 if "r" in follows else 4) | (16 if "h" in follows else 32 if "b" in follows else 8)


def c(text): return '"' + "".join(ch if ord(ch) < 128 and ch not in '"\\' else "".join(f"\\{b:03o}" for b in ch.encode()) for ch in text) + '"'


def write(facts, answer=None):
    number = lambda v: f"{v:g}"
    out = ["// Written by panel_table.py from panel-facts.json: what macOS 27.3 showed in its own panels in 192 (About), 34, 26 and 7 applications. Not to be changed by hand.",
           "// {key, kind, title, action, accessibility name, autoresizing, flags, {x, y from the top, width, height} for programs built before the SDK of macOS 26, and since}", ""]
    for name, parts in places(facts, answer).items():
        out.append(f"static const NSSystemPanelPart NS{name}Parts[] = {{")
        for key, kind, title, action, label, follows, flags, (old, a), (now, b) in parts:
            out.append(f"    {{{c(key)}, NSSystemPanel{kind}{"View" * (kind == "Table")}, {c(title)}, {c(action)}, {c(label)}, {mask(follows)}, {flags}, {{{', '.join(map(number, old))}}}, {{{', '.join(map(number, now))}}}}}, // {a}{b}")
        old, now = PANELS[name]["old"], PANELS[name]["now"]
        out += ["    {NULL}", "};", f"static const NSSystemPanelTable NS{name}Table = {{NS{name}Parts, {{{old[0]}, {old[1]}}}, {{{now[0]}, {now[1]}}}}};", ""]
    for name, items in MENUS.items(): out += [f"static const char *const NS{name}[] = {{" + ", ".join(c(plain(i)) for i in items) + ", NULL};"]
    out += [""] + [f"static const char *const NS{name}Sliders[][2] = {{" + ", ".join(f"{{{c(a)}, {c(b)}}}" for a, b in rows) + ", {NULL}};" for name, rows in SLIDERS.items()]
    out += ["", "// Before this header is included for them, NS_SYSTEM_PALETTES asks for the colours of the lists.", "#ifdef NS_SYSTEM_PALETTES", "static const struct {", "    const char *name;", "    unsigned value;", "} NSCrayonColors[] = {"]
    out += ["    " + " ".join(f"{{{c(n.replace('_', ' '))}, 0x{v}}}," for n, v in zip(CRAYONS[i:i + 12:2], CRAYONS[i + 1:i + 12:2])) for i in range(0, len(CRAYONS), 12)] + ["    {NULL}", "};"]
    out += ["static const char *const NSDeveloperColors[] = {"] + ["    " + " ".join(c(n + "Color") + "," for n in DEVELOPER[i:i + 4]) for i in range(0, len(DEVELOPER), 4)] + ["    NULL};", "#endif"]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    facts = json.loads((HERE / "panel-facts.json").read_text()); answer = None; args = sys.argv[1:]
    if args[:1] == ["measured"]: answer = answers(args[1]); args = args[2:]
    to = Path(args[0]) if args else HERE / "generated/NSSystemPanelParts.inc"; to.parent.mkdir(exist_ok=True)
    to.write_text(write(facts, answer)); print(to.name, sum(len(p["parts"]) for p in PANELS.values()), "parts")
