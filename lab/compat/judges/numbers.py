#!/usr/bin/env python3
"""numbers.py [TREE]: does every number in Darling's system code that carries a name have that name's value?

Why: SO_LINGER is 0x0080 and SO_USELOOPBACK 0x0040. One of our own patches wrote { SOL_SOCKET, 0x0080 }, // SO_USELOOPBACK, and from then on no program could cut a connection off; all of our tests passed, a test of
libuv's found it days later. The names and their values stand in the headers (XNU's are public and in the tree, Linux's are on this machine), so this can be asked of all numbers at once, in seconds.
Looked at: #define and enum names with BSD_, XNU_, DARWIN_ or LINUX_ in front, and numbers with a name in the comment behind them. Printed: those whose value no header gives to that name."""
import re, sys
from collections import defaultdict
from pathlib import Path

LAB = Path("/srv/lab"); TREE = Path(sys.argv[1]) if len(sys.argv) > 1 else LAB / "src/next"
OURS = TREE / "src/external/xnu/darling/src"
DARWIN = [TREE / "src/external/xnu" / d for d in ("bsd", "osfmk", "libsyscall", "EXTERNAL_HEADERS", "iokit")] + [LAB / "src/darling-work/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/include"]
LINUX = [Path("/usr/include") / d for d in ("linux", "asm-generic", "x86_64-linux-gnu/asm", "x86_64-linux-gnu/bits", "x86_64-linux-gnu/sys", "netinet", "net", "netpacket")] + [Path("/usr/include/fcntl.h"), Path("/usr/include/elf.h"), Path("/usr/include/sched.h"), Path("/usr/include/signal.h")]
NUMBER = r"0[xX][0-9a-fA-F]+|\d+"


def bare(text): return re.sub(r"/\*.*?\*/", lambda m: "\n" * m[0].count("\n"), text, flags=re.S)


def value(words, known, deep=0):
    """The number that an expression of numbers and known names stands for, or None"""
    words = re.sub(r"//.*", "", words).strip(); words = re.sub(r"\(\s*(?:__)?(?:u?int\d*(?:_t)?|unsigned(?: int| long)?|int|long|u_int\d*(?:_t)?|natural_t|integer_t|mach_\w+_t|kern_return_t)\s*\)", "", words)
    if deep > 6 or not words or len(words) > 160: return None
    words = re.sub(rf"\b({NUMBER})[uUlL]+\b", r"\1", words); out = []
    for part in re.findall(rf"{NUMBER}|[A-Za-z_]\w*|<<|>>|[-+*|&~()]|'.'|\S", words):
        if re.fullmatch(NUMBER, part): out.append(str(int(part, 16) if part[:2].lower() == "0x" else int(part, 8) if len(part) > 1 and part[0] == "0" and part.isdigit() and not re.search("[89]", part) else int(part)))
        elif re.fullmatch(r"'.'", part): out.append(str(ord(part[1])))
        elif re.fullmatch(r"[A-Za-z_]\w*", part):
            got = {v for w in known.get(part, ()) if (v := w if isinstance(w, int) else value(w, known, deep + 1)) is not None}
            if len(got) != 1: return None
            out.append(str(got.pop()))
        elif part in ("<<", ">>", "+", "-", "*", "|", "&", "~", "(", ")"): out.append(part)
        else: return None
    try: got = eval(" ".join(out), {"__builtins__": {}})  # only numbers, brackets and operators are left
    except Exception: return None
    return got if isinstance(got, int) and abs(got) < 1 << 64 else None


def names(text):
    """(name, words or number, line) for each #define and each name of an enum"""
    text = bare(text); lines = text.split("\n"); found = []
    for m in re.finditer(r"^[ \t]*#[ \t]*define[ \t]+([A-Za-z_]\w*)[ \t]+(\S[^\n]*)$", text, re.M): found.append((m[1], m[2], text.count("\n", 0, m.start(1)) + 1))
    for e in re.finditer(r"\benum\b[^{;()]*\{([^}]*)\}", text):
        at = text.count("\n", 0, e.start(1)) + 1; last, plus = "-1", 0; body = re.sub(r"^[ \t]*#.*$", "", re.sub(r"//.*", "", e[1]), flags=re.M); line = at
        for item in body.split(","):
            here = line + (len(item) - len(item.lstrip()) and item[:len(item) - len(item.lstrip())].count("\n")); line += item.count("\n")
            if not (m := re.match(r"\s*([A-Za-z_]\w*)\s*(?:=\s*(.+?))?\s*$", item, re.S)): continue
            if m[2]: last, plus = f"({m[2]})", 0
            else: plus += 1
            found.append((m[1], f"{last}+{plus}", here))
    return found


def read(folders):
    known = defaultdict(set)
    for d in folders:
        for f in [d] if d.is_file() else sorted(d.rglob("*.h")) if d.is_dir() else []:
            for n, v, _ in names(f.read_text(errors="replace")): known[n].add(v)
    return known


def main():
    darwin, linux = read(DARWIN), read(LINUX); asked = wrong = unknown = 0; own = defaultdict(set); files = [f for f in sorted(OURS.rglob("*")) if f.suffix in (".c", ".h", ".S", ".cpp", ".m")]
    for f in files:
        for n, v, _ in names(f.read_text(errors="replace")): own[n].add(v)
    for f in files:
        text = f.read_text(errors="replace"); rows = []
        for n, v, line in names(text):
            if m := re.match(r"(BSD|XNU|DARWIN|LINUX)_(\w+)$", n): rows.append((m[2], value(v, own), line, linux if m[1] == "LINUX" else darwin, n))
        for i, l in enumerate(text.split("\n"), 1):
            if m := re.search(rf"\b({NUMBER})\b\s*(?:\}}?,|:|\))\s*(?://|/\*)\s*(LINUX_|BSD_)?([A-Z][A-Z0-9]*_[A-Z0-9_]+)\b\s*(?:\*/|$|[,;:(])", l): rows.append((m[3], value(m[1], {}), i, linux if m[2] == "LINUX_" else darwin, f"{m[1]} // {m[3]}"))
        for name, v, line, known, said in rows:
            if v is None or name not in known: unknown += 1; continue
            right = {g for w in known[name] if (g := value(w, known)) is not None}
            if not right: unknown += 1; continue
            asked += 1
            if not any((v - g) % (1 << 32) == 0 for g in right): wrong += 1; print(f"{f.relative_to(TREE)}:{line}: {said} is {v:#x}, the headers say {', '.join(f'{g:#x}' for g in sorted(right))}")
    print(f"{asked} numbers asked, {wrong} differ, {unknown} names no header gives a number to"); return wrong > 0


if __name__ == "__main__": sys.exit(main())
