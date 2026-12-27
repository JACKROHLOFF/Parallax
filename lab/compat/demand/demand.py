"""demand.py NEEDS ROOT [OVER...]: what the surveyed Mac apps (fetch.py's NEEDS/*.json) ask of the system and this Darling lacks, the most wanted first.
ROOT is libexec/darling of a build; files in an OVER folder count before it (built parts laid out the same way). ARCH=arm64|x86_64 picks the half of Darling.
Writes to stdout; TSV=file: every missing name with the apps that want it.

"stops": an app that needs a library or a name that isn't there doesn't start (or, for a function that is bound late, ends at the first call).
"optional": the app says itself that it can do without.
TSV's columns: how many apps, library|name|optional, the library, the name, the apps. FEW=1 adds the names that alone keep an app from being complete (it lacks one or two), readable."""
import collections, functools, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import needs

apps = [json.loads(p.read_text()) for p in sorted(Path(sys.argv[1]).glob("*.json"))]
roots = [Path(p) for p in (*sys.argv[3:], sys.argv[2])]
cpu = needs.ARM if os.environ.get("ARCH", "x86_64") == "arm64" else needs.INTEL


def find(path):
    """The file behind a path of the Mac folder: links are followed inside it, and what is laid over counts first."""
    for _ in range(30):
        done = Path("/")
        parts = Path(path).parts[1:]
        for i, part in enumerate(parts):
            here = done / part
            link = next((r / str(here)[1:] for r in roots if os.path.islink(r / str(here)[1:])), None)
            if link:
                to = os.readlink(link)
                to = next((to[len(str(r)):] for r in roots if to.startswith(str(r) + "/")), to)
                path = os.path.normpath(os.path.join(str(done), to, *parts[i + 1:]))
                break
            done = here
        else:
            return next((r / path[1:] for r in roots if (r / path[1:]).is_file()), None)
    return None


@functools.lru_cache(None)
def exports(path, cpu=cpu):
    """Every name a library hands out, its own and those of the libraries it passes on. None: there is no such library."""
    file = find(path)
    if file is None:
        return None
    half = needs.slices(file).get(cpu)
    if half is None:
        return None
    names = set(half.exports())
    if not names and half.symtab:  # no list of exports: the symbol table has them
        names = {n for n in defined(half)}
    for lib, _, passed_on in half.libs:
        if passed_on and lib != path:
            names |= exports(lib.replace("@rpath/", "/usr/lib/swift/"), cpu) or set()
    return names


def defined(half):
    import struct
    symbols, count, strings, _ = half.symtab
    for strx, kind, _, _, value in struct.iter_unpack("<IBBHQ", half.d[half.o + symbols:half.o + symbols + 16 * count]):
        if kind & 1 and kind & 0x0E and not kind & 0xE0:
            at = half.o + strings + strx
            yield bytes(half.d[at:half.d.find(b"\0", at)]).decode("utf-8", "replace")


def only_arm(lib, name):
    """The needs come from an app's Apple Silicon half (needs.py), and some names exist on macOS only there: half floats, the literal protocol's 64-bit form (Intel has the 80-bit one), Security's $LEGACYMAC names
    (SecExports.exp-in), and whatever Darling's own Apple Silicon half of the library has. The Intel half lacks nothing without them."""
    return cpu == needs.INTEL and (name.endswith("$LEGACYMAC") or "s7Float16V" in name or name.startswith("_$ss33_ExpressibleByBuiltinFloatLiteral") or name in (exports(lib, needs.ARM) or ()))


short = lambda lib: Path(lib).name.removesuffix(".dylib")
total = sum(a["installs"] for a in apps)
no_lib, no_name, optional = (collections.defaultdict(set) for _ in range(3))
state = {}
for a in apps:
    stops = 0
    for lib in a["libs"]:
        if exports(lib) is None:
            no_lib[lib].add(a["token"])
            stops += 1
    for lib in a["missing_ok"]:
        if exports(lib) is None:
            optional[f"({short(lib)})"].add(a["token"])
    for kind, into in (("hard", no_name), ("weak", optional)):
        for lib, names in a[kind].items():
            have = exports(lib)
            if have is None:
                continue
            for n in names:
                if n not in have and n != "dyld_stub_binder" and not only_arm(lib, n):
                    into[f"{short(lib)}\t{n}"].add(a["token"])
                    stops += kind == "hard"
    state[a["token"]] = stops
weight = {a["token"]: a["installs"] for a in apps}


def table(title, found, n):
    rows = sorted(found.items(), key=lambda kv: (-len(kv[1]), -sum(weight[t] for t in kv[1]), kv[0]))
    print(f"\n{title}: {len(rows)}")
    for name, who in rows[:n]:
        print(f"{len(who):4}  {name}\t{' '.join(sorted(who, key=weight.get, reverse=True)[:5])}")


print(f"{len(apps)} apps, {total} installs in 90 days; Darling's {os.environ.get('ARCH', 'x86_64')} half")
print(f"nothing missing: {sum(not s for s in state.values())}; 1 to 5 things: {sum(0 < s < 6 for s in state.values())}; more: {sum(s > 5 for s in state.values())}")
table("Libraries that aren't there", no_lib, 60)
by_lib = collections.defaultdict(set)
count = collections.Counter()
for key, who in no_name.items():
    by_lib[key.split("\t")[0]] |= who
    count[key.split("\t")[0]] += 1
print("\nMissing names by library")
for lib in sorted(by_lib, key=lambda k: (-len(by_lib[k]), k))[:50]:
    print(f"{len(by_lib[lib]):4} apps {count[lib]:5} names  {lib}")
plain = {k: v for k, v in no_name.items() if not k.split("\t")[0].startswith(("libswift", "SwiftUI"))}
table("Names that stop an app (without Swift's own libraries and SwiftUI)", plain, int(os.environ.get("ROWS", "120")))
table("Names of Swift's libraries and SwiftUI", {k: v for k, v in no_name.items() if k not in plain}, 60)
table("Optional", optional, 40)
print("\nClosest to starting")
for t, s in sorted(state.items(), key=lambda kv: (kv[1], -weight[kv[0]])):
    if 0 < s < 12:
        a = next(x for x in apps if x["token"] == t)
        lacks = [short(l) + " (library)" for l in a["libs"] if exports(l) is None] + [n for l, ns in a["hard"].items() if exports(l) is not None for n in ns if n not in exports(l)]
        print(f"{s:4}  {t}: {', '.join(lacks[:6])}")
if os.environ.get("TSV"):
    with open(os.environ["TSV"], "w") as f:
        for kind, found in (("library", no_lib), ("name", no_name), ("optional", optional)):
            for name, who in sorted(found.items(), key=lambda kv: -len(kv[1])):
                f.write(f"{len(who)}\t{kind}\t{name}\t{' '.join(sorted(who))}\n")
if os.environ.get("FEW"):  # the cheapest gain: names whose applications lack nothing else, or one thing more
    import subprocess
    lacks = collections.defaultdict(list)
    for name, who in no_name.items():
        for t in who:
            lacks[t].append(name)
    without = {t for who in no_lib.values() for t in who}
    by = collections.defaultdict(set)
    for t, names in lacks.items():
        if len(names) <= 2 and t not in without:
            for n in names:
                by[n].add(t)
    rows = sorted(by.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    plain = [n.split("\t")[1] for n, _ in rows]
    tool = Path(os.environ.get("LAB", "/srv/lab")) / "swift-compiler/usr/bin/swift-demangle"
    if tool.is_file():
        plain = subprocess.run([str(tool), "-compact"], input="\n".join(n[1:] if n.startswith("_$s") else n for n in plain), capture_output=True, text=True).stdout.split("\n")
    print(f"\nLack one or two names and no library: {len({t for who in by.values() for t in who})} apps, {len(rows)} names")
    for (name, who), text in zip(rows, plain):
        print(f"{len(who):4}  {name.split(chr(9))[0]}: {text[:150]}\t{' '.join(sorted(who, key=weight.get, reverse=True)[:4])}")
