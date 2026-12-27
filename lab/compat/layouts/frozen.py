#!/usr/bin/env python3
"""frozen.py FACES SDK > names: the mangled names of all frozen structs and enums of macOS's public Swift interfaces (on a Mac with Xcode).

FACES is a folder of MODULE.swiftinterface files, SDK the path that `xcrun --show-sdk-path` says. Which types are frozen stands in the interfaces, how they are called in the SDK's lists of exported names
(.tbd). Then: `layout find LIBRARY... < names` gives generic types arguments and leaves out what doesn't exist."""
import re, subprocess, sys
from pathlib import Path

OPEN = re.compile(r"^\s*((?:@[\w.]+(?:\([^)]*\))?\s+)*)(?:(?:public|open|final|indirect|nonisolated|package|internal|__consuming)\s+)*(extension|struct|enum|class|actor|protocol)\s+([\w.`:]+)")


def frozen(path):
    module, stack, depth, found, waiting = path.stem, [], 0, set(), ""
    for line in path.read_text(errors="replace").splitlines():
        code = re.sub(r'"(?:[^"\\]|\\.)*"', '""', line.split("//")[0])
        m = OPEN.match(code)
        if m:
            first, _, rest = m[3].replace("`", "").partition("::")
            name = first + "." + re.sub(r"\b\w+::", "", rest) if rest else first
            full = name if m[2] == "extension" else ".".join([stack[-1][1] if stack else module, name])
            if "@frozen" in waiting + m[1] and m[2] in ("struct", "enum"): found.add(full)
            waiting = ""
            if "{" in code: stack.append((depth, full))
        elif code.strip().startswith("@"): waiting += code
        elif code.strip(): waiting = ""
        depth += code.count("{") - code.count("}")
        while stack and depth <= stack[-1][0]: stack.pop()
    return found


def main():
    want = set().union(*(frozen(p) for p in Path(sys.argv[1]).glob("*.swiftinterface")))
    sdk, names = Path(sys.argv[2]), set()
    for folder in ("System/Library/Frameworks", "System/Library/PrivateFrameworks", "usr/lib/swift", "usr/lib/system"):
        for tbd in (sdk / folder).rglob("*.tbd"): names |= set(re.findall(r"_(\$s\w+(?:V|O)Mn)\b", tbd.read_text(errors="replace")))
    names = sorted(names)
    said = subprocess.run(["xcrun", "swift-demangle", "-compact"], input="\n".join(names), capture_output=True, text=True).stdout.splitlines()
    have = {}
    for name, text in zip(names, said):
        text = text.removeprefix("nominal type descriptor for ")
        have.setdefault(re.sub(r"\(extension in \w+\):", "", text), name[2:-2])
    # a type that moved keeps the module of its youth in its name: SwiftUICore's are called SwiftUI's
    bare = {}
    for text, name in have.items(): bare.setdefault(text.partition(".")[2], set()).add(name)
    out, lost = set(), []
    for w in want:
        others = bare.get(w.partition(".")[2], ())
        if w in have: out.add(have[w])
        elif w.startswith("SwiftUICore.") and "SwiftUI" + w[11:] in have: out.add(have["SwiftUI" + w[11:]])
        elif len(others) == 1: out |= others
        else: lost.append(w)
    print("\n".join("=" + x for x in sorted(out)))
    print(f"{len(want)} frozen types in the interfaces, {len(want) - len(lost)} of them have a name", file=sys.stderr)
    if len(sys.argv) > 3: Path(sys.argv[3]).write_text("\n".join(sorted(lost)))


main()
