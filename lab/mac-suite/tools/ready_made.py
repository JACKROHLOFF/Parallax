#!/usr/bin/env python3
"""ready_made.py PARTS [PACKAGE] [TREE]: what a version needs besides the libraries that the build makes. Lays into PARTS (a folder that lies over PACKAGE, the finished Darling)

- the second paths: a program made with Mac Catalyst looks for frameworks below /System/iOSSupport; where macOS and Catalyst share one, a link leads to it (IOSSUPPORT_ALIAS in Darling's own build);
- what ready-made libraries hand on besides: WebKit is the web engine's own build, so it is told of its Swift part and of libobjc (old copies of Sparkle look for objc_msgSend there).

Prints what it did. Nothing is changed inside of a file that another version shares: a new file takes its place."""
import os, shutil, subprocess, sys
from pathlib import Path

# Seen in the load commands of real applications (compat/demand/missing.py)
CATALYST = "WebKit MetalKit PhotosUI SafariServices PassKit MediaPlayer LinkPresentation SpriteKit GameController JavaScriptCore WidgetKit VisionKit ReplayKit SwiftUI TipKit".split()
CATALYST_SWIFT = "WebKit PhotosUI SceneKit MapKit".split()
HANDS_ON = {"System/Library/Frameworks/WebKit.framework/Versions/A/WebKit": ["/usr/lib/swift/libswiftWebKit.dylib", "/usr/lib/libobjc.A.dylib"]}


def lay(parts, package=None, tree=None):
    parts = Path(parts) / "libexec/darling"; package = Path(package) / "libexec/darling" if package else None; tree = Path(tree or os.environ.get("MACLAB_DARLING_TREE") or Path(os.environ.get("LAB", "/srv/lab")) / "src/darling-work"); done = []
    there = lambda r: any(os.path.lexists(top / r) for top in (parts, package) if top)
    links = [(f"System/iOSSupport/System/Library/Frameworks/{n}.framework", f"../../../../Library/Frameworks/{n}.framework", f"System/Library/Frameworks/{n}.framework") for n in CATALYST]
    links += [(f"System/iOSSupport/usr/lib/swift/libswift{n}.dylib", f"../../../../../usr/lib/swift/libswift{n}.dylib", f"usr/lib/swift/libswift{n}.dylib") for n in CATALYST_SWIFT]
    links += [(f"usr/bin/{n}", "../libexec/java_home", "usr/libexec/java_home") for n in "java javac jar javap keytool jshell".split()]  # InstallSymlink in src/tools/CMakeLists.txt
    for at, to, real in links:
        if there(real) and not there(at): (parts / at).parent.mkdir(parents=True, exist_ok=True); (parts / at).symlink_to(to); done.append(at)
    for library, names in HANDS_ON.items():
        at, new = parts / library, (parts / library).with_name(Path(library).name + ".new"); source = at if at.is_file() else package / library if package and (package / library).is_file() else None
        names = [n for n in names if there(n.lstrip("/"))]
        if source is None or not names: continue
        at.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(source, new); subprocess.run([sys.executable, "-I", str(tree / "tools/add-reexport.py"), str(new), *names], check=True)
        if source == at and new.read_bytes() == at.read_bytes(): new.unlink()
        else: new.chmod(0o755); new.replace(at); done.append(f"{Path(library).name} hands on {', '.join(names)}")
    return done


if __name__ == "__main__":
    for d in lay(*sys.argv[1:]): print(d)
