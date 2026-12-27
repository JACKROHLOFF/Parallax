"""Functions of Darling that end the program whenever they are called, and the applications that ask for them.

    LAB=... tools/bin/python3 -B compat/demand/loud.py NEEDS DARLING_ROOT [NEWER_PARTS]     (4 min the first time, then only what changed)

Some private functions print "X is not implemented" and call abort(), so that nobody takes an invented value for a real
one, and Swift's preconditionFailure("Unimplemented yet") does the same. For somebody who uses an application that is a crash. This finds them in the built libraries, not in the source: a
function that reaches abort() without a branch before it, itself or through one more function of the same library.
"""
import collections
import concurrent.futures
import json
import os
import pathlib
import re
import subprocess
import sys

LAB = pathlib.Path(os.environ.get("LAB", "/srv/lab"))
DUMP = next((p for p in (LAB / "swift-compiler/usr/bin/llvm-objdump", pathlib.Path("/usr/bin/llvm-objdump"), *sorted(pathlib.Path("/usr/bin").glob("llvm-objdump-*"))) if p.exists()), None)
ENDS = ("_abort", "_abort_report_np", "_abort_with_reason", "_abort_with_payload")
SWIFT = re.compile(r"_\$ss\d+_?(assertionFailure|fatalErrorMessage)|UnimplementedFailure")  # fatalError() and friends
MARKS = (b"_abort", b"_$ss17_assertionFailure", b"libswiftCore")
MEANT = re.compile(r"bodys5NeverOvg$|^_\$ss5NeverO|__cxa_pure_virtual|__tlv_bootstrap")  # a view without a body and the like: macOS ends the program there, too
BRANCH = re.compile(r"\bj(?!mp)[a-z]+\b")


def loud(library):
    """The names in one library that always end the program."""
    text = subprocess.run([DUMP, "-d", "--no-show-raw-insn", "--macho", str(library)], capture_output=True, text=True, errors="replace").stdout
    straight, name = {}, None  # function -> what it calls before its first branch
    done = False
    for line in text.splitlines():
        if line.endswith(":") and not line.startswith((" ", "\t")) and "(" not in line:
            name, done = line[:-1], False
            straight[name] = []
        elif name is None or done:
            continue
        elif re.search(r"\tud2\b", line):  # what is left of preconditionFailure() in an optimized build
            straight[name].append("_abort")
            done = True
        elif "ret" in line.split("\t")[-1][:5] or BRANCH.search(line.split("\t")[1] if "\t" in line else line):
            done = True
        elif m := re.search(r"\b(?:call|jmp)q?\s+(?:.*symbol stub for: )?(\S+)", line):
            straight[name].append(m[1])
    ends = {n for n, calls in straight.items() if any(c in ENDS or SWIFT.search(c) for c in calls)}
    ends |= {n for n, calls in straight.items() if any(c in ends for c in calls)}
    return sorted(n for n in ends if not MEANT.search(n))


def main():
    needs, root, *newer = [pathlib.Path(a) for a in sys.argv[1:]]
    libraries = {}
    for folder in (root, *(p / "libexec/darling" for p in newer)):
        for f in folder.rglob("*"):
            if f.is_file() and not f.is_symlink() and (f.suffix == ".dylib" or ".framework/Versions/" in str(f) and f.parent.name in "ABCD5"):
                with open(f, "rb") as head:
                    if head.read(4) in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"):
                        libraries[str(f.relative_to(folder))] = f
    wanting = {n: f for n, f in libraries.items() if any(m in (data := f.read_bytes()) for m in MARKS)}
    cache = LAB / "cache/loud.json"
    known = json.loads(cache.read_text()) if cache.exists() else {}
    key = lambda f: f"3 {f.stat().st_ino} {f.stat().st_mtime_ns}"
    todo = {n: f for n, f in wanting.items() if key(f) not in known}
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for (n, f), names in zip(todo.items(), pool.map(loud, todo.values())):
            known[key(f)] = names
    cache.parent.mkdir(exist_ok=True)
    cache.write_text(json.dumps(known))
    where = {s: n for n, f in wanting.items() for s in known[key(f)]}
    users = collections.defaultdict(set)
    for file in needs.glob("*.json"):
        for kind, names in json.loads(file.read_text()).items():
            if isinstance(names, dict):
                for wanted in names.values():
                    for s in wanted if isinstance(wanted, list) else ():
                        if s in where:
                            users[s].add(file.stem)
    for s, apps in sorted(users.items(), key=lambda u: (-len(u[1]), u[0])):
        print(f"{len(apps):4} {s:52} {where[s].rsplit('/', 1)[-1]:18} {' '.join(sorted(apps)[:6])}")
    print(f"{len(where)} functions always end the program; {len(users)} of them are asked for by {len(set().union(*users.values()))} applications")


main()
