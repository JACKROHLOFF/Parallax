"""cut.py [NAME...]: turn finished parts of what the lab holds beyond the package (unfinished/swiftui-with-authors/lab-changes.patch, save_lab.py)
into patches of the package, on top of all others. Without names: all of the table ON_TOP. Whole files: a file belongs to one patch here;
a name that ends in "/" stands for every file the lab changed below that folder and no other patch names.
Each patch is tried first on the pinned source with the patches before it (SOURCE, the store's darling-source-*); nothing is written if one fails.
Afterwards run save_lab.py: what is in a patch leaves lab-changes.patch."""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
LAB = Path(os.environ["LAB"]); REPO = LAB / "src/work/desktop-config"; NEW = LAB / "src/darling-work"
LAB_PATCH = REPO / "lab/unfinished/swiftui-with-authors/lab-changes.patch"; LISTING = REPO / "nixos/darling-upstream.json"
IN = "libexec/darling/System/Library/Frameworks"; E = "src/external"; COCOTRON = f"{E}/cocotron"
FOUNDATION = {f"{E}/foundation/Foundation": f"{IN}/Foundation.framework/Versions/C/Foundation"}
COREFOUNDATION = {f"{E}/corefoundation/CoreFoundation": f"{IN}/CoreFoundation.framework/Versions/A/CoreFoundation"}
KERNEL = {f"{E}/xnu/darling/src/libsystem_kernel/libsystem_kernel.dylib": "libexec/darling/usr/lib/system/libsystem_kernel.dylib"}
QUARTZCORE = {f"{COCOTRON}/QuartzCore/QuartzCore": f"{IN}/QuartzCore.framework/Versions/A/QuartzCore"}
ONYX = {f"{COCOTRON}/Onyx2D/Onyx2D": "libexec/darling/System/Library/PrivateFrameworks/Onyx2D.framework/Versions/A/Onyx2D"}
APPKIT = {f"{COCOTRON}/AppKit/AppKit": f"{IN}/AppKit.framework/Versions/C/AppKit"}
COREGRAPHICS = {f"{COCOTRON}/CoreGraphics/CoreGraphics": f"{IN}/CoreGraphics.framework/Versions/A/CoreGraphics"}
LOADER = {f"{E}/dyld/dyld": "libexec/darling/usr/lib/dyld"}
ON_TOP = [
    ("replaced-files", f"{E}/xnu", "A file that is saved over at the moment another program looks at it is found all the same, and no file called \"NAME (deleted)\" is left behind; this can hit every app that saves.", KERNEL,
     ["darling/src/libsystem_kernel/emulation/src/linux_premigration/vchroot_userspace.c", "darling/tests/path-of-replaced-file.c"]),
    ("queue-waits", f"{E}/libdispatch", "Handing work to another queue and waiting for the answer takes a third of the time: waiting threads no longer go through Darling's server.",
     {f"{E}/libdispatch/libdispatch.dylib": "libexec/darling/usr/lib/system/libdispatch.dylib"},
     ["src/semaphore.c", "src/shims/lock.c", "src/shims/lock.h", "tests/semaphore-inside-process.c"]),
    ("runtime-without-checks", f"{E}/objc4", "Making, keeping and freeing objects is faster: the Objective-C runtime was built with the checks its makers use while they work on it.",
     {f"{E}/objc4/runtime/libobjc.A.dylib": "libexec/darling/usr/lib/libobjc.A.dylib"}, ["runtime/CMakeLists.txt"]),
    ("lookup-after-exception", f"{E}/foundation", "An app that asks an object for a value it doesn't have, and copes with the error, no longer stops for ever at the next question.", FOUNDATION,
     ["src/NSKeyValueCoding.m", "tests/kvc-lookup-raises.m"]),
    ("edge-arguments", f"{E}/corefoundation", "Lists and texts asked for something past their end, or given nothing where something is needed, answer with the documented error instead of ending the app.", COREFOUNDATION,
     ["NSArray.m", "NSCalendar.m", "NSCharacterSet.m", "NSInvocation.m", "NSString.m", "NSTimeZone.m"]),
    ("edge-arguments-foundation", f"{E}/foundation", "The same for dates, numbers, addresses, settings, searches and files; a pattern made from plain text escapes all of its special characters.", FOUNDATION,
     [*("src/" + f + ".m" for f in "NSDateFormatter NSFileManager NSISO8601DateFormatter NSKeyValueObserving NSKeyedPortCoder NSNumberFormatter NSPredicate NSRegularExpression NSScanner NSString NSURL NSURLComponents NSUserDefaults".split()),
      "tests/bounds-and-nil-arguments.m", "tests/regex-escaped-pattern.m"]),
    ("outside-shadows", COCOTRON, "Shadows of things outside the visible part are drawn where they fall into it, and a large shape's shadow no longer blurs the whole page.", ONYX,
     ["Onyx2D/O2Context_builtin.m", "Onyx2D/O2Context_builtin_FT.m", "Onyx2D/O2Surface.m", "Onyx2D/include/Onyx2D/O2Context_builtin.h", "Onyx2D/include/Onyx2D/O2Surface.h", "tests/coregraphics-shadow-from-outside.c"]),
    ("layer-pictures", COCOTRON, "Apps can take a picture of a whole tree of layers; copies made by replicator layers count for shadows and groups, outlines can be drawn in part, and there are round and conic colour gradients.", QUARTZCORE,
     [*("QuartzCore/" + f for f in ("CAGradientLayer.m", "CALayerGeometry.m", "CALayerInternal.h", "CALayerRenderInContext.m", "CARenderer.m", "CARendererInternal.h", "CAReplicatorLayer.m", "CAShapeLayer.m",
                                    "CMakeLists.txt", "include/QuartzCore/CAReplicatorLayer.h")), "tests/quartzcore-layer-render-in-context.m"]),
    ("text-view-edges", COCOTRON, "Text fields and menus ask their texts and lists only for what is there.", APPKIT,
     ["AppKit/NSAttributedString.m", "AppKit/NSPopUpView.m", "AppKit/NSTextView.subproj/NSTextView.m", "tests/appkit-accessibility-entry-point-action-names.m"]),
    ("missing-names", f"{E}/dyld", "An app that asks for a function, class, constant or library that Darling doesn't have yet starts all the same; only what needs the missing piece fails, and then it says what is missing.", LOADER,
     ["dyld3/", "src/", "tests/"]),
    ("graphics-for-apps", COCOTRON, "What many apps want from Core Graphics and the window server before they start: changes of the screens in one go, questions about other windows and spaces, rights to listen to keys, outlines as blocks.", COREGRAPHICS,
     ["CoreGraphics/", "tests/coregraphics-affine-components.c", "tests/coregraphics-cgs-for-applications.m", "tests/coregraphics-display-transaction.c", "tests/coregraphics-window-server-fail-loud.c"]),
    ("views-for-swiftui", COCOTRON, "Buttons, sliders, segments, menus, text fields and windows tell and do what SwiftUI and screen readers ask of them.", APPKIT | QUARTZCORE,
     ["AppKit/", "QuartzCore/", *(f"tests/appkit-{t}.m" for t in ("accessibility-protocol-complete", "context-menu-key", "level-indicator-fill-colors", "segmented-key-segment", "swiftui-hosting-hooks", "window-size-in-flight"))]),
]

def main():
    names = sys.argv[1:]; chosen = [p for p in ON_TOP if not names or p[0] in names]
    assert not (unknown := set(names) - {p[0] for p in ON_TOP}), f"no such patch: {unknown}"
    source = Path(os.environ["SOURCE"]); listing = json.loads(LISTING.read_text()); patches = REPO / "nixos/darling/patches"
    parts = {re.sub(r"^[ab]/", "", re.match(r"\S+ (\S+)", s)[1]): "diff --git " + s for s in re.split(r"^diff --git ", LAB_PATCH.read_bytes().decode("latin-1"), flags=re.M)[1:]}
    owners = {}
    clean = lambda b: re.sub(rb"/nix/store/[^/\s\"']+(/bin)?/?", b"", re.sub(rb"\A#!.*\n", b"", b))
    others = [p for p in listing["patches"] if p["file"][:-6] not in {n[0] for n in chosen}]
    named = {f"{m}/{f}" for _, m, _, _, files in ON_TOP for f in files if not f.endswith("/")}
    below = lambda m, d: sorted(f[len(m) + 1:] for f in parts if f.startswith(f"{m}/{d}") and f not in named)
    whole = lambda m, files: [g for f in files for g in (below(m, f) if f.endswith("/") else [f])]
    chosen = [(n, m, w, b, whole(m, files)) for n, m, w, b, files in chosen]
    for name, module, _, _, files in ON_TOP:
        for f in whole(module, files): assert owners.setdefault((module, f), name) == name, f"{f} is in {owners[module, f]} and {name}"
    written = []
    with tempfile.TemporaryDirectory(dir=LAB / "scratch") as tmp:
        tmp = Path(tmp)
        for module in dict.fromkeys(p[1] for p in chosen):  # the files as the patches before leave them
            for name, m, _, _, files in chosen:
                for f in files if m == module else ():
                    if (source / m / f).exists(): (tmp / m / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(source / m / f, tmp / m / f); (tmp / m / f).chmod(0o644)
        def lay(module, text, what, tmp=tmp):
            """Only what concerns our files."""
            kept = "".join("diff --git " + s for s in re.split(r"^diff --git ", text, flags=re.M)[1:] if (f := re.match(r"\S+ b/(\S+)", s)[1]) and ("" if module == "." else module + "/") + f in wanted)
            if not kept: return
            (tmp / (module if module != "." else "")).mkdir(parents=True, exist_ok=True)
            r = subprocess.run(["patch", "-p1", "--no-backup-if-mismatch", "-s"], input=kept.encode("latin-1"), cwd=tmp / (module if module != "." else ""), capture_output=True)
            assert r.returncode == 0, f"{what}: {r.stdout.decode()[:600]}"
        wanted = {f"{m}/{f}" for _, m, _, _, files in chosen for f in files}
        for p in others: lay(p["module"], (patches / p["file"]).read_text(encoding="latin-1"), p["file"])
        changed = lambda d: sorted(l for l in d.split("\n") if l[:1] in "+-" and not l.startswith(("+++", "---")))
        for name, module, why, built, files in chosen:
            text = ""; now = tmp / ".now" / name  # the files with the patch as the package has it: lab-changes.patch starts from there
            for f in files:
                if (tmp / module / f).exists(): (now / module / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(tmp / module / f, now / module / f)
            if (patches / f"{name}.patch").exists() and any(p["file"] == f"{name}.patch" for p in listing["patches"]): now.mkdir(parents=True, exist_ok=True); lay(module, (patches / f"{name}.patch").read_text(encoding="latin-1"), name, now)
            for f in files:
                old, new = tmp / module / f, NEW / module / f
                assert new.exists(), f"{f} isn't in the lab's source"
                assert not old.exists() or clean(old.read_bytes()) != clean(new.read_bytes()), f"{name}: {f} is unchanged"
                d = subprocess.run(["git", "diff", "--no-index", "--no-color", "--no-ext-diff", str(old) if old.exists() else "/dev/null", str(new)], capture_output=True).stdout.decode("latin-1")
                d = re.sub(r"^diff --git .*$", f"diff --git a/{f} b/{f}", d, count=1, flags=re.M)
                d = re.sub(r"^(old|new) mode .*\n", "", d, flags=re.M)
                d = re.sub(r"^--- .*$", f"--- a/{f}" if old.exists() else "--- /dev/null", d, count=1, flags=re.M)
                d = re.sub(r"^\+#!/nix/store/[^/\s]+/bin/", "+#!/usr/bin/env ", d, flags=re.M)  # the package's preparation had put them in
                text += re.sub(r"^\+\+\+ .*$", f"+++ b/{f}", d, count=1, flags=re.M)
                # what the lab saved must be the whole of it: otherwise the file has work of another kind in it that would come along
                mine = changed(parts.get(f"{module}/{f}", ""))
                have = changed(re.sub(r"^\+#!/nix/store/[^/\s]+/bin/", "+#!/usr/bin/env ", subprocess.run(["git", "diff", "--no-index", "--no-color", "--no-ext-diff", str(now / module / f) if (now / module / f).exists() else "/dev/null", str(new)], capture_output=True).stdout.decode("latin-1"), flags=re.M))
                mine = [re.sub(r"^\+#!/nix/store/[^/\s]+/bin/", "+#!/usr/bin/env ", l) for l in mine]
                assert sorted(mine) == sorted(have), f"{name}: {f} has {len(have)} changed lines, saved were {len(mine)}: run save_lab.py, or it holds something else"
            lay(module, text, name); written.append((name, module, why, built, text))
    listing["patches"] = others + [{"file": f"{n}.patch", "module": m, "why": w, "parts": b, "on_top": True} for n, m, w, b, _ in written]
    for name, _, _, _, text in written: (patches / f"{name}.patch").write_bytes(text.encode("latin-1")); print(name, text.count("\n"), "lines")
    LISTING.write_text(json.dumps(listing, indent=2, ensure_ascii=False) + "\n")

main()
