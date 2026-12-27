"""recut.py SOURCE [--write]: our patches made anew against another Darling, after its source was merged into src/darling-work.
SOURCE is the untouched source of that Darling (the store's darling-source-*). Every change between SOURCE and src/darling-work goes to
one patch: to the patch that made this change before (the lines are compared), else to a topic of TOPICS (by file), else to "rest". A
patch whose changes are all in the new Darling disappears. All patches are cut against SOURCE and none changes the same place as
another, so they apply in any order. Before anything is written they are applied to a copy and the result is compared.
Without --write it only tells what would go where; --to FOLDER puts the patches there to look at.
--like FOLDER: the patches made before are the ones in FOLDER, with its modules.json (default: the package's own).
--since NIGHTLY (with --write) also lists anew what the authors changed since their nightly build, whose source NIGHTLY is."""
import collections, datetime, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
LAB = Path(os.environ["LAB"]); REPO = LAB / "src/work/desktop-config"; NEW = (LAB / "src/darling-work").resolve()
PATCHES = REPO / "nixos/darling/patches"; LISTING = REPO / "nixos/darling-upstream.json"; TOPICS = Path(__file__).with_name("topics.json")
clean = lambda b: re.sub(rb"/nix/store/[^/\s\"']+(/bin)?/?", b"", re.sub(rb"\A#!.*\n", b"", b))
# What only a build writes, and the merged SwiftUI itself (stack/bundles/OpenSwiftUI-with-authors.bundle).
SKIP = re.compile(r"src/external/swift/libswift\w+\.dylib|src/external/bootstrap_cmds/.*|src/external/(OpenSwiftUI|OpenRenderBox|OpenAttributeGraph|OpenCoreGraphics|OpenObservation|WebKit|openjdk|perl|ruby|python|python_modules|pyobjc|vim|bind9|BerkeleyDB|Heimdal)/.*|.*\.(orig|rej|pyc)|.*/__pycache__/.*")
RUN = dict(capture_output=True, text=True, encoding="latin-1")


def changed(old, new):
    z = subprocess.run(["git", "diff", "--no-index", "--no-renames", "--name-status", "-z", str(old), str(new)], **RUN).stdout.split("\0")
    for f in sorted({n.replace(f"{new}/", "").replace(f"{old}/", "") for n in z[1::2]}):
        a, b = old / f, new / f
        if SKIP.fullmatch(f):
            continue
        if a.is_file() and b.is_file() and not a.is_symlink() and not b.is_symlink() and clean(a.read_bytes()) == clean(b.read_bytes()):
            continue
        yield f


def pieces(text):
    """The header and the hunks of each file of a patch: {path: (header, [hunk, ...])}"""
    for section in re.split(r"^diff --git ", text, flags=re.M)[1:]:
        head, *hunks = re.split(r"^(?=@@ )", section, flags=re.M)
        path = re.sub(r"^[ab]/", "", re.match(r"(\S+) (\S+)", head)[2])
        yield path, "diff --git " + head, hunks


def plain(text):
    """Nix writes its own paths into the first line of our scripts; those stay out."""
    return re.sub(r"^(\+#!)/nix/store/[^/\n]*/bin/(\w+)", lambda m: m[1] + ("/bin/bash" if m[2] in ("bash", "sh") else "/usr/bin/env " + m[2]), text, flags=re.M)


def lines(hunk):
    return collections.Counter(l[0] + l[1:].strip() for l in hunk.splitlines() if l[:1] in "+-" and len(l[1:].strip()) > 3)


def main():
    old = Path(sys.argv[1]).resolve(); write = "--write" in sys.argv; listing = json.loads(LISTING.read_text())
    modules = sorted({p["module"] for p in listing["patches"]} | {f"src/external/{m}" for m in os.listdir(old / "src/external")}, key=len, reverse=True)
    module = lambda f: next((m for m in modules if m != "." and f.startswith(m + "/")), ".")
    before = collections.defaultdict(dict)
    like = Path(sys.argv[sys.argv.index("--like") + 1]) if "--like" in sys.argv else None
    made = [{"file": n, "module": m} for n, m in json.loads((like / "modules.json").read_text()).items()] if like else listing["patches"]
    for p in made:
        file = (like or PATCHES) / p["file"]
        for path, _, hunks in pieces(file.read_text("latin-1")) if file.exists() else ():
            full = path if p["module"] == "." else f"{p['module']}/{path}"
            before[full][p["file"][:-6]] = sum((lines(h) for h in hunks), collections.Counter())
    named = {p["file"][:-6]: p["module"] for p in made}; called = lambda name, home: f"{name}-{home.split('/')[-1].lower() if home != '.' else 'darling'}"
    topics = json.loads(TOPICS.read_text()); cut = collections.defaultdict(dict); count = collections.Counter(); rest = collections.Counter()
    for f in changed(old, NEW):
        d = subprocess.run(["git", "diff", "--no-index", "--no-renames", "--binary", "--full-index", str(old / f) if os.path.lexists(old / f) else "/dev/null",
                            str(NEW / f) if os.path.lexists(NEW / f) else "/dev/null"], **RUN).stdout
        home = module(f); short = f if home == "." else f[len(home) + 1:]
        d = d.replace(str(old / f)[1:], short).replace(str(NEW / f)[1:], short)
        for _, head, hunks in pieces(d):
            for hunk in hunks or [""]:
                mine = lines(hunk); known = before.get(f, {})
                name, share = max(((n, sum((mine & l).values()) / max(1, sum(mine.values()))) for n, l in known.items()), key=lambda x: x[1], default=("", 0))
                if share < 0.4 and not (len(known) == 1 and share > 0.15):
                    name = next((t["name"] for t in topics if re.match(t["files"], f) and re.search(t.get("text", ""), hunk)), "rest")
                    if name == "rest": rest[f] += len(hunk.splitlines())
                # "pictures" for the module darling would become the file pictures-darling: if there was one by that name already, it is that one
                if named.get(called(name, home)) == home: name = called(name, home)
                name = (name, home); cut[name].setdefault(short, [head]).append(hunk); count[name[0]] += len(hunk.splitlines())
    for n, c in count.most_common(): print(f"{c:7} {n}")
    print("\nrest:", *(f"{c:6} {f}" for f, c in rest.most_common(60 if "-v" not in sys.argv else None)), sep="\n")
    print("\ngone:", *sorted({p["file"][:-6] for p in made} - set(count)))
    trial = Path(tempfile.mkdtemp(dir=LAB / "scratch")); bad = 0; files = []
    homes = collections.Counter(n for n, _ in cut)
    for (name, home), sections in cut.items():
        file = name if homes[name] == 1 else called(name, home)
        text = "".join("".join(parts) for _, parts in sorted(sections.items())); files.append((file, name, home, text))
    twice = [f for f, n in collections.Counter(f[0] for f in files).items() if n > 1]
    if twice: print("SAME FILE NAME TWICE, one would overwrite the other:", *twice); bad += len(twice)
    for f in {f if home == "." else f"{home}/{f}" for (_, home), s in cut.items() for f in s}:
        if os.path.lexists(old / f): (trial / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(old / f, trial / f, follow_symlinks=False)
    subprocess.run(["chmod", "-R", "u+w", str(trial)])
    for file, name, home, text in files:
        (trial / home).mkdir(parents=True, exist_ok=True)
        r = subprocess.run(["git", "apply", "--binary", "--whitespace=nowarn", "-"], input=text, cwd=trial / home, env={**os.environ, "GIT_CEILING_DIRECTORIES": str(LAB / "scratch")}, **RUN)
        if r.returncode: bad += 1; print("DOES NOT APPLY", file, r.stderr[:300])
    for (_, home), s in cut.items():
        for f in s:
            f = f if home == "." else f"{home}/{f}"; a, b = trial / f, NEW / f
            if os.path.lexists(a) != os.path.lexists(b) or (b.is_file() and not b.is_symlink() and a.read_bytes() != b.read_bytes()): bad += 1; print("DIFFERS", f)
    shutil.rmtree(trial); print(len(files), "patches,", bad, "problems")
    if "--to" in sys.argv: # look at them first
        to = Path(sys.argv[sys.argv.index("--to") + 1]); to.mkdir(parents=True, exist_ok=True)
        for old in to.glob("*.patch"): old.unlink()
        for file, _, _, text in files: (to / f"{file}.patch").write_text(plain(text), "latin-1")
        (to / "modules.json").write_text(json.dumps({f"{file}.patch": home for file, _, home, _ in sorted(files)}, indent=1) + "\n")
    if bad or not write: return bool(bad)
    from changed_parts import Build
    built = Build(LAB / "devbuild", NEW) # what has to be built again for each patch
    known = {p["file"][:-6]: p for p in listing["patches"]}; about = {t["name"]: t for t in topics}; out = []
    order = {n: i for i, n in enumerate([*known, *about, "rest"])}
    for p in PATCHES.glob("*.patch"): p.unlink()
    for file, name, home, text in sorted(files, key=lambda x: (order[x[1]], x[0])):
        (PATCHES / f"{file}.patch").write_text(plain(text), "latin-1")
        t = known.get(name) or about.get(name) or {}
        parts = built.listing([f if home == "." else f"{home}/{f}" for f in cut[name, home]])
        # the loader's other half for ARM computers isn't in this build, but the list knew it
        parts = {**{a: b for a, b in t.get("parts", {}).items() if "/mldr/" in a}, **parts}
        out.append({"file": f"{file}.patch", "module": home, "why": t.get("why", "Changes of the lab without a topic yet."), "parts": parts})
    if "--since" in sys.argv: # what Darling's authors changed since the nightly build that the package starts from
        since = set(changed(Path(sys.argv[sys.argv.index("--since") + 1]).resolve(), old))
        listing["newer"].update(date=datetime.date.today().strftime("%Y%m%d"), parts=built.listing(since), files=built.listing(since, True))
    listing["patches"] = out; LISTING.write_text(json.dumps(listing, indent=1, ensure_ascii=False) + "\n"); return False


if __name__ == "__main__":
    sys.exit(main())
