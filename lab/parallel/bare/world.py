"""world.py /Users/bare/bin/NAME PROGRAM.o...: makes a program of the guest out of objects, and says where it lies here. Beside it is the list that bare reads: Darling's libraries as they lie compiled in WORK/obj, each under the path it has in the guest, and the program. LIBS=base: up to Foundation (0.04 s to start); LIBS=app, the default: with AppKit (0.13 s);
or names from below, separated by commas. MORE=NAME=TARGET adds a library that isn't here yet."""
import glob, json, os, re, subprocess, sys, threading

TREE, WORK, X = os.environ["TREE"], os.environ["WORK"], os.environ["TREE"] + "/src/external"
F = "/System/Library/Frameworks/{0}.framework/Versions/A/{0}"
WORLD = {"objc": ("/usr/lib/libobjc.A.dylib", ["system_blocks_obj", "objc_obj", "system_coreservices"]), "trampolines": ("/usr/lib/libobjc-trampolines.dylib", ["objc-trampolines"]), "objects": ("/usr/lib/system/libdispatch.dylib", []), "xpc": ("/usr/lib/system/libxpc.dylib", ["xpc_obj"]), "CoreFoundation": (F, ["CoreFoundation_obj"]), "CFNetwork": (F, ["CFNetwork_obj"]), "Foundation": (F, ["Foundation_obj"]),
         "AE": ("/System/Library/Frameworks/CoreServices.framework/Versions/A/Frameworks/AE.framework/Versions/A/AE", ["AE"])}
for name in "CarbonCore LaunchServices UniformTypeIdentifiers Metadata compression ColorSync IOSurface CoreVideo ImageIO Onyx2D SkyLight HIServices HIToolbox PrintCore QuartzCore UIFoundation CollectionViewCore CoreData".split(): WORLD[name] = (F, [name])
for name in "AppKit CoreGraphics CoreText CoreAutoLayout commonCrypto corecrypto".split(): WORLD[name] = (F, [name + "_obj"])
BASE = "objc,trampolines,objects,CoreFoundation,CFNetwork,Foundation,AE,CarbonCore,compression"
APP = BASE + ",LaunchServices,UniformTypeIdentifiers,Metadata,corecrypto,commonCrypto,ColorSync,IOSurface,CoreVideo,ImageIO,Onyx2D,CoreGraphics,CoreText,SkyLight,HIServices,HIToolbox,PrintCore,QuartzCore,UIFoundation,CoreAutoLayout,CollectionViewCore,CoreData,AppKit"
names = {"base": BASE, "app": APP}.get(os.environ.get("LIBS", "app"), os.environ.get("LIBS", "app")).split(",")
SERVICES = "AppKit EventKit Contacts NaturalLanguage AVFAudio AVFoundation CoreWLAN".split()  # (../services is a static library: each of these has its own copy of it)
for m in filter(None, os.environ.get("MORE", "").split(",")): n, _, t = m.partition("="); WORLD[n] = (F, [t or n]); names.append(n)


index, LATER = None, {}


def more(text):
    """The frameworks beyond the usual ones that a program's source names: their targets are compiled when they are needed (CoreImage, PDFKit, AVFoundation, MapKit, WebKit's front, ...)."""
    global index
    if index is None: index = set(json.load(open(f"{WORK}/index.json")))
    found = []
    for n in re.findall(r"^\s*(?:#\s*(?:import|include)\s*<|@import\s+)(\w+)[/;]", text, re.M) + re.findall(r"-framework (\w+)", text[:3000]):  # (or its own words on how to build it)
        for t in (n, n + "_obj"):
            if n not in WORLD and t in index and n not in found and not n.startswith(("lib", "sys")): found.append(n); LATER[n] = (F, [t])
    if any("CoreImage" in x for x in (text,)) and "CoreImage" in index and "CoreImage" not in found: found.append("CoreImage"); LATER["CoreImage"] = (F, ["CoreImage"])
    return found


def targets(): return [t for n in names for t in WORLD[n][1]]


def write(out, programs, extra=(), inside={}):
    lines = []
    for n in names + [x for x in extra if x not in names]:
        kind, own, *objects = WORLD.get(n) or LATER[n]; path = kind.format(n); framework, _, rest = path.partition("/Versions/")
        if rest and os.path.exists(f"{WORK}/root{framework}/Versions/Current"): path = f"{framework}/Versions/{os.path.basename(os.path.realpath(f'{WORK}/root{framework}/Versions/Current'))}/{n}"
        lines.append("= " + path)
        if n == "CoreFoundation":
            lines += ["init ___CFInitialize"] + [f"sect __UNICODE {a} {X}/corefoundation/{b}" for a, b in (("__csbitmaps", "CFCharacterSetBitmaps.bitmap"), ("__properties", "CFUniCharPropertyDatabase.data"), ("__data", "CFUnicodeData-L.mapping"))]
        if n == "objects": lines.append(f"{WORK}/objects.o")
        put = [str(o) for o in inside.get(n, [])]; again = tuple("_" + os.path.basename(o)[:-2] + "_m.o" for o in put)
        lines += put  # what replaces a file of Darling's stands in its place, and its classes come first
        for t in own: lines += [o for o in sorted(glob.glob(f"{WORK}/obj/{t}/*.o")) if not o.endswith(again) or not again]
        if n in SERVICES: lines += sorted(glob.glob(f"{WORK}/obj/darling_services/*.o"))
    if "AppKit" in names: lines += ["= /System/Library/Frameworks/AppKit.framework/Versions/C/Resources/Backends/Bare.backend/Contents/MacOS/Bare", f"{WORK}/headless.o"]
    for table in (f"{X}/corefoundation/SymbolAliases", f"{X}/libclosure/Blocks.alias"):
        for l in open(table):
            w = l.split("#")[0].split()
            if len(w) == 2: lines.append(f"alias {w[1]} {w[0]}")
    lines += ["alias ___CFConstantStringClassReference _OBJC_CLASS_$___NSCFConstantString", "= " + os.environ.get("BARE_PROGRAM", "/Users/bare/work-calls/calls")] + [os.path.abspath(p) for p in programs]
    swap_in(out, "\n".join([f"root {WORK}/root"] + lines) + "\n")


def swap_in(path, text, mode=0o644):
    """In one step: the same program may be starting from this file at this moment (several runs side by side)."""
    part = f"{path}.{os.getpid()}.{threading.get_ident()}"
    with open(part, "w") as f: f.write(text)
    os.chmod(part, mode); os.replace(part, path)


def program(path, objects, extra=(), inside={}):
    """A file at this path in the guest that starts the program: it can be run, copied into a bundle and started by other programs like any other."""
    real = WORK + "/root" + path; os.makedirs(os.path.dirname(real), exist_ok=True); write(real + ".list", objects, extra, inside)  # inside: objects that go into a library beside Darling's own
    swap_in(real, f"#!{WORK}/bare @{real}.list\n", 0o755); return real


if __name__ == "__main__":  # SOURCE=file: also the frameworks that this names
    extra = more(open(os.environ["SOURCE"], errors="replace").read()) if os.environ.get("SOURCE") and os.environ.get("LIBS", "app") == "app" else []
    if extra: subprocess.run([sys.executable, os.path.dirname(os.path.abspath(__file__)) + "/cc.py", *sum((LATER[x][1] for x in extra), [])], check=True, env={**os.environ, "SHOW": "5"})
    print(program(sys.argv[1], sys.argv[2:], extra))
