#!/usr/bin/env python3
"""stable.py: a library whose names stayed the same doesn't make everything that links to it be linked again.
  stable.py ninja BUILD       writes BUILD/lab.ninja and its two companions from CMake's files; "ninja -C BUILD -f lab.ninja TARGET..." then builds with this.
  stable.py before FILE       (called by the build) remembers the age of FILE before it is linked anew
  stable.py after FILE        (called by the build) gives FILE its old age back if it exports the same names, of the same kinds, from the same libraries as before
Ninja takes an output whose age didn't change as unchanged, and leaves out what depends on it. One changed line in AppKit then links AppKit, not the 1,500
libraries and programs that use it. A library with a new name, or without an old one, is new to them all, as before. What counts as "newer" is the time that the
file's entry changed (ctime) for this reason, see lay_built.py."""
import hashlib, json, os, re, struct, subprocess, sys
from pathlib import Path

FAT, MACHO = 0xCAFEBABE, 0xFEEDFACF


def exports(data, at=0):
    """What others see of one Mach-O image: its names with their kinds, its own name and versions, the libraries that it passes on."""
    magic, cpu, _, kind, count, _, _, _ = struct.unpack_from("<8I", data, at)
    if magic != MACHO: return b"?" + hashlib.sha256(data).digest()
    out = [b"%d %d" % (cpu, kind)]; p = at + 32
    for _ in range(count):
        command, size = struct.unpack_from("<2I", data, p); command &= 0x7FFFFFFF
        if command in (0xD, 0x1F):  # LC_ID_DYLIB, LC_REEXPORT_DYLIB
            out.append(b"%d " % command + data[p + 16:p + size].rstrip(b"\0"))
        if command == 2:  # LC_SYMTAB
            symbols, n, strings, _ = struct.unpack_from("<4I", data, p + 8); names = []
            for i, (name, sort, _, description, value) in enumerate(struct.iter_unpack("<IBBHQ", data[at + symbols:at + symbols + 16 * n])):
                if sort & 0xE1 == 0x01 and sort & 0x0E:  # external, defined, no debugger entry
                    start = at + strings + name; indirect = b"" if sort & 0x0E != 0xA else b" ->" + data[at + strings + value:data.index(b"\0", at + strings + value)]
                    names.append(data[start:data.index(b"\0", start)] + b" %d%s" % (description & 0xC0, indirect))
            out += sorted(names)
        p += size
    return b"\n".join(out)


def signature(file):
    data = file.read_bytes()
    if len(data) < 32: return "?"
    if struct.unpack_from(">I", data)[0] == FAT:
        n = struct.unpack_from(">I", data, 4)[0]; text = b"\n--\n".join(exports(data, struct.unpack_from(">5I", data, 8 + 20 * i)[2]) for i in range(n))
    else:
        text = exports(data)
    return hashlib.sha256(text).hexdigest()


def before(file):
    if file.exists():
        age = file.stat().st_mtime_ns; Path(f"{file}.age").write_text(str(age))
    else:
        Path(f"{file}.age").unlink(missing_ok=True)


def after(file):
    known, age = Path(f"{file}.names"), Path(f"{file}.age"); new = signature(file)
    if known.exists() and age.exists() and known.read_text() == new:
        old = int(age.read_text()); os.utime(file, ns=(old, old))
        stamp = Path(f"{file}.lipo-stamp")
        if stamp.exists(): os.utime(stamp, ns=(old, old))
        join(file)
    else:
        known.write_text(new)
    age.unlink(missing_ok=True)


def join(part):
    """One processor's part of a library was linked anew and kept its age: Ninja then leaves out the step that joins the parts, and the library would stay the old one without a word.
    So that step is done here. (With a new age everything that uses the part would be built again: for AppKit a hundred steps, SwiftUI among them.)"""
    build = next((p for p in Path(part).resolve().parents if (p / "joins.json").exists()), None)
    command = json.loads((build / "joins.json").read_text()).get(str(Path(part).resolve())) if build else None
    if command and subprocess.run(["/bin/sh", "-c", command]).returncode:
        others = [f for f in re.findall(r"\S+", command) if Path(f"{f}.age").exists() and f != str(Path(part).resolve())]
        if not others: sys.exit(1)  # else the other part is being linked just now, and joins when it is done


def take(build, text):
    """Libraries that are the same as in the unmodified package aren't built: BUILD/take.txt (cloud/targets.py writes it) says which file of the package is which of the
    build's. What is built then links to the very files that it will run with, and ICU, LibreSSL and a hundred others cost a copy."""
    listed = build / "take.txt"
    if not listed.exists():
        return text, 0
    there = dict(line.split("\t") for line in listed.read_text().splitlines())
    count = 0
    def edge(m):
        nonlocal count
        outs = [o for o in m[1].replace("$:", ":").split(" ") if o and o != "|"]
        mine = [o for o in outs if o.removeprefix(f"{build}/") in there]
        if not mine or m[2] == "phony":
            return m[0]
        count += 1
        source = there[mine[0].removeprefix(f"{build}/")]
        others = " ".join(o for o in outs if o != mine[0])
        # the libraries that it passes on have to be there before anything links to it
        with_it = " ".join(sorted({i for i in m[3].split(" ") if "/" in i and not i.endswith((".o", ".a")) and (i[0] != "/" or i.startswith(f"{build}/"))}))
        # links to it under other names, which the step makes after it linked
        after = re.search(r"^  POST_BUILD = (.*)$", m[0], re.M)
        steps = after[1].split(" && ") if after else []
        links = "".join(f" && {' && '.join([s for s in steps[:i] if s.startswith('cd ')][-1:] + [step])}" for i, step in enumerate(steps) if "symlink" in step or step.startswith("ln "))
        return f"build {mine[0]}{' | ' + others if others else ''}: TAKE {source}{' || ' + with_it if with_it else ''}\n  OTHERS = {others}\n  LINKS = {links}\n"
    text = re.sub(r"^build ((?:[^:\n$]|\$.)+): (\w+_LINKER__\S+|CUSTOM_COMMAND)([^\n]*)\n(?:  [^\n]*\n)*", edge, text, flags=re.M)
    return "rule TAKE\n  command = cp -f --no-preserve=mode,ownership $in $out && for o in $OTHERS; do touch $$o; done$LINKS\n  description = Taking $out from the package\n\n" + text, count


def ninja(build):
    me = f"{sys.executable} -I {Path(__file__).resolve()}"
    text = (build / "CMakeFiles/rules.ninja").read_text()
    def rule(m):
        return (m[1] + f"  command = {me} before $TARGET_FILE && " + m[2].replace("&& $POST_BUILD", "&& ( $POST_BUILD )") + f" && {me} after $TARGET_FILE\n" + m[3]).replace("restat = $RESTAT", "restat = 1")
    text, linked = re.subn(r"(^rule \w+_SHARED_LIBRARY_LINKER__\S+\n)  command = (.*)\n((?:  .*\n)*)", rule, text, flags=re.M)
    (build / "lab-rules.ninja").write_text(text)
    text = (build / "build.ninja").read_text().replace("include CMakeFiles/rules.ninja", "include lab-rules.ninja")
    joins = {}
    def joining(m):
        command = f"{me} before {m[2]} && {m[1]} && {me} after {m[2]}"
        joins.update({part: command for part in re.search(r"-create (.*?) -output", m[1])[1].split()})
        return f"  COMMAND = {command}"
    text, joined = re.subn(r"^  COMMAND = (cd \S+ && \S+/lipo -create .* -output (\S+) && .*)$", joining, text, flags=re.M)
    (build / "joins.json").write_text(json.dumps(joins))
    text, taken = take(build, text)
    (build / "lab-build.ninja").write_text(text)
    (build / "lab.ninja").write_text(f"""# Written by stable.py: build.ninja, and this file anew when CMake writes that anew.
include lab-build.ninja
rule LAB
  command = {me} ninja {build}
  description = Taking over what CMake wrote
  generator = 1
build lab.ninja | lab-build.ninja lab-rules.ninja: LAB build.ninja {Path(__file__).resolve()}{' ' + str(build / 'take.txt') if taken else ''}
""")
    print(f"{linked} kinds of libraries, {joined} joined ones, {taken} taken from the package")


if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    {"ninja": lambda f: ninja(f.resolve()), "before": before, "after": after}[sys.argv[1]](Path(sys.argv[2]))
