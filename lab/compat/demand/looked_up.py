#!/usr/bin/env python3
"""looked_up.py VERSION: functions of the system that applications look up by name while they run (dlsym), and that Darling lacks. No list of imports has them, so the survey (needs.py, demand.py) can't see them:
Cairo looks up CGFontGetGlyphsForUnichars, and without it every program made with GTK had no text at all (26 December).

Reads the archives in LAB/farm/downloads, one application after another, and keeps what it found in LAB/scratch/looked-up/APP.json (JOBS=1: how many at a time); then compares with the names that VERSION, a folder in
LAB/exp/parts, exports. A name counts if a program file that imports dlsym or its kin has it as a text of its own, it has the form and the prefix of a system function, and no file of the application defines it.
Texts only: nothing is disassembled. Not every such name is real or needed: programs look up what macOS dropped long ago, and go another way when it is missing. A list of leads, by how many applications ask.
Applications that are kept shut are left out."""
import collections, json, os, re, shutil, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab")); OUT = LAB / "scratch/looked-up"; NM = LAB / "swift-compiler/usr/bin/llvm-nm"
PACKAGE = Path(os.path.realpath(LAB / "builds/all95-lab/darling")) / "opt/libexec/darling"
SEALED = Path("/srv/work/intel/lab/factory-next/reconstruction/loop/unseen.json")
FORM = re.compile(rb"_?(?:CG|CT|CF|CA|CV|CM|CI|CS|CC|AX|IO|HID|Sec|SSL|SL[SP]?|SC|LS|UT|Audio|AU|MIDI|VT|MTL|MTK|NS|TIS|TSM|HI|DA|DR|DNSService|SM|FS|MD|QL|PM|ATS|AE|AV|AC|NX|DF[RP]|MR|CPS|CPL|WTF|JS|WK|Wi|Apple|Darwin|coreservices_|"
                  rb"xpc_|os_|pthread_|dispatch_|objc_|_?NSGet|mach_|proc_|sandbox_|responsibility_|csr_|kern|voucher_|notify_|launch_|malloc_|dyld_|_dyld_|sysctl|clock_|libproc|necp_|nw_|sec_|swift_|host_|task_|thread_|vm_)[A-Za-z0-9_]{3,60}")
VERB = (r"(?:Get|Set|Create|Copy|Is|Has|Add|Remove|Register|Unregister|Enable|Disable|Draw|Begin|End|Start|Stop|Open|Close|Post|Make|Perform|Request|Check|Release|Retain|Invalidate|Show|Hide|Order|Move|Update|Load|Find|Lookup|"
        r"Allow|Install|Send|Capture|Convert|Read|Write|Attach|Detach|Wait|Activate|Main|New|Can|Supports|Process|Query|Preflight|Notify)")
CALLED = re.compile(rf"_*(?:CG|SLS|SLPS|CPS|CT|CF|CA|CV|CM|IO|HID|Sec|SSL|SC|LS|UT|Audio|AU|MIDI|VT|MTL|TIS|TSM|HI|DA|SM|FS|MD|QL|PM|AXUI|AXObs|AXVal|AXIsP|AE|MR|DNSService|_NS|_AX)[A-Za-z0-9]*?{VERB}(?:[A-Z0-9][A-Za-z0-9]*)?"
                    r"|_*(?:xpc|os|pthread|dispatch|objc|mach|proc|sandbox|responsibility|csr|voucher|notify|launch|malloc|dyld|nw|necp)_[a-z0-9A-Z]+_[a-z0-9_A-Z]+")  # the form of a function; ALL=1 prints the rest too
LOOKS = (b"_dlsym\0", b"_NSLookupSymbolInImage\0", b"_CFBundleGetFunctionPointerForName\0", b"_CFBundleGetDataPointerForName\0", b"_NSAddressOfSymbol\0")


def halves(data):
    """The processor halves of a program file as pieces of it"""
    if data[:4] == b"\xca\xfe\xba\xbe":
        n = struct.unpack(">I", data[4:8])[0]
        for i in range(min(n, 8)):
            _, _, at, size, _ = struct.unpack(">5I", data[8 + 20 * i:28 + 20 * i]); yield data[at:at + size]
    elif data[:4] == b"\xcf\xfa\xed\xfe": yield data


def texts(half):
    """The texts in its section of texts, and what it exports or defines as far as the table of names says"""
    count, at = struct.unpack("<I", half[16:20])[0], 32; found, own, ask = set(), set(), False
    for _ in range(min(count, 4000)):
        kind, size = struct.unpack("<2I", half[at:at + 8])
        if kind == 0x19:
            for s in range(struct.unpack("<I", half[at + 64:at + 68])[0]):
                p = at + 72 + 80 * s; name = half[p:p + 16].rstrip(b"\0"); length, offset = struct.unpack("<QI", half[p + 40:p + 52])
                if name in (b"__cstring", b"__objc_methname"): (found.update if name == b"__cstring" else own.update)(half[offset:offset + length].split(b"\0"))
        elif kind == 2:
            table, number, names, length = struct.unpack("<4I", half[at + 8:at + 24]); words = half[names:names + length]; ask = any(l in words for l in LOOKS)
            for i in range(min(number, 400000)):
                n, t = struct.unpack("<IB", half[table + 16 * i:table + 16 * i + 5])
                if t & 0x0e and not t & 0xe0: own.add(words[n:words.find(b"\0", n)].lstrip(b"_"))
        at += size
    return found, own, ask


def one(archive):
    app = archive.name.split(".")[0]; out = OUT / f"{app}.json"
    if out.exists(): return
    at = OUT / f"unpack-{app}"; shutil.rmtree(at, ignore_errors=True); at.mkdir(parents=True)
    try:
        subprocess.run([os.environ.get("SEVENZIP", "7zz"), "x", "-y", "-bd", f"-o{at}", str(archive)], stdin=subprocess.DEVNULL, capture_output=True, timeout=300)
        asked, own, files = collections.defaultdict(set), set(), 0
        for dp, _, fs in os.walk(at):
            for f in fs:
                p = Path(dp, f)
                try:
                    if p.is_symlink() or not 4096 < p.stat().st_size < 600_000_000: continue
                    with p.open("rb") as h:
                        if h.read(4) not in (b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe"): continue
                        data = b"" + p.read_bytes()
                    files += 1
                    for half in halves(data):
                        found, mine, ask = texts(half); own |= mine
                        if ask: asked[p.name] |= {t for t in found if FORM.fullmatch(t)}
                        break  # one half says it for both
                except (OSError, struct.error): continue
        names = collections.defaultdict(list)
        for f, ts in asked.items():
            for t in ts:
                if t.lstrip(b"_") not in own: names[t.decode()].append(f)
        out.write_text(json.dumps({"files": files, "names": {n: sorted(w)[:4] for n, w in sorted(names.items())}}))
    except subprocess.TimeoutExpired: out.write_text(json.dumps({"files": 0, "names": {}, "trouble": "unpacking took too long"}))
    finally: shutil.rmtree(at, ignore_errors=True)


def exports(version):
    files = {}
    for root in (PACKAGE, LAB / "exp/parts" / version / "libexec/darling"):
        for d in ("usr/lib", "System/Library", "System/iOSSupport/System/Library"):
            for dp, _, fs in os.walk(root / d):
                for f in fs:
                    p = Path(dp, f)
                    if not p.is_symlink() and p.stat().st_size > 4096 and p.open("rb").read(4) in (b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe"): files[str(p.relative_to(root))] = p
    with ThreadPoolExecutor(3) as pool:
        return set().union(*pool.map(lambda p: set(subprocess.run([str(NM), "-arch", "x86_64", "-gjU", str(p)], capture_output=True, text=True, errors="replace").stdout.split()), files.values()))


def main(version):
    OUT.mkdir(parents=True, exist_ok=True); sealed = set(json.loads(SEALED.read_text())["sealed"]) if SEALED.exists() else set()
    todo = [f for f in sorted((LAB / "farm/downloads").iterdir(), key=lambda f: f.stat().st_size) if f.is_file() and f.name.split(".")[0] not in sealed]
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 1))) as pool: list(pool.map(one, todo))
    have = exports(version); want = collections.defaultdict(dict); apps = 0
    for f in sorted(OUT.glob("*.json")):
        d = json.loads(f.read_text()); apps += bool(d["files"])
        for n, where in d["names"].items():
            if "_" + n not in have and n not in have: want[n][f.stem] = where[0]
    if not os.environ.get("ALL"):
        want = {n: w for n, w in want.items() if CALLED.fullmatch(n) and not re.search("Electron|Chromium|jvm|dxcompiler|qemu", next(iter(w.values())))}  # those have thousands of such words of their own
    rows = sorted(want.items(), key=lambda x: (-len(x[1]), x[0]))
    print(f"{apps} applications, {len(rows)} names looked up that {version} hasn't")
    for n, a in rows[:int(os.environ.get("LINES_SHOWN", 60))]: print(f"{len(a):4} {n:56} {', '.join(f'{x} ({w})' for x, w in list(a.items())[:3])[:110]}")
    (LAB / f"scratch/looked-up-{version}.tsv").write_text("".join(f"{len(a)}\t{n}\t{' '.join(a)}\t{next(iter(a.values()))}\n" for n, a in rows))


if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    main(sys.argv[1])
