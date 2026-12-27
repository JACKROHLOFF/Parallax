"""names.py: which library of Darling exports a name. index(ARCH) reads all of them (the nightly's, then ours over them), keeps what it read in LAB/factory/names-ARCH.json, and reads again only what changed.

  python3 names.py NAME...    where each name is; a name nobody has is printed with "nobody"."""
import bisect, json, os, re, struct, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab"))
PARTS = Path(os.environ.get("PARTS") or LAB / "parts-dev")
NIGHTLY = Path(os.environ.get("NIGHTLY") or LAB / "builds/official-darling/opt/libexec/darling")
NM = next(iter(sorted((LAB / "swift-compiler/usr/bin").glob("llvm-nm"))), Path("nm"))
LOCK = threading.Lock()
MAGIC = {b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbf"}


def libraries():
    """{install path: file}, ours before the nightly's"""
    found = {}
    for root in (NIGHTLY, PARTS / "libexec/darling"):
        for folder in ("usr/lib", "System/Library/Frameworks", "System/Library/PrivateFrameworks", "System/iOSSupport"):
            for here, folders, files in os.walk(root / folder):
                for f in files:
                    p = Path(here) / f
                    if p.is_symlink() or p.suffix in (".new", ".a", ".h", ".plist", ".nib", ".png", ".tiff", ".strings", ".svg", ".car", ".metallib"):
                        continue
                    try:
                        with open(p, "rb") as o:
                            if o.read(4) not in MAGIC:
                                continue
                    except OSError:
                        continue
                    found["/" + str(p.relative_to(root))] = p
    return found


def real(path, there):
    """The install path in THERE that a path stands for: through links, ours before the nightly's"""
    for root in (PARTS / "libexec/darling", NIGHTLY):
        at = path
        for _ in range(8):  # the links are Darling's own: "/usr/lib/x" means the one inside
            p, done = root, True
            parts = Path(at).parts[1:]
            for i, part in enumerate(parts):
                p = p / part
                if p.is_symlink():
                    to = os.readlink(p)
                    at = os.path.normpath(os.path.join(to if to.startswith("/") else "/" + str(p.parent.relative_to(root)) + "/" + to, *parts[i + 1:]))
                    done = False
                    break
            if done:
                break
        if at in there:
            return at
    return None


def exports(binary, arch):
    out = subprocess.run([str(NM), "--defined-only", "-g", "-j", f"--arch={arch}", str(binary)], capture_output=True, text=True).stdout.split()
    return sorted(set(out))


HELD = {}


def hold(arch):
    """From now on, and in every process that is forked from this one, the libraries count as they are now; without it each index() looks at all of them again"""
    HELD.clear()
    there = read(arch)
    HELD[arch] = there, owners(arch)


def index(arch):
    if arch in HELD: return HELD[arch][0]
    with LOCK:
        return read(arch)


def read(arch):
    cache = LAB / f"factory/names-{arch}.json"
    cache.parent.mkdir(parents=True, exist_ok=True)
    old = json.loads(cache.read_text()) if cache.exists() else {}
    now = libraries()
    todo = [(k, p) for k, p in now.items() if k not in old or old[k]["stamp"] != [p.stat().st_mtime_ns, p.stat().st_size]]
    with ThreadPoolExecutor(8) as pool:
        for (k, p), names in zip(todo, pool.map(lambda x: exports(x[1], arch), todo)):
            old[k] = {"stamp": [p.stat().st_mtime_ns, p.stat().st_size], "names": names}
    old = {k: v for k, v in old.items() if k in now}
    if todo:
        new = cache.with_suffix(f".{os.getpid()}.new")
        new.write_text(json.dumps(old))
        new.replace(cache)
    return {k: (now[k], v["names"]) for k, v in old.items()}


def reexports(path, arch):
    out = subprocess.run([str(NM.with_name("llvm-objdump")), "--macho", f"--arch={arch}", "--private-headers", str(path)], capture_output=True, text=True).stdout
    return re.findall(r"cmd LC_REEXPORT_DYLIB\n\s*cmdsize \d+\n\s*name (\S+)", out)


def whole(lib, there, arch, cache=None, seen=()):
    """The names that a program finds under this install path, with what the library passes on; None if there is no such library. THERE: index(arch)"""
    cache = {} if cache is None else cache
    if lib in cache:
        return cache[lib]
    at = lib if lib in there else real(lib, there)
    if at is None or lib in seen:
        return None
    got = set(there[at][1])
    for r in reexports(there[at][0], arch):
        got |= whole(r, there, arch, cache, (*seen, lib)) or set()
    cache[lib] = got
    return got


PREFIX = re.compile(r"^(?:(?:type metadata accessor|type metadata|nominal type descriptor|protocol descriptor|property descriptor|method descriptor|enum case|class metadata base offset|metaclass|value witness table|full type metadata|"
                    r"opaque type descriptor|associated type descriptor|type metadata completion function|type metadata instantiation cache|metadata instantiation cache|default associated type witness table|base conformance descriptor|"
                    r"generic type metadata pattern|method lookup function|dispatch thunk|async function pointer|default argument \d+|variable initialization expression|associated conformance descriptor|reabstraction thunk helper|"
                    r"closure #\d+ (?:\([^)]*\) )*(?:in)?|implicit closure #\d+ (?:\([^)]*\) )*(?:in)?|one-time initialization function|one-time initialization token|outlined [\w ]+|suspend resume partial function|await resume partial function|specialized|generic specialization <[^>]*>|"
                    r"nominal type descriptor runtime record|protocol requirements base descriptor|module descriptor|merged|partial apply forwarder|@objc|coro function pointer|back deployment thunk|back deployment fallback) (?:for |to |of |in )?|<<opaque return type of |merged |static |class )")


def demangled(names):
    """{mangled: what it says}"""
    names = [n for n in names if "$s" in n or "$S" in n]
    out = subprocess.run([str(NM.with_name("swift-demangle")), "--compact"], input="\n".join(names), capture_output=True, text=True).stdout.split("\n")
    return dict(zip(names, out))


def entity(text):
    """What a demangled name belongs to: (path without the module, member or None, argument labels or None). Descriptors, thunks and accessors count for the declaration that they belong to."""
    text = re.sub(r"\(([^()\s]+) in _[0-9A-F]+\)", r"\1", text)  # private to a file
    while m := PREFIX.match(text):
        text = text[m.end():]
    text = re.sub(r"^protocol (?:conformance descriptor|witness table) for ", "", text).split(" : ")[0] if text.startswith("protocol ") else text
    text = re.sub(r"\(extension in [\w.]+\):", "", text)
    path, i, depth, word, labels = [], 0, 0, "", None
    while i < len(text):
        c = text[i]
        if c == "<" and not (word == "" and re.match(r"<[=<]?\s*(?:infix|\()", text[i:])):
            d = 0
            while i < len(text):
                d += (text[i] == "<") - (text[i] == ">" and text[i - 1] != "-")
                i += 1
                if not d:
                    break
            continue
        if c == "(":
            d, start = 0, i
            while i < len(text):
                d += (text[i] in "([{") - (text[i] in ")]}")
                i += 1
                if not d:
                    break
            inside = text[start + 1:i - 1]
            args, d, one = [], 0, ""
            for n, x in enumerate(inside):
                d += (x in "([{<") - (x in ")]}" or x == ">" and inside[n - 1] != "-")
                if x == "," and not d:
                    args.append(one)
                    one = ""
                else:
                    one += x
            args = [a.strip() for a in [*args, one] if a.strip()]
            labels = tuple((m[1] if (m := re.match(r"(\w+): ", a)) else "_") for a in args)
            break
        if c == "." and word:
            path.append(word)
            word = ""
        elif c == " " and text[i:i + 3] in (" : ", " ->", " in"):
            break
        else:
            word += c
        i += 1
    path.append(word.strip())
    if path[-1] in ("getter", "setter", "modify", "read", "unsafeMutableAddressor", "unsafeAddressor", "modify2", "read2") and len(path) > 1:
        path.pop()
    path = [{"__allocating_init": "init", "__deallocating_deinit": "deinit", "__isolated_deallocating_deinit": "deinit"}.get(p) or re.sub(r"^`|`$", "", re.sub(r" (?:infix|prefix|postfix)$", "", p)) for p in path if p]
    return tuple(path[1:]), labels


def users(obj, wanted):
    """Which symbols of an object file (64-bit Mach-O) refer to which of the WANTED names: {name: {symbol}}, out of its relocations. A name that only stands in a table without names of its own (classes that are
    asked for by name) counts for the functions that read that place of the table."""
    b = Path(obj).read_bytes()
    arm = struct.unpack_from("<I", b, 4)[0] == 0x0100000C
    count, at, sections, table = struct.unpack_from("<I", b, 16)[0], 32, [], None
    for _ in range(count):
        cmd, size = struct.unpack_from("<II", b, at)
        if cmd == 0x19:  # segment
            for i in range(struct.unpack_from("<I", b, at + 64)[0]):
                addr, length, offset, _, reloff, nreloc = struct.unpack_from("<QQIIII", b, at + 72 + 80 * i + 32)
                sections.append((addr, length, offset, reloff, nreloc))
        elif cmd == 2:
            table = struct.unpack_from("<IIII", b, at + 8)
        at += size
    symoff, nsyms, stroff, _ = table
    symbols, places, value_of = [], {}, {}
    for i in range(nsyms):
        strx, kind, sect, _, value = struct.unpack_from("<IBBHQ", b, symoff + 16 * i)
        name = b[stroff + strx:b.index(b"\0", stroff + strx)].decode(errors="replace")
        symbols.append(name)
        if kind & 0x0e == 0x0e and not kind & 0xe0:
            value_of[i] = value
            if not name.startswith("ltmp"):
                places.setdefault(sect, []).append((value, name))
    for v in places.values():
        v.sort()
    begin = {n: [v for v, _ in p] for n, p in places.items()}
    def at_home(n, address):
        """The symbol that an address in section n belongs to"""
        k = bisect.bisect_right(begin.get(n, []), address) - 1
        return places[n][k][1] if k >= 0 else None
    out, wanted, nameless, reads = {}, set(wanted), {}, []
    for n, (addr, length, offset, reloff, nreloc) in enumerate(sections, 1):
        addend = 0
        for i in range(nreloc):
            where, rest = struct.unpack_from("<iI", b, reloff + 8 * i)
            number, extern, kind = rest & 0xffffff, rest >> 27 & 1, rest >> 28
            if arm and kind == 10:  # belongs to the next one
                addend = number - (1 << 24) if number & 0x800000 else number
                continue
            if extern and symbols[number] in wanted:
                home = at_home(n, addr + where)
                if home and "$s" in home:
                    out.setdefault(symbols[number], set()).add(home)
                else:  # "l_OBJC_CLASS_REF_$_X"
                    nameless.setdefault(addr + where, set()).add(symbols[number])
            elif extern and number in value_of:
                inside = addend if arm else struct.unpack_from("<i", b, offset + where)[0] if rest >> 25 & 3 == 2 else 0
                reads.append((value_of[number] + inside, n, addr + where))
            elif not extern and not arm and rest >> 25 & 3 == 2:
                reads.append((addr + where + 4 + struct.unpack_from("<i", b, offset + where)[0], n, addr + where))
            addend = 0
    for target, n, address in reads:
        if target in nameless and (home := at_home(n, address)):
            for name in nameless[target]:
                out.setdefault(name, set()).add(home)
    return out


LOADS = {0xc: "load", 0x80000018: "weak", 0x8000001f: "reexport", 0x80000023: "upward", 0x20: "lazy"}


def loads(path, arch):
    """((how, install path)...) of the libraries that a library loads"""
    return commands(str(path), arch, os.stat(path).st_mtime_ns)


@lru_cache(None)
def commands(path, arch, when):
    b, at = Path(path).read_bytes(), 0
    if b[:4] == b"\xca\xfe\xba\xbe":
        for k in range(struct.unpack(">I", b[4:8])[0]):
            cpu, _, off, _, _ = struct.unpack(">5I", b[8 + 20 * k:28 + 20 * k])
            if cpu == {"arm64": 0x100000c, "x86_64": 0x1000007}[arch]: at = off
    if b[at:at + 4] != b"\xcf\xfa\xed\xfe": return ()
    out, q = [], at + 32
    for _ in range(struct.unpack("<I", b[at + 16:at + 20])[0]):
        cmd, size = struct.unpack("<II", b[q:q + 8])
        if cmd in LOADS: out.append((LOADS[cmd], b[q + struct.unpack("<I", b[q + 8:q + 12])[0]:q + size].split(b"\0")[0].decode()))
        q += size
    return tuple(out)


def leads(install, to, arch):
    """Does a library need another, directly or through others?"""
    there, seen, left = index(arch), {install}, [install]
    while left:
        for how, n in loads(there[left.pop()][0], arch):
            n = real(n, there)
            if n == to: return True
            if n and n in there and n not in seen and how != "upward": seen.add(n); left.append(n)
    return False


def owners(arch):
    """{name: [install path]}"""
    if arch in HELD: return HELD[arch][1]
    out = {}
    for k, (p, names) in index(arch).items():
        for n in names:
            out.setdefault(n, []).append(k)
    return out


if __name__ == "__main__":
    who = owners(os.environ.get("ARCH") or {"aarch64": "arm64"}.get(os.uname().machine, "x86_64"))
    for n in sys.argv[1:]:
        print(n, *who.get(n, ["nobody"]))
