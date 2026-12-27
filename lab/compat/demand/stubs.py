"""stubs.py NEEDS SOURCE NINJA [LINES]: functions and classes that Darling has in name only, and how many of the surveyed Mac apps use them.
demand.py counts such a name as present: the app starts, then gets nothing back. SOURCE is the unpacked Darling tree (its src folder is read), NINJA the
build.ninja of a configured build: only files that it compiles count, and only for the library that is named like their folder.
A function counts as empty when its body says "STUB: NAME called"; a class when all it has is the pair that swallows every message."""
import collections, json, os, re, sys
from pathlib import Path

apps = [json.loads(p.read_text()) | {"app": p.stem} for p in sorted(Path(sys.argv[1]).glob("*.json"))]
lines = int(sys.argv[4]) if len(sys.argv) > 4 else 80
built = set()
with open(sys.argv[3], errors="replace") as ninja:
    for line in ninja:
        if line.startswith("build ") and "_COMPILER__" in line[:400]:
            built.add(line.split(": ", 1)[1].split(" ", 2)[1])
UMBRELLAS = {"ApplicationServices", "CoreServices", "Carbon", "Cocoa", "Quartz", "Accelerate"}
EMPTY = re.compile(r'STUB: ([A-Za-z_]\w*) called')
CLASS = re.compile(r'^@implementation\s+(\w+)\s*\n(.*?)^@end', re.M | re.S)
ASIDE = re.compile(r"/\*.*?\*/|^[ \t]*//[^\n]*|^[ \t]*#[ \t]*if 0\b.*?^[ \t]*#[ \t]*endif", re.S | re.M)  # a stub that has been replaced is often left in a comment
METHOD = re.compile(r'^[-+]\s*\(', re.M)

stubs = {}
for top in ("frameworks", "private-frameworks", "libs", "external"):
    for folder, inside, files in os.walk(Path(sys.argv[2]) / "src" / top):
        if top == "external":  # only what Darling itself wrote there; the large foreign trees have no such stubs
            inside[:] = [d for d in inside if d not in ("tests", "test", "swift", "WebCore", "WebKit", "webkit", "JavaScriptCore", "OpenSwiftUI", "python", "perl", "ruby")]
        for name in files:
            if not name.endswith((".c", ".m", ".mm")):
                continue
            path = Path(os.path.realpath(folder)) / name
            if str(path) not in built:
                continue
            try:
                text = path.read_text(errors="replace")
            except OSError:
                continue
            if "STUB" not in text and "forwardInvocation" not in text:
                continue
            text = ASIDE.sub("", text)
            for found in EMPTY.finditer(text):
                stubs["_" + found[1]] = str(path)
            for found in CLASS.finditer(text):
                if "forwardInvocation" in found[2] and len(METHOD.findall(found[2])) <= 2:
                    stubs["_OBJC_CLASS_$_" + found[1]] = str(path)

wanted = collections.defaultdict(set)
for app in apps:
    for kind in ("hard", "weak", "lazy"):
        for library, names in app.get(kind, {}).items():
            library = Path(library).name
            for name in names:
                if name in stubs and (library in UMBRELLAS or library in Path(stubs[name]).parts):
                    wanted[name].add(app["app"])
print(f"{len(stubs)} names are empty; {len(wanted)} of them are used by {len(set().union(*wanted.values()) if wanted else ())} of {len(apps)} apps")
for name, who in sorted(wanted.items(), key=lambda x: (-len(x[1]), x[0]))[:lines]:
    print(f"{len(who):4} {name:56} {stubs[name].split('/src/', 1)[-1].split('/', 2)[1]:22} {', '.join(sorted(who)[:4])}")
