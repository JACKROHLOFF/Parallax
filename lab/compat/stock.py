"""stock.py TESTS OUTPUT.tsv [ARCH...]: run Darling's own guest tests on genuine macOS, built by the same recipe as mac-suite/suite/guest_build.sh.

TESTS is a folder made by get_tests.sh. The table has the columns of tools/alltests.py: test, result, exit code, seconds, last lines of output;
result is ok, FAIL, or NOT BUILT (private or Darling-only interfaces). A test that fails runs twice more, alone: "ok/FAIL/ok" in the last
column says that it doesn't always end the same way. ONLY=pattern of names, NAMES=file with one PART--NAME per line, WORKERS=3."""
import os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LIMIT = float(os.environ.get("TEST_LIMIT") or 20)
WORK = Path(os.environ.get("RUNNER_TEMP") or "/tmp") / "stock"


def sources(folder):
    names = set(Path(os.environ["NAMES"]).read_text().split()) if os.environ.get("NAMES") else None
    skip = set((Path(__file__).resolve().parent.parent / "mac-suite/suite/alltests-skip.txt").read_text().split("\n"))
    for part in ("cocotron", "foundation", "corefoundation"):
        for f in sorted((folder / part / "tests").iterdir()):
            name = f"{part}--{f.stem}"
            if f.suffix in (".c", ".m") and re.search(os.environ.get("ONLY", ""), name) and name not in skip and (names is None or name in names):
                yield name, f


def frameworks(text):
    named = re.findall(r"-framework ([A-Za-z]+)", "\n".join(l for l in text.splitlines() if re.search(r"[Bb]uild:.*clang", l)))
    named += re.findall(r"^#(?:import|include) <([A-Z][A-Za-z]*)/", text, re.M)
    sdk = Path(SDK)
    return [w for w in dict.fromkeys(named) if (sdk / f"System/Library/Frameworks/{w}.framework").is_dir()]


def build(job):
    name, f, arch = job
    out = WORK / arch / name
    out.parent.mkdir(parents=True, exist_ok=True)
    text = f.read_text(errors="replace")
    libs = ["-lSystem"] + [x for w in frameworks(text) for x in ("-framework", w)]
    if f.suffix == ".m":
        libs += ["-lobjc", "-framework", "Foundation", "-framework", "CoreFoundation"]
    arc = ["-fobjc-arc"] if f.name == "nsstring-transforms-date-now.m" and "Build with -fobjc-arc" in text else []
    said = ""
    # The guest recipe has neither ARC nor a module cache. The cache only saves time: whatever doesn't build with it is built without.
    for extra in (["-fmodules", f"-fmodules-cache-path={WORK}/modules", "-Wno-error"], []):
        r = subprocess.run([CLANG, f"--target={arch}-apple-macos11", "-isysroot", SDK, "-O1", "-w", "-fblocks", *arc, *extra, "-c", str(f), "-o", f"{out}.o"],
                           capture_output=True, text=True, errors="replace")
        said = r.stderr
        if r.returncode == 0:
            break
    else:
        return name, arch, None, said
    # The same marks in the program as in the guest's: built for macOS 11 with the SDK of macOS 11.
    r = subprocess.run([LD, "-w", "-arch", arch, "-platform_version", "macos", "11.0", "11.0", "-syslibroot", SDK, "-undefined", "dynamic_lookup",
                        *libs, f"{out}.o", "-o", str(out)], capture_output=True, text=True, errors="replace")
    Path(f"{out}.o").unlink()
    return name, arch, (out if r.returncode == 0 else None), r.stderr


def run(program):
    begin = time.monotonic()
    with open(f"{program}.said", "w+b") as said:
        job = subprocess.Popen([str(program)], cwd="/", stdin=subprocess.DEVNULL, stdout=said, stderr=said, start_new_session=True)
        try:
            code = job.wait(LIMIT)
        except subprocess.TimeoutExpired:
            code = "no end"
        try:
            os.killpg(job.pid, 9)
        except (ProcessLookupError, PermissionError):
            pass
        job.wait()
        said.seek(0)
        lines = said.read().decode(errors="replace").strip().splitlines()
    Path(f"{program}.said").unlink()
    return code, time.monotonic() - begin, " | ".join(l.strip() for l in (lines[-1:] if code == 0 else lines[-8:]))[-900:].replace("\t", " ")


def main():
    global CLANG, LD, SDK
    tool = lambda *a: subprocess.run(["xcrun", *a], capture_output=True, text=True, check=True).stdout.strip()
    CLANG, LD, SDK = tool("-f", "clang"), tool("-f", "ld"), tool("--show-sdk-path")
    folder, output, *archs = sys.argv[1:]
    workers = int(os.environ.get("WORKERS") or os.cpu_count() or 3)
    jobs = [(n, f, a) for a in archs or ["arm64"] for n, f in sources(Path(folder))]
    begin = time.monotonic()
    with ThreadPoolExecutor(workers) as pool:
        built = list(pool.map(build, jobs))
    print(f"{len(jobs)} tests, {sum(b[2] is None for b in built)} don't build, {time.monotonic() - begin:.0f} s", flush=True)
    rows = {}
    begin = time.monotonic()
    ready = [b for b in built if b[2]]
    with ThreadPoolExecutor(workers) as pool:
        for (name, arch, program, _), (code, seconds, said) in zip(ready, pool.map(lambda b: run(b[2]), ready)):
            rows[name, arch] = ["ok" if code == 0 else "FAIL", code, seconds, said]
    print(f"run in {time.monotonic() - begin:.0f} s", flush=True)
    failed = [b for b in ready if rows[b[0], b[1]][0] == "FAIL"]
    stop = time.monotonic() + float(os.environ.get("AGAIN_SECONDS") or 240)
    for name, arch, program, _ in failed:
        row = rows[name, arch]
        if row[1] == "no end" or time.monotonic() > stop:
            continue
        states = [row[0]]
        for _ in range(2):
            code, seconds, said = run(program)
            states.append("ok" if code == 0 else "FAIL")
            if code == 0:
                row[:] = ["ok", code, seconds, said]
        if len(set(states)) > 1:
            row[3] += f" [{'/'.join(states)}]"
    for name, arch, program, said in built:
        if not program:
            rows[name, arch] = ["NOT BUILT", "", 0.0, " | ".join(l.strip() for l in said.splitlines() if "error" in l or "Undefined" in l)[:400].replace("\t", " ")]
    Path(output).write_text("".join(f"{n}-{a}\t{r[0]}\t{r[1]}\t{r[2]:.1f}\t{r[3]}\n" for (n, a), r in sorted(rows.items(), key=lambda x: (x[0][1], x[0][0]))))
    count = lambda s: sum(r[0] == s for r in rows.values())
    print(f"{count('ok')} pass, {count('FAIL')} fail, {count('NOT BUILT')} not built")


main()
