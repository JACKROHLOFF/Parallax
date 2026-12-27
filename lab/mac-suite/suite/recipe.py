"""recipe.py FILE [ROOT]: how one of Darling's own guest tests wants to be built, for guest_build.sh here and for compat/stock.py on a Mac.

Prints flags for the compiler and then, after "--", the frameworks and libraries to link that exist under ROOT. The tests say it in several ways: in a
"CFLAGS: -framework X" or "Build: clang -framework X" line, in words ("linked against CoreFoundation and CoreText"), by the headers they import, also through a header of
their own, and by their names: a test that only looks a function up at run time (quartzcore-..., appkit-...) needs its framework loaded.
"no main" on standard error and exit code 3: a companion of another test (a plug-in or a stub), not a test.

arguments(stem, tests, scratch) reads alltests-args.txt: what each test wants on its command line."""
import re, sys
from pathlib import Path

PREFIX = {"nw": "Network", "appkit": "AppKit", "nsworkspace": "AppKit", "viewcontroller": "AppKit", "storyboard": "AppKit", "popover": "AppKit", "coregraphics": "CoreGraphics", "coretext": "CoreText",
          "quartzcore": "QuartzCore", "imageio": "ImageIO", "coredata": "CoreData", "coreautolayout": "AppKit", "uifoundation": "AppKit"}


def text_of(file, seen=None):
    """The file with the headers beside it that it includes."""
    seen = seen if seen is not None else set()
    file = file.resolve()
    if file in seen or not file.is_file(): return ""
    seen.add(file)
    text = file.read_text(errors="replace")
    return text + "".join(text_of(file.parent / h, seen) for h in re.findall(r'^\s*#\s*(?:import|include)\s+"([^"]+\.h)"', text, re.M))


# Headers outside frameworks, and the library that has what they declare.
LIBRARIES = {"compression.h": "compression", "curl/curl.h": "curl", "sqlite3.h": "sqlite3", "zlib.h": "z", "bzlib.h": "bz2", "lzma.h": "lzma", "libxml/": "xml2", "libxslt/": "xslt", "iconv.h": "iconv",
             "pcap": "pcap", "archive": "archive", "xar/": "xar", "ncurses.h": "ncurses", "curses.h": "ncurses", "openssl/": "ssl", "sandbox.h": "sandbox", "resolv.h": "resolv", "cups/": "cups", "security/pam": "pam"}


def recipe(file, root):
    file = Path(file); own = file.read_text(errors="replace"); text = text_of(file)
    # Comments that go on over several lines count as one: "Build as a Darwin executable linked against\n// CoreFoundation and AppKit".
    joined = re.sub(r"\n\s*(//|\*)\s?", " ", own)
    flags, names = [], []
    libraries = [l for h, l in LIBRARIES.items() if re.search(r"^\s*#\s*(?:import|include) <" + re.escape(h), text, re.M)]
    for line in re.findall(r"(?:CFLAGS|LDFLAGS|LIBS):[^\n]*", own):
        names += re.findall(r"-framework ([A-Za-z0-9]+)", line)
        libraries += re.findall(r"(?<!\S)-l([A-Za-z0-9.+_-]+)", line)
        flags += [f for f in re.findall(r"(?<!\S)(-f[a-z-]+|-D\S+|-I\S+|-std=\S+)", line) if f != "-framework"]
    for line in re.findall(r"[Bb]uil[dt][^\n]{0,300}", joined):
        names += re.findall(r"-framework ([A-Za-z0-9]+)", line)
        libraries += re.findall(r"(?<!\S)-l([A-Za-z0-9.+_-]+)", line)
        if "-fobjc-arc" in line.split("(no ARC")[0] and "clang" in line or "Build with -fobjc-arc" in line: flags = ["-fobjc-arc"]
        if m := re.search(r"(?:linked |[Bb]uil[dt] )against ([^.;]*)", line): names += re.findall(r"\b[A-Z][A-Za-z]+[A-Z]?[A-Za-z]*\b", m[1])
    # A function of the test's own called check, verify or require: Apple's AssertMacros.h, which comes with Carbon's headers, has macros of these names unless it is told not to.
    if re.search(r"^(?:static )?(?:inline )?(?:void|bool|BOOL|int)\s+(?:check|verify|require)\s*\(", text, re.M): flags.append("-D__ASSERT_MACROS_DEFINE_VERSIONS_WITHOUT_UNDERSCORES=0")
    names += re.findall(r"^\s*#\s*(?:import|include) <([A-Z][A-Za-z0-9]*)/", text, re.M)
    if (first := re.split(r"[-_]", file.stem)[0]) in PREFIX: names.append(PREFIX[first])
    if re.search(r"\bCF(?:Release|STR|Retain|[A-Z]\w+Create)\b", own): names.append("CoreFoundation")  # Core Text doesn't bring it on macOS
    if file.suffix == ".m": names += ["Foundation", "CoreFoundation"]
    has = lambda n, folder: (Path(root) / f"System/Library/{folder}/{n}.framework").is_dir()
    frameworks = [w for n in dict.fromkeys(names) for w in (("-framework", n) if has(n, "Frameworks") else ("-F", f"{root}/System/Library/PrivateFrameworks", "-framework", n) if has(n, "PrivateFrameworks")
                  else ("-F", f"{root}/System/iOSSupport/System/Library/Frameworks", "-framework", n) if (Path(root) / f"System/iOSSupport/System/Library/Frameworks/{n}.framework").is_dir() else ())]  # UIKit lies there: 50 tests of it had never found it
    libraries = [f"-l{l}" for l in dict.fromkeys(libraries) if any((Path(root) / "usr/lib").glob(f"lib{l}.*dylib"))]
    return flags, frameworks + libraries, bool(re.search(r"\bmain\s*\(", text))


def arguments(stem, tests, scratch, source=None):
    """A list of command lines (each a list of words), or None: the test needs a driver beside it, or another display.
    A test that isn't in the list and whose "usage" names one file that lies in its fixtures gets that file: four tests of picture catalogs had only ever said "usage", and one of them had a fault of Darling's to tell."""
    for line in (Path(__file__).resolve().parent / "alltests-args.txt").read_text().splitlines():
        name, _, words = line.partition("\t")
        if name == stem:
            if words.startswith("needs "): return None
            return [[w.replace("{tests}", str(tests)).replace("{scratch}", str(scratch)) for w in one.split()] for one in words.split(" ;; ")]
    if source and (m := re.search(r"usage: *" + re.escape(stem) + r" <[^>\n]*?([\w.+-]+\.\w+)>", source.read_text(errors="replace"), re.I)) and len(near := list((source.parent / "fixtures").rglob(m[1]))) == 1:
        return [[f"{tests}/{near[0].relative_to(source.parent)}"]]
    return [[]]


if __name__ == "__main__":
    flags, frameworks, main = recipe(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "/")
    print(" ".join([*flags, "--", *frameworks]))
    if not main: print("no main", file=sys.stderr); sys.exit(3)
