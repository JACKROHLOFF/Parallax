#!/usr/bin/env python3
"""values.py [FRAMEWORK...]: does every constant in Darling's headers have the value that it has on macOS?

    LAB=... tools/bin/python3 -B compat/judges/values.py            (all frameworks, about a minute)

Why: an application has these numbers compiled in. Where Darling's header says another one, Darling takes "bottom left" for "right". Found on 26 December: the edges of a resize pointer were a guess in the
order of a documentation table (0, 1, 2, ...), and are bits on macOS. A guess in a header looks like knowledge to whoever reads it next.
The values come from the public Rust bindings for Apple's frameworks (github.com/madsmtm/objc2-generated, free to use, MIT/Apache/zlib), which name 28,000. The compiler is asked, not the text: one line of
_Static_assert for each name, with Darling's headers. A name that Darling hasn't got is counted, not printed (MISSING=1 prints them too).
EXPECTED below: names where the bindings differ for a reason."""
import collections
import concurrent.futures
import os
import re
import subprocess
import sys
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab"))
FROM = LAB / "public/objc2"
TREE = Path(os.environ.get("TREE", LAB / "src/darling-work"))
SDK = TREE / "Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk"
MOVED = {"ObjectiveC": "objc/objc.h", "Dispatch": "dispatch/dispatch.h", "dispatch2": "dispatch/dispatch.h", "IOKit": "IOKit/IOKitLib.h", "Carbon": "Carbon/Carbon.h"}
EXPECTED = {}


def read(folder):
    """{name in C: (value, type)} of one framework"""
    found, inner, last = {}, {}, None

    def number(words, kind):
        words = re.sub(r"//.*", "", words).strip()
        words = re.sub(r"\bas [\w:]+", "", words)
        words = re.sub(r"\bSelf\(", "(", words)
        words = re.sub(r"\b(?:Self|(\w+))::(\w+)(?:\.0)?(?:\.bits\(\))?", lambda m: str(inner.get((m[1] or kind, m[2]), "?")), words)
        words = re.sub(r"\b([A-Za-z_]\w*)\b(?!\()", lambda m: str(found[m[1]][0]) if m[1] in found else m[0], words)
        words = re.sub(r"(?<=[0-9a-fA-F])_(?=[0-9a-fA-F])|(?<=\d)(?:u|i)(?:8|16|32|64|size)\b", "", words).replace("!", "~")
        if not re.fullmatch(r"(?:0x[0-9a-fA-F]+|\d+(?:\.\d+)?(?:e-?\d+)?|[\s()|&~<>+*/-])+", words):
            return None
        try:
            return eval(words, {"__builtins__": {}})
        except (SyntaxError, ZeroDivisionError, TypeError):
            return None

    for file in sorted(folder.rglob("*.rs")):
        text, kind, last = file.read_text(errors="replace"), None, None
        text = re.sub(r"=\s*\n\s*", "= ", re.sub(r"\n\s*(?=\|)", " ", text))
        for line in text.split("\n"):
            if m := re.match(r'\s*#\[doc\(alias = "(\w+)"\)\]', line):
                last = m[1]
            elif m := re.match(r"\s*(?:pub enum|impl) (\w+)(?:: \w+)? \{", line):
                kind = m[1]
            elif m := (re.match(r"\s*(?:pub )?const (\w+)(?:: Self)? = (.+);$", line) or re.match(r"    (\w+) = (.+),$", line)):
                value = number(m[2], kind)
                if value is not None:
                    inner[kind, m[1]] = value
                    if last:
                        found[last] = (value, kind)
                last = None
            elif m := re.match(r"pub const (\w+): (\w+) = (.+);$", line):
                value = number(m[3], None)
                if value is not None:
                    found[m[1]] = (value, m[2])
                last = None
    return found


def ask(name):
    values = read(FROM / name)
    head = MOVED.get(name, f"{name}/{name}.h")
    if not (SDK / f"System/Library/Frameworks/{name}.framework/Headers/{name}.h").exists() and not (TREE / "framework-include" / head).exists() and name not in MOVED:
        return name, None, [], [], ""
    lines, whose = [f"#import <{head}>"], {}
    for n, (value, _) in sorted(values.items()):
        whose[len(lines) + 1] = n
        want = f"({n}) == {value!r}" if isinstance(value, float) else f"((unsigned long long)({n}) & (sizeof({n}) == 4 ? 0xffffffffULL : ~0ULL)) == ({value & (1 << 64) - 1}ULL & (sizeof({n}) == 4 ? 0xffffffffULL : ~0ULL))"
        lines.append(f'_Static_assert({want}, "differs");')
    file = LAB / f"scratch/values/{name}.m"
    file.parent.mkdir(exist_ok=True)
    file.write_text("\n".join(lines) + "\n")
    clang = next(Path("/nix/store").glob("*-clang-21.1.8/bin/clang"))
    inside = next(Path("/nix/store").glob("*-clang-21.1.8-lib")) / "lib/clang/21/include"
    said = subprocess.run([str(clang), "--target=x86_64-apple-macos11", "-isysroot", str(SDK), "-nostdinc", "-isystem", str(inside), "-isystem", str(SDK / "usr/include"), "-F", str(SDK / "System/Library/Frameworks"),
                           "-I", str(TREE / "framework-include"), "-w", "-fblocks", "-fsyntax-only", "-ferror-limit=0", "-fno-caret-diagnostics", "-fno-spell-checking", str(file)], capture_output=True, text=True, errors="replace").stderr
    wrong, missing, other = {}, set(), ""
    for line in said.split("\n"):
        if m := re.match(rf"{re.escape(str(file))}:(\d+):\d+: (.*)$", line):
            at = whose.get(int(m[1]))
            if "undeclared identifier" in m[2]:
                missing.add(at)
            elif "static assertion failed" in m[2]:
                wrong.setdefault(at, "")
            elif at in wrong and (v := re.search(r"evaluates to '(-?\d+)", m[2])):
                wrong[at] = v[1]
            elif "error:" in line and at not in missing:
                other = other or line[-200:]
        elif " error:" in line:
            other = other or line[-200:]
    return name, len(values), [(n, values[n], wrong[n]) for n in sorted(wrong) if n not in EXPECTED], sorted(missing), other


def main():
    names = sys.argv[1:] or sorted(f.name for f in FROM.iterdir() if f.is_dir() and not f.name.startswith("."))
    total, right = collections.Counter(), 0
    with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("JOBS", "3"))) as pool:
        for name, count, wrong, missing, other in pool.map(ask, names):
            if count is None:
                total["frameworks without a header"] += 1
                continue
            total["asked"] += count - len(missing)
            total["not in Darling's headers"] += len(missing)
            total["other"] += len(wrong)
            if other:
                print(f"{name}: {other}")
            for n, (value, kind), ours in wrong:
                print(f"{name:24} {n:64} macOS {value:<14} Darling {ours or '?':14} {kind}")
            if os.environ.get("MISSING"):
                for n in missing:
                    print(f"{name:24} {n:64} missing")
    print("; ".join(f"{v} {k}" for k, v in total.items()))


main()
