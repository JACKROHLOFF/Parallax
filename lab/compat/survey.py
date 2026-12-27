"""survey.py OUTPUT [FRAMEWORK...]: what the public headers of this Mac's SDK offer: classes, protocols, methods, properties, functions and
constants by name, with their types and the macOS version that brought them. Runs on genuine macOS only. The full list stays out of the
repository (it is derived from Apple's headers); it only drives the generator, and what gets saved are our own programs and their results.

Lines, separated by tabs: C framework name superclass | I framework class protocol | M framework class +|- selector types |
F framework name types | V framework name type | N framework name value (an enumeration's constant). Last column: introduced;deprecated."""
import ctypes, os, re, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import clang.cindex as ci

tool = lambda *a: subprocess.run(["xcrun", *a], capture_output=True, text=True, check=True).stdout.strip()
SDK = tool("--show-sdk-path")
TOOLCHAIN = Path(tool("-f", "clang")).parent.parent
ci.Config.set_library_file(str(TOOLCHAIN / "lib/libclang.dylib"))
ci.Config.set_compatibility_check(False)
K = ci.CursorKind
SYSTEM = """objc/objc.h objc/runtime.h objc/message.h objc/NSObject.h objc/objc-sync.h objc/objc-exception.h dispatch/dispatch.h os/log.h os/lock.h os/signpost.h xpc/xpc.h
Block.h stdio.h stdlib.h string.h strings.h math.h complex.h fenv.h time.h wchar.h wctype.h ctype.h locale.h xlocale.h errno.h signal.h setjmp.h pthread.h sched.h semaphore.h unistd.h
fcntl.h dirent.h glob.h fnmatch.h regex.h ftw.h fts.h getopt.h libgen.h spawn.h poll.h pwd.h grp.h netdb.h ifaddrs.h arpa/inet.h net/if.h netinet/in.h netinet/tcp.h sys/stat.h sys/mman.h
sys/socket.h sys/sysctl.h sys/time.h sys/resource.h sys/wait.h sys/event.h sys/xattr.h sys/acl.h sys/attr.h sys/mount.h sys/param.h sys/ioctl.h sys/un.h sys/uio.h sys/select.h sys/random.h
mach/mach.h mach/mach_time.h mach-o/dyld.h mach-o/loader.h mach-o/getsect.h dlfcn.h execinfo.h libproc.h malloc/malloc.h notify.h uuid/uuid.h copyfile.h removefile.h sandbox.h syslog.h
iconv.h zlib.h bzlib.h sqlite3.h libxml/parser.h libxml/tree.h libxml/xpath.h curl/curl.h compression.h CommonCrypto/CommonCrypto.h simd/simd.h stdatomic.h libkern/OSAtomic.h util.h crt_externs.h""".split()


class Version(ctypes.Structure):
    _fields_ = [("major", ctypes.c_int), ("minor", ctypes.c_int), ("patch", ctypes.c_int)]


class Availability(ctypes.Structure):
    _fields_ = [("platform", ci._CXString), ("introduced", Version), ("deprecated", Version), ("obsoleted", Version), ("unavailable", ctypes.c_int), ("message", ci._CXString)]


def when(cursor):
    lib, some = ci.conf.lib, (Availability * 12)()
    always_dep, always_un = ctypes.c_int(), ctypes.c_int()
    n = lib.clang_getCursorPlatformAvailability(cursor, ctypes.byref(always_dep), None, ctypes.byref(always_un), None, some, 12)
    if always_un.value:
        return None
    for a in some[:min(n, 12)]:
        name = lib.clang_getCString(a.platform)
        if name in (b"macos", "macos"):
            if a.unavailable:
                return None
            text = lambda v: "" if v.major < 0 else f"{v.major}.{max(v.minor, 0)}"
            return f"{text(a.introduced)};{text(a.deprecated)}"
    return ";always" if always_dep.value else ";"


def spelled(t):
    return re.sub(r"\s+", " ", re.sub(r"\b(_Nonnull|_Nullable|_Null_unspecified|__kindof|_Nullable_result|__unsafe_unretained|__strong|__autoreleasing)\b", "", t.get_canonical().spelling)).strip()


def survey(framework):
    if framework == "System":  # what every program has without a framework: the C library, the Objective-C runtime, dispatch
        source = "".join(f"#include <{h}>\n" for h in SYSTEM if Path(SDK, "usr/include", h).exists())
        place = "/usr/include/"
    else:
        if not Path(SDK, "System/Library/Frameworks", f"{framework}.framework/Headers/{framework}.h").exists():
            return framework, None, []
        source = f"#import <Foundation/Foundation.h>\n#import <{framework}/{framework}.h>\n"
        place = f"/System/Library/Frameworks/{framework}.framework/"  # with the frameworks inside it, as in Carbon and CoreServices
    # x86_64 says the same but for a few old functions; one processor is enough for the names.
    index = ci.Index.create()
    unit = index.parse("survey.m", args=["-x", "objective-c", f"--target=arm64-apple-macos26", "-isysroot", SDK, "-fblocks", "-resource-dir", tool("clang", "-print-resource-dir")],
                       unsaved_files=[("survey.m", source)], options=ci.TranslationUnit.PARSE_SKIP_FUNCTION_BODIES | ci.TranslationUnit.PARSE_INCOMPLETE)
    out = []
    for c in unit.cursor.get_children():
        at = c.location.file.name if c.location.file else ""
        if place not in at:
            continue
        a = when(c)
        if a is None:
            continue
        if c.kind in (K.OBJC_INTERFACE_DECL, K.OBJC_CATEGORY_DECL, K.OBJC_PROTOCOL_DECL):
            kind, name = "C", c.spelling
            if c.kind == K.OBJC_CATEGORY_DECL:
                name = next((x.spelling for x in c.get_children() if x.kind == K.OBJC_CLASS_REF), c.spelling)
            elif c.kind == K.OBJC_PROTOCOL_DECL:
                kind, name = "O", c.spelling
            if c.kind != K.OBJC_CATEGORY_DECL:
                parent = next((x.spelling for x in c.get_children() if x.kind == K.OBJC_SUPER_CLASS_REF), "")
                out.append((kind, framework, name, parent, a))
            optional = False
            for m in c.get_children():
                b = when(m)
                if b is None:
                    continue
                if b == ";":
                    b = a
                if m.kind == K.OBJC_PROTOCOL_REF:
                    out.append(("I", framework, name, m.spelling, a))
                elif m.kind in (K.OBJC_INSTANCE_METHOD_DECL, K.OBJC_CLASS_METHOD_DECL):
                    types = ",".join([spelled(m.result_type), *(spelled(p.type) for p in m.get_arguments())])
                    out.append(("M" if kind == "C" else "R", framework, name, "-" if m.kind == K.OBJC_INSTANCE_METHOD_DECL else "+", m.spelling, types, b))
                elif m.kind == K.OBJC_PROPERTY_DECL:
                    out.append(("P", framework, name, m.spelling, spelled(m.type), b))
        elif c.kind == K.FUNCTION_DECL:
            out.append(("F", framework, c.spelling, ",".join([spelled(c.result_type), *(spelled(p.type) for p in c.get_arguments())]) + (",..." if c.type.kind == ci.TypeKind.FUNCTIONPROTO and c.type.is_function_variadic() else ""), a))
        elif c.kind == K.VAR_DECL:
            out.append(("V", framework, c.spelling, spelled(c.type), a))
        elif c.kind == K.ENUM_DECL:
            for m in c.get_children():
                if m.kind == K.ENUM_CONSTANT_DECL and when(m) is not None:
                    out.append(("N", framework, m.spelling, str(m.enum_value), a))
    errors = [d.spelling for d in unit.diagnostics if d.severity >= 3][:3]
    return framework, errors, ["\t".join(x) for x in dict.fromkeys(out)]


if __name__ == "__main__":
    output, *names = sys.argv[1:]
    names = names or ["System", *sorted(p.name[:-10] for p in Path(SDK, "System/Library/Frameworks").glob("*.framework"))]
    with open(output, "w") as f, ProcessPoolExecutor(os.cpu_count()) as pool:
        for framework, errors, lines in pool.map(survey, names):
            f.write("".join(l + "\n" for l in lines))
            if errors or errors is None:
                print(framework, "no umbrella header" if errors is None else errors, flush=True)
    print(sum(1 for _ in open(output)), "lines,", len(names), "frameworks")
