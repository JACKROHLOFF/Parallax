"""The working part of iridium_checks.sh."""
import concurrent.futures
import glob
import os
import pathlib
import re
import shutil
import subprocess
import sys

indium, work = pathlib.Path(os.environ["INDIUM"]), pathlib.Path(os.environ["WORK"])
include = sorted(glob.glob("/nix/store/*llvm-21.1.8-dev/include"))[-1]
library = sorted(glob.glob("/nix/store/*llvm-21.1.8-lib/lib"))[-1]
folders = re.search(r"RUNPATH.*\[(.*)\]", subprocess.run(["readelf", "-d", library + "/libLLVM.so.21.1"], capture_output=True, text=True).stdout)[1]
loader = next(f for f in folders.split(":") if "glibc" in f) + "/ld-linux-x86-64.so.2"
flags = ["-std=c++17", "-O0", "-w", '-DHOST_LLVM_LIBNAME="libLLVM.so.21.1"', f"-I{indium}/include", f"-I{indium}/private-include", "-isystem", include]
shared = [p for d in ("src/iridium", "include/iridium", "private-include/iridium") for p in (indium / d).iterdir()]
text = (indium / "test/CMakeLists.txt").read_text()
sources = dict(re.findall(r"^add_iridium_check\((\S+) (\S+)\)", text, re.M))
tests = {}
for name, command in re.findall(r"add_test\(NAME (\S+)\s+COMMAND\s+(.*?)\)\n", text, re.S):
    words = [w.strip('"') for w in re.findall(r'"[^"]*"|\S+', command)]
    target = next((w for w in words if w in sources), None) or next((m[1] for w in words if (m := re.match(r"\$<TARGET_FILE:(.*)>", w)) and m[1] in sources), None)
    if target:
        tests[name] = (target, words)


def newer(product, inputs):
    return not product.exists() or any(p.stat().st_mtime > product.stat().st_mtime for p in inputs)


def build(source, product, *more):
    if newer(product, [*shared, *source.parent.iterdir()]):
        r = subprocess.run(["clang++", *flags, f"-I{source.parent}", str(source), *more, "-o", str(product)], capture_output=True, text=True)
        if r.returncode:
            return r.stderr[-1500:]


def one(name):
    target, words = tests[name]
    program, start = work / (target + ".bin"), work / target
    # -Bsymbolic-functions would not help: the tests link LLVM and load it as well, which is the same library
    error = build(indium / "test" / sources[target], program, str(work / "spirv.o"), str(work / "dynamic-llvm.o"), f"-L{library}", "-l:libLLVM.so.21.1", "-ldl", "-Wl,--allow-shlib-undefined")
    if error:
        return name, 1, "not built: " + error
    start.write_text(f'#!/bin/bash\nexec "{loader}" --library-path "{library}:{folders}" "{program}" "$@"\n')
    start.chmod(0o755)
    out = work / (name + "-out")
    shutil.rmtree(out, ignore_errors=True)
    values = {"${CMAKE_CURRENT_SOURCE_DIR}": str(indium / "test"), "${CMAKE_CURRENT_BINARY_DIR}": str(work), "${SPIRV_VAL}": shutil.which("spirv-val"), f"$<TARGET_FILE:{target}>": str(start)}
    command = []
    for w in words:
        for a, b in values.items():
            w = w.replace(a, b)
        command.append(str(start) if w == target else w)
    r = subprocess.run(command, capture_output=True, text=True, errors="replace", cwd=work, timeout=300)
    return name, r.returncode, (r.stdout + r.stderr)[-1500:]


for part in ("spirv", "dynamic-llvm"):
    error = build(indium / f"src/iridium/{part}.cpp", work / f"{part}.o", "-c")
    if error:
        sys.exit(error)
bad = 0
names = sys.argv[1:] or list(tests)
with concurrent.futures.ThreadPoolExecutor(3) as pool:
    for name, status, said in pool.map(one, names):
        print("ok  " if not status else "FAIL", name)
        if status or len(names) == 1:
            print("     " + said.strip().replace("\n", "\n     "))
        bad += bool(status)
print(len(names) - bad, "of", len(names), "ok")
sys.exit(bool(bad))
