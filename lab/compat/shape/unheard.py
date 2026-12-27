#!/usr/bin/env python3
"""unheard.py SOURCE NEEDS...: names that Darling has and never listens to. An app hands over an option, a key, a style or a kind by a constant of the system, or waits for a notification with that name; the
constant exists, so nothing is missing and nothing fails, but no code compares with it, reads it or posts it: what the app asked for silently doesn't happen. (Font.callout had no font this way.)

SOURCE is Darling's source tree; NEEDS folders of farm.py needs. A constant counts as heard when any implementation, tests left out, names it, or another constant with the same text, or the text itself,
anywhere but where it is defined. A second list has those that only another library than their own hears.
TOP=n rows (60)      TSV=file everything      KIND=Notification only names with this ending      APPS=1 with the apps"""
import collections, concurrent.futures, json, os, re, sys
from pathlib import Path

CODE = {".m", ".mm", ".c", ".cc", ".cpp", ".swift", ".hpp", ".inc", ".def"}
SKIP = re.compile(r"/(tests?|Tests|testing|examples?|docs?|build|\.git|gen|unittests|LayoutTests|SDKs?)/|/libcxx|/llvm|/perl|/python|/ruby|/icu/|/openssl")
NAME = re.compile(r"\b[A-Za-z_]\w{4,}\b")
DEFINED = re.compile(r'(?:\b(\w+)\s*(?:\[\])?\s*=\s*(?:\(\w[\w ]*\*?\)\s*)?(?:@"([^"]*)"|CFSTR\("([^"]*)"\)|\(?\s*(?:CFStringRef|NSString ?\*)\s*\)?\s*@?"([^"]*)"|"([^"]*)"))|(?:\b[A-Z_]+\(\s*(\w+)\s*,\s*@?"([^"]*)"\s*\))')
CONSTANT = re.compile(r"\bconst\b|^\s*(?:extern\s+)?(?:NSString|CFStringRef|NS\w+|CF\w+|CA\w+|AV\w+|UT\w+)\s*\*?\s*\w+\s*=|^[A-Z_]+\(")
TEXT = re.compile(r'"([^"\\\n]{3,})"')


def look(paths):
    """{name: libraries that use it}, {text: libraries that use it}, {name: (library, text)}"""
    used, texts, defined = collections.defaultdict(set), collections.defaultdict(set), {}
    for path, library in paths:
        try:
            source = Path(path).read_text(errors="replace")
        except OSError:
            continue
        source = re.sub(r"/\*.*?\*/", lambda m: "\n" * m[0].count("\n"), source, flags=re.S)
        for line in source.split("\n"):
            line = line.split("//")[0] if "://" not in line else line
            own = set()
            if (CONSTANT.search(line)) and "(" not in line.split("=")[0].replace("CFSTR(", "") or re.match(r"\s*[A-Z_]+\(\s*\w+\s*,\s*@?\"", line):
                for m in DEFINED.finditer(line):
                    name = m[1] or m[6]
                    text = next((t for t in m.groups()[1:5] if t is not None), m[7])
                    defined[name] = (library, text)
                    own |= {name, text}
            for name in NAME.findall(re.sub(r'"[^"]*"', '""', line)):
                if name not in own:
                    used[name].add(library)
            for text in TEXT.findall(line):
                if text not in own:
                    texts[text].add(library)
    return dict(used), dict(texts), defined


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    root = Path(sys.argv[1]).resolve()
    files = []
    for top in ("src/external", "src/frameworks", "src/private-frameworks", "src/libm", "src/CoreAudio", "src/OpenDirectory", "src/clt"):
        for folder, folders, names in os.walk(root / top):
            if SKIP.search(folder + "/"):
                folders[:] = []
                continue
            parts = Path(folder).relative_to(root).parts
            library = next((p for p in parts[3:4] if parts[2] in ("cocotron", "swift", "OpenSwiftUI")), parts[2] if len(parts) > 2 else parts[-1])
            files += [(os.path.join(folder, n), library) for n in names if os.path.splitext(n)[1] in CODE]
    used, texts, defined = collections.defaultdict(set), collections.defaultdict(set), {}
    with concurrent.futures.ProcessPoolExecutor(4) as pool:
        for a, b, c in pool.map(look, [files[i::64] for i in range(64)]):
            for k, v in a.items():
                used[k] |= v
            for k, v in b.items():
                texts[k] |= v
            defined.update(c)
    same = collections.defaultdict(set)
    for name, (_, text) in defined.items():
        same[text].add(name)

    wanted = collections.defaultdict(set)
    where = {}
    for folder in sys.argv[2:]:
        for f in Path(folder).glob("*.json"):
            need = json.loads(f.read_text())
            for part in ("hard", "weak"):
                for library, names in need.get(part, {}).items():
                    for n in names:
                        if library.startswith(("/System/", "/usr/lib/")):
                            wanted[n.removeprefix("_")].add(f.stem)
                            where[n.removeprefix("_")] = library.split("/")[-1]
    kind = os.environ.get("KIND", "")
    nowhere, elsewhere = [], []
    for name, apps in wanted.items():
        if name not in defined or not name.endswith(kind):
            continue
        library, text = defined[name]
        listening = set(texts.get(text, ()))
        for other in same[text]:
            listening |= used.get(other, set())
        row = (len(apps), name, text, where[name], sorted(apps))
        if not listening:
            nowhere.append(row)
        elif library not in listening and not used.get(name):
            elsewhere.append((*row, sorted(listening)))
    nowhere.sort(key=lambda r: (-r[0], r[1]))
    elsewhere.sort(key=lambda r: (-r[0], r[1]))
    top = int(os.environ.get("TOP", 60))
    print(f"{len(files)} files, {len(defined)} constants; apps use {sum(n in defined for n in wanted)} of them; nobody listens to {len(nowhere)}")
    for count, name, text, library, apps in nowhere[:top]:
        print(f"{count:4} {library:24} {name}" + (f"   {', '.join(apps[:8])}" if os.environ.get("APPS") else ""))
    print(f"\n{len(elsewhere)} are only heard elsewhere, by another name for the same")
    for count, name, text, library, apps, listening in elsewhere[: top // 3]:
        print(f"{count:4} {library:24} {name}   heard by {', '.join(listening[:4])}")
    if os.environ.get("TSV"):
        Path(os.environ["TSV"]).write_text("".join(f"{r[0]}\t{r[3]}\t{r[1]}\t{r[2]}\t{','.join(r[4])}\n" for r in nowhere))


if __name__ == "__main__":
    main()
