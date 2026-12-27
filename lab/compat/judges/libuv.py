#!/usr/bin/env python3
"""libuv.py build | run VERSION [PATTERN] | show VERSION [BASE]: the tests of libuv, asked of Darling.

Why: a project whose tests pass on macOS describes macOS. libuv (MIT) runs its some 480 tests on macOS with every change, and it is the ground on which every Electron and Node application stands: files, watching files,
pipes, sockets, processes, signals, threads, terminals. Its macOS part (kqueue, FSEvents, posix_spawn) is built here with the same compiler as our other test programs, and each test runs alone.
Fetch it into LAB/suites/libuv. Nothing of it goes into Darling. conformance.py has the machinery."""
import json, os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import conformance as posix

LAB = posix.LAB; UV = LAB / "suites/libuv"
MAIN = """#include <libgen.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#define WHERE "/tmp/uv-fixtures"
int uv_tests_main(int argc, char **argv);
/* The name of the program is the name of the test: uv--NAME-x86_64 */
int main(int argc, char **argv) {
  static char name[256];
  char *at, *words[3] = {argv[0], name, 0};
  setenv("UV_RUN_AS_ROOT", "1", 1);
  /* the tests look for test/fixtures where they are started */
  static const char *const need[][2] = {{"test/fixtures/empty_file", ""}, {"test/fixtures/one_file/one_file", ""}, {"test/fixtures/lorem_ipsum.txt", LOREM}, {"test/fixtures/load_error.node", "foobar\\n"}};
  if (argc == 1 && !mkdir(WHERE, 0777) | !chdir(WHERE)) {
    mkdir("test", 0777); mkdir("test/fixtures", 0777); mkdir("test/fixtures/one_file", 0777);
    for (int i = 0; i < 4; i++) { FILE *f = access(need[i][0], F_OK) ? fopen(need[i][0], "w") : 0; if (f) { fputs(need[i][1], f); fclose(f); } }
  }
  if (argc != 1 || !(at = strstr(argv[0], "uv--"))) return uv_tests_main(argc, argv);
  snprintf(name, sizeof name, "%s", at + 4);
  if ((at = strstr(name, "-x86_64"))) *at = 0;
  return uv_tests_main(2, words);
}
"""


def sources(mac):
    text = (UV / "CMakeLists.txt").read_text(); common = sorted((UV / "src").glob("*.c"))
    unix = "async core dl fs getaddrinfo getnameinfo loop loop-watcher pipe poll process random-devurandom signal stream tcp thread tty udp".split() + ("proctitle bsd-ifaddrs kqueue random-getentropy darwin-proctitle darwin fsevents" if mac else "linux procfs-exepath proctitle random-getrandom random-sysctl-linux").split()
    # the tests as CMake lists them, without the runner for Windows
    tests = sorted(set(re.findall(r"\btest/((?:test|echo|blackhole|run-tests|runner)[\w-]*\.c)", text)) - {"runner-win.c"})
    return [f for f in common if f.exists()] + [UV / f"src/unix/{u}.c" for u in unix if (UV / f"src/unix/{u}.c").exists()] + [UV / "test" / t for t in tests]


def make(mac):
    out = LAB / "cache/uv" / ("mac" if mac else "here"); shutil.rmtree(out, ignore_errors=True); (out / "o").mkdir(parents=True); own = out / "main.c"; own.write_text("#define LOREM " + json.dumps((UV / "test/fixtures/lorem_ipsum.txt").read_text()) + "\n" + MAIN); sdk = LAB / "src/darling-work/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk"
    flags = ["-O1", "-g0", "-w", "-I", str(UV / "include"), "-I", str(UV / "src")] + (["-D_DARWIN_UNLIMITED_SELECT=1", "-D_DARWIN_USE_64_BIT_INODE=1"] if mac else ["-D_GNU_SOURCE", "-D_POSIX_C_SOURCE=200112"])
    cc = [posix.CLANG, "--target=x86_64-apple-macos11", "-isysroot", str(sdk), "-nostdinc", "-isystem", posix.RES, "-isystem", str(sdk / "usr/include"), "-F", str(sdk / "System/Library/Frameworks")] if mac else ["cc"]
    def one(f):
        o = out / "o" / f"{f.parent.name}-{f.stem}.o"; r = subprocess.run([*cc, *flags, *(["-Dmain=uv_tests_main"] if f.name == "run-tests.c" else []), "-c", str(f), "-o", str(o)], capture_output=True, text=True)
        if r.returncode: print("DOESN'T BUILD", f.name, *[l[-200:] for l in r.stderr.split("\n") if "error:" in l][:3], sep="\n  ")
        return o if not r.returncode else None
    with ThreadPoolExecutor(4) as pool: objects = [o for o in pool.map(one, [own, *sources(mac)]) if o]
    program, library = out / "uv", out / "libuv.a"  # as a library: some tests bring their own copy of a source file, and then that one counts
    subprocess.run([str(LAB / "swift-compiler/usr/bin/llvm-ar"), "rcs", *(["--format=darwin"] if mac else []), str(library), *[str(o) for o in objects if o.name.startswith(("src-", "unix-"))]], check=True); objects = [o for o in objects if not o.name.startswith(("src-", "unix-"))] + [library]
    if mac: r = subprocess.run([posix.LD, "-w", "-arch", "x86_64", "-platform_version", "macos", "11.0", "26.0", "-syslibroot", str(posix.ROOT), "-undefined", "dynamic_lookup", "-lSystem", *map(str, objects), "-o", str(program)], capture_output=True, text=True)
    else: r = subprocess.run(["cc", *map(str, objects), "-o", str(program), "-lpthread", "-ldl", "-lm", "-lutil", "-lrt"], capture_output=True, text=True)
    print("mac" if mac else "here", len(objects), "objects", r.stderr[-1500:]); shutil.rmtree(out / "o"); return program


def build():
    here = make(False); mac = make(True); names = subprocess.run([str(here), "--list"], env={**os.environ, "UV_RUN_AS_ROOT": "1"}, capture_output=True, text=True).stdout.split("\n")  # a line is a test, and after it in brackets the helpers that it wants
    names = sorted({l.split()[0] for l in names if l.strip() and re.match(r"\w+( |$)", l.strip())}); print(len(names), "tests")
    for d in (posix.MAC, posix.HERE): shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    for n in names: os.link(mac, posix.MAC / f"uv--{n}-x86_64"); os.link(here, posix.HERE / f"uv--{n}")


if __name__ == "__main__":
    posix.setup(LAB / "cache/uv"); {"build": build, "run": posix.run, "show": posix.show, "here": posix.here}[sys.argv[1]](*sys.argv[2:])
