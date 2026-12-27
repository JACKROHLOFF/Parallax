#!/usr/bin/env python3
"""SwiftUI's own tests (OpenSwiftUI/Tests, written for Swift's test library) as Mac programs.

swiftui_tests.py library [ARCH...]          builds SwiftUI once more so that tests see inside it: probes/swiftui-testable/
swiftui_tests.py tests TARGET OUT [ARCH...] stages the tests of a target (such as OpenSwiftUICoreTests) as the module is staged, and
                                            builds a program OUT/TARGET-ARCH. SKIP: a pattern for files to leave out, ONLY_FILES: for files to take.
Run through suite/swiftui_tests.sh, which holds it to its memory and starts the programs."""
import glob, json, os, re, shlex, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
BUILD, OUT = LAB / "devbuild", LAB / "probes/swiftui-testable"
SWIFT, SOURCE = BUILD / "src/external/swift", LAB / "src/darling-work/src/external/OpenSwiftUI"
PARTS = Path(os.environ.get("MACLAB_PARTS") or LAB / "devparts") / "libexec/darling"
ROOT = Path(os.path.realpath(Path(os.environ["BUILD"]) / "darling")) / "opt/libexec/darling"
LLD = sorted(glob.glob("/nix/store/*-lld-2*/bin/ld64.lld"))[-1]
F = "System/Library/Frameworks"

def run(what, args, log):
    with open(log, "w") as f: done = subprocess.run([str(a) for a in args], stdout=f, stderr=subprocess.STDOUT)
    if done.returncode == 0: return True
    text = Path(log).read_text(errors="replace"); errors = [l for l in text.splitlines() if " error: " in l and l.startswith("/")]
    print(f"NOT BUILT {what}: {len(set(errors))} errors, see {log}", *sorted(set(errors), key=errors.index)[:int(os.environ.get('ERRORS') or 25)], *([] if errors else text.splitlines()[-15:]), sep="\n  ", flush=True)
    return False

def compile_command(arch):
    """The command that compiles SwiftUI for this processor, without its sources and outputs."""
    ninja = sorted(glob.glob("/nix/store/*-ninja-1*/bin/ninja"))[-1]
    lines = subprocess.run([ninja, "-C", str(BUILD), "-t", "commands", "src/external/swift/SwiftUI.framework/Versions/A/SwiftUI"], capture_output=True, text=True).stdout.splitlines()
    line = next(l for l in lines if " -module-name SwiftUI " in l and f" -target {arch}-apple-macosx" in l)
    words = shlex.split(line[line.index("&&") + 2:]); words = words[:words.index("&&")] if "&&" in words else words
    sources = [w for w in words if w.endswith(".swift")]; words = [w for w in words if not w.endswith(".swift")]
    for option in ("-output-file-map", "-emit-module-path", "-module-name", "-module-link-name"):
        at = words.index(option); del words[at:at + 2]
    for option in ("-emit-module", "-autolink-force-load"): words.remove(option)
    return ["-Onone" if w == "-O" else w for w in words], sources

def link(arch, out, objects, *more):
    return [LLD, "-w", "-arch", arch, "-platform_version", "macos", "26.0", "26.0", "-syslibroot", PARTS, "-syslibroot", ROOT, "-F", PARTS / F, "-F", ROOT / F,
            *(x for lib in ("usr/lib", "usr/lib/swift") for x in ("-L", PARTS / lib, "-L", ROOT / lib)), "-undefined", "dynamic_lookup", "-lSystem", "-lobjc", "-lc++",
            *("-l" + l for l in "swiftCore swift_Concurrency swiftFoundation swiftObservation swiftSynchronization OpenAttributeGraph OpenRenderBox OpenObservation Logging".split()),
            *(x for w in "AppKit Foundation CoreFoundation Combine CoreGraphics CoreText QuartzCore".split() for x in ("-framework", w)), *more, *objects, BUILD / "src/external/compiler-rt/lib/builtins/libclang_rt.osx.a", "-o", out]

def library(arch):
    out = OUT / arch; shutil.rmtree(out, ignore_errors=True); (out / "objects").mkdir(parents=True)
    words, sources = compile_command(arch); objects = [out / "objects" / f"{i}.o" for i in range(len(sources))]
    (out / "map.json").write_text(json.dumps({"": {"swift-dependencies": str(out / "objects/all.swiftdeps")}, **{s: {"object": str(o)} for s, o in zip(sources, objects)}}))
    (out / "sources").write_text("\n".join(sources))
    if not run(f"SwiftUI {arch}", [*words, "-enable-testing", "-module-name", "SwiftUI", "-output-file-map", out / "map.json", "-emit-module", "-emit-module-path", out / "SwiftUI.swiftmodule", f"@{out}/sources"], out / "log"): return None
    shims = [p for group in ("SwiftUI", "SwiftUIModular") for p in sorted((SWIFT / "openswiftui-objects" / group / arch).glob("*.o"))]
    binary = out / "SwiftUI"
    ok = run(f"SwiftUI's library {arch}", link(arch, binary, [*objects, *shims], "-dylib", "-install_name", f"/{F}/SwiftUI.framework/Versions/A/SwiftUI", *(x for w in ("Metal", "UniformTypeIdentifiers", "Symbols", "Security") for x in ("-framework", w)), *("-lswift" + o for o in "AppKit CoreFoundation CoreGraphics CoreText Darwin Dispatch ObjectiveC UniformTypeIdentifiers os".split()), "-reexport_framework", "CoreTransferable"), out / "link")
    shutil.rmtree(out / "objects"); return binary if ok else None

def lay(binaries):
    """The parts with this library in place of the usual one."""
    parts = OUT / "parts"
    if parts.exists(): subprocess.run(["chmod", "-R", "u+w", parts]); shutil.rmtree(parts)
    subprocess.run(["cp", "-a", "--reflink=auto", PARTS.parent.parent, parts], check=True)
    place = parts / "libexec/darling" / F / "SwiftUI.framework/Versions/A/SwiftUI"; place.unlink()
    subprocess.run([BUILD / "src/external/cctools-port/cctools/misc/lipo", "-create", *binaries, "-output", place], check=True)

IMPORT = re.compile(r"^(\s*(?:@[\w()]+\s+)*(?:public |private |internal |package |fileprivate )?)import\s+(OpenSwiftUICore|OpenSwiftUI|SwiftUI|OpenSwiftUITestsSupport|Numerics|OpenCombine|OpenObservation)\s*$")
NAMES = {"OpenCombine": "Combine", "OpenObservation": "Observation"}

def stage(target, out):
    """The tests as part of a program over the module SwiftUI."""
    shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True); staged, seen = [], set()
    only, skip = os.environ.get("ONLY_FILES"), os.environ.get("SKIP")
    for folder in (SOURCE / "Tests" / target, SOURCE / "Sources/OpenSwiftUITestsSupport"):
        for path in sorted(folder.rglob("*.swift")):
            name = str(path.relative_to(folder)).replace("/", "_")
            if folder.name == target and (only and not re.search(only, str(path)) or skip and re.search(skip, str(path))): continue
            lines = []
            for line in path.read_text().split("\n"):
                if m := IMPORT.match(line):
                    if m[2] in ("OpenSwiftUITestsSupport", "Numerics"): continue
                    line = m[1] + "import " + NAMES.get(m[2], "SwiftUI")
                lines.append(re.sub(r"(?<![\w.])OpenSwiftUI(?:Core)?\.(?=\w)", "SwiftUI.", line))
            (out / name).write_text("\n".join(lines)); staged.append(out / name)
    (out / "Runner.swift").write_text("import Testing\n@main struct Runner { static func main() async { await Testing.__swiftPMEntryPoint() as Never } }\n")
    # What the tests use of the package swift-numerics, and what Darling's Foundation has no Swift name for.
    (out / "Approximately.swift").write_text("""import Foundation
extension NSLocking { func withLock<R>(_ body: () throws -> R) rethrows -> R { lock(); defer { unlock() }; return try body() } }
extension FloatingPoint {
    func isApproximatelyEqual(to other: Self, relativeTolerance: Self = Self.ulpOfOne.squareRoot(), absoluteTolerance: Self = 0) -> Bool {
        self == other || (isFinite && other.isFinite && abs(self - other) <= max(absoluteTolerance, max(abs(self), abs(other)) * relativeTolerance))
    }
    func isApproximatelyEqual(to other: Self, absoluteTolerance: Self) -> Bool { isApproximatelyEqual(to: other, relativeTolerance: 0, absoluteTolerance: absoluteTolerance) }
}
""")
    return [*staged, out / "Runner.swift", out / "Approximately.swift"]

def tests(target, out, arch):
    work = OUT / f"{target}-{arch}"; sources = stage(target, work / "sources"); words, _ = compile_command(arch); t = LAB / "probes/testing" / arch
    words = [w for w in words if w not in ("-no-whole-module-optimization", "-enable-batch-mode", "-enable-library-evolution")]
    command = [words[0], "-I", OUT / arch, "-I", t, *words[1:], "-whole-module-optimization", "-Xcc", f"-I{LAB}/probes/testing/source/_TestingInternals/include", "-plugin-path", LAB / "swift-compiler/usr/lib/swift/host/plugins",
               "-suppress-warnings", "-module-name", target, "-o", work / "tests.o"]
    # Files that do not compile here are left out, by name, so that the others can run.
    left_out = {}
    for _ in range(8):
        with open(work / "log", "w") as log: ok = subprocess.run([str(a) for a in [*command, *sources]], stdout=log, stderr=subprocess.STDOUT).returncode == 0
        if ok: break
        wrong = {}
        for line in (work / "log").read_text(errors="replace").splitlines():
            if m := re.match(r"(/.*?\.swift):(\d+):\d+: error: (.*)", line): wrong.setdefault(Path(m[1]), f"{m[2]}: {m[3]}")
        wrong = {p: why for p, why in wrong.items() if p in sources and p.name not in ("Runner.swift", "Approximately.swift")}
        if not wrong: break
        left_out |= wrong; sources = [s for s in sources if s not in wrong]
    if not ok: return run(f"{target} {arch}", [*command, *sources], work / "log")
    print(f"{target} {arch}: {len(sources) - 2} files, {len(left_out)} left out", *(f"{p.name}:{why}" for p, why in sorted(left_out.items())), sep="\n  ", flush=True)
    ok = ok and run(f"{target}'s program {arch}", link(arch, Path(out) / f"{target}-{arch}", [work / "tests.o", *t.glob("*.o")], OUT / arch / "SwiftUI"), work / "link")
    return ok

if __name__ == "__main__":
    what, *rest = sys.argv[1:]
    if what == "library":
        with ThreadPoolExecutor() as pool: binaries = list(pool.map(library, rest or ["arm64", "x86_64"]))
        if None in binaries: sys.exit(1)
        lay(binaries); print("SwiftUI with its insides open:", ", ".join(rest or ["arm64", "x86_64"]))
    else:
        target, out, *archs = rest; Path(out).mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor() as pool: sys.exit(not all(pool.map(lambda a: tests(target, out, a), archs or ["arm64", "x86_64"])))
