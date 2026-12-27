#!/usr/bin/env python3
"""gallery.py VERSION [PIECE...]: what SwiftUI draws in one version of Darling, piece by piece (compat/looks/looks.swift), without a Mac: LAB/scratch/gallery/VERSION/PAGE-PIECE.png, sizes.tsv and one sheet per page (sheet-PAGE.png)
                                  as the real screen shows it; PRINT=1: as the program itself can draw it into a picture (printing, copying), which is another way through Darling
gallery.py differ OLD NEW         which pieces are drawn otherwise or have another size: a change of SwiftUI is seen piece by piece, wanted or not"""
import base64, os, re, subprocess, sys
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab")); DEV = Path(__file__).resolve().parents[2]; OUT = LAB / "scratch/gallery"

SCREEN = r'''        RunLoop.main.run(until: Date(timeIntervalSinceNow: 0.3))
        if let ask = openCommand(ProcessInfo.processInfo.environment["PIXEL_GRAB"]! + " --picture " + window.title + " 2>&1", "r") {
            var said = "", part = [CChar](repeating: 0, count: 65536)
            while fgets(&part, 65536, ask) != nil { said += String(cString: part) }
            closeCommand(ask); var rest = Substring(said.trimmingCharacters(in: .whitespacesAndNewlines))
            if !rest.hasPrefix("iVBOR") { print("NO PICTURE", window.title, said.count, rest.suffix(300)); rest = "" }
            while !rest.isEmpty { drawn.append("PIECE \(page)-\(piece.id) " + rest.prefix(20000)); rest = rest.dropFirst(20000) }
        }
'''


def draw(version, only=()):
    source = (DEV / "compat/looks/looks.swift").read_text(); say = '        if let png = rep.representation(using: .png, properties: [:]) { var rest = Substring(png.base64EncodedString()); while !rest.isEmpty { drawn.append("PIECE \\(page)-\\(piece.id) " + rest.prefix(20000)); rest = rest.dropFirst(20000) } }\n'
    at = "        window.orderOut(nil)\n"; assert source.count(at) == 1; source = source.replace(at, say + at)
    start = 'if words.first == "save", words.count > 1 { save(words[words.startIndex + 1]); exit(0) }'; assert source.count(start) == 1; source = source.replace(start, 'save(NSTemporaryDirectory() + "looks"); exit(3)')
    if not os.environ.get("PRINT"):  # the program asks the lab for a photograph of its window (suite/pixelgrab.py)
        start = "        guard let rep = "; i, j = source.index(start), source.index("        window.orderOut(nil)\n")
        source = source[:i] + SCREEN + source[j:]; source = source.replace("window.makeKeyAndOrderFront(nil)\n", 'window.title = "looks-\\(page)-\\(piece.id)"; window.makeKeyAndOrderFront(nil)\n', 1)
    source = source.replace("struct Piece:", '@_silgen_name("popen") func openCommand(_ command: UnsafePointer<CChar>, _ mode: UnsafePointer<CChar>) -> UnsafeMutablePointer<FILE>?\n@_silgen_name("pclose") @discardableResult func closeCommand(_ stream: UnsafeMutablePointer<FILE>) -> Int32\n\nstruct Piece:', 1)
    source = source.replace("@MainActor func save(", "@MainActor var drawn: [String] = []\n@MainActor func save(", 1); end = "    print(sizes)\n"; assert source.count(end) == 1
    source = source.replace(end, end + '    fflush(stdout); fflush(stderr); for line in drawn { print(line) }; fflush(stdout)\n')  # at the end, so that no message falls into them
    if only:
        source = source.replace("for piece in pieces {", f"for piece in pieces where {sorted(only)!r}.contains(piece.id) {{".replace("'", '"'), 1)
    work = LAB / "scratch/quick"; work.mkdir(exist_ok=True); work.chmod(0o755); f = work / f"looks-{version}.swift"; f.write_text(source); f.chmod(0o644)
    parts = next(p for p in (LAB / "loop/versions" / version, LAB / version, LAB / f"parts-{version}") if p.exists())
    # The program ends with 3, as only what fails is shown in full
    said = subprocess.run(["bash", str(DEV / "cloud/t.sh"), str(f)], env={**os.environ, "LAB": str(LAB), "FULL": "1", "LIMIT": "400", "TEST_LINES": "1000000", "TEST_LIMIT": "300", "MACLAB_PARTS": str(parts)}, capture_output=True, text=True, errors="replace"); text = said.stdout + said.stderr
    to = OUT / (version + ("-print" if os.environ.get("PRINT") else "")); to.mkdir(parents=True, exist_ok=True); found = {}  # in pieces, as the lab cuts long lines
    for name, data in re.findall(r"PIECE (\w+-\S+) ([A-Za-z0-9+/=]+)", text): found[name] = found.get(name, "") + data
    for name, data in found.items(): (to / f"{name}.png").write_bytes(base64.b64decode(data))
    sizes = re.findall(r"^\W*(\w+\t\w+\t[\d.-]+\t[\d.-]+)\s*$", text, re.M); f = to / "sizes.tsv"
    have = {tuple(l.split("\t")[:2]): l for l in (f.read_text().splitlines() if f.exists() else [])}; have.update({tuple(l.split("\t")[:2]): l for l in sizes}); f.write_text("\n".join(have.values()) + "\n")
    (to / "said.txt").write_text(re.sub(r"(PIECE \S+) \S+", r"\1", text)); print(f"{len(found)} pieces drawn, in {to}"); sheets(to)
    return found


def sheets(folder):
    from PIL import Image, ImageDraw
    pages = {}
    for f in sorted(folder.glob("*-*.png")):
        if not f.name.startswith("sheet-"): pages.setdefault(f.name.split("-")[0], []).append(f)
    for page, files in pages.items():
        W, x, y, tall = 1500, 10, 10, 0; sheet = Image.new("RGB", (W, 4000), "#dddddd"); pen = ImageDraw.Draw(sheet)
        for f in files:
            i = Image.open(f).convert("RGBA")
            if x + max(i.width, 90) > W: x, y, tall = 10, y + tall + 26, 0
            pen.text((x, y), f.stem.split("-", 1)[1], fill="#a00000"); sheet.paste(i, (x, y + 12), i); x += max(i.width, 90) + 14; tall = max(tall, i.height)
        sheet.crop((0, 0, W, y + tall + 30)).save(folder / f"sheet-{page}.png")


def differ(old, new):
    from PIL import Image, ImageChops
    a, b = OUT / old, OUT / new; size = lambda p: {tuple(l.split("\t")[:2]): l.split("\t")[2:] for l in (p / "sizes.tsv").read_text().splitlines() if l}; sa, sb = size(a), size(b)
    for k in sorted({*sa, *sb}):
        f, g = a / "-".join((k[0], k[1] + ".png")), b / "-".join((k[0], k[1] + ".png")); what = []
        if sa.get(k) != sb.get(k): what.append(f"size {sa.get(k)} -> {sb.get(k)}")
        if f.exists() != g.exists(): what.append("only in " + (old if f.exists() else new))
        elif f.exists():
            i, j = Image.open(f).convert("RGBA"), Image.open(g).convert("RGBA")
            if i.size == j.size and (box := ImageChops.difference(i, j).convert("RGB").getbbox()): what.append(f"drawn otherwise in {box}")
        if what: print(f"{'-'.join(k):26} {'; '.join(what)}")


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    differ(*sys.argv[2:4]) if sys.argv[1] == "differ" else draw(sys.argv[1], sys.argv[2:])
