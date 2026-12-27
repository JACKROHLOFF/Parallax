#!/usr/bin/env python3
"""true_versions.py: our SwiftUI module once more, for tests, saying truly which macOS each function came with.

The build gives every version mark the same old version, so a test always calls the newest of two functions with the same name. An app for macOS 13
calls the older one (Loop: strokeBorder, which overwrote memory). swiftbuild_one.sh takes this module for a test with "// TARGET: 13.0".
A minute or two; run it again after a change of SwiftUI's sources: world.sh in merged python3 -B true_versions.py. Written to scratch/true-modules."""
import os, re, subprocess
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab"))
BUILD, SOURCE = LAB / "devbuild/src/external/swift", LAB / "src/darling-work/src/external"
to = LAB / "scratch/true-modules"
to.mkdir(parents=True, exist_ok=True)

script = next(p for p in sorted((BUILD / "CMakeFiles").glob("*.sh")) if "AvailabilityMacro=OpenSwiftUI_v5_0" in p.read_text())
line = next(l for l in script.read_text().splitlines() if "swiftc" in l and "-module-name SwiftUI " in l)
package, true = (SOURCE / "OpenSwiftUI/Package.swift").read_text(), {}
for name, versions in re.findall(r'AvailabilityMacro=(OpenSwiftUI_\w+):\\\(ignoreAvailability \? minimumVersion : "([^"]*)"', package):
    macos = re.search(r"macOS ([\d.]+)", versions)
    # Older than 13 stays one version: a few functions stand in an extension that is marked newer than they are. A mark for iOS and its like says
    # nothing about macOS.
    true[name] = versions if not macos else "macOS " + (macos[1] if float(macos[1].split(".")[0]) >= 13 else "10.15")
line = re.sub(r"AvailabilityMacro=(OpenSwiftUI_\w+):[^\"']*", lambda m: f"AvailabilityMacro={m[1]}:{true.get(m[1], 'iOS 13.0')}", line)
line = re.sub(r" -(emit-dependencies|emit-objc-header|emit-module|c)(?= )", "", line)
line = re.sub(r" -(emit-module-path|output-file-map|emit-objc-header-path|emit-module-interface-path|o) \S+", "", line)
line = line.replace("-no-whole-module-optimization", "").replace("-enable-batch-mode", "")
line += f" -whole-module-optimization -emit-module -emit-module-path {to}/SwiftUI.swiftmodule"
done = subprocess.run(["bash", "-c", f"cd {BUILD} && {line}"], capture_output=True, text=True)
(LAB / "scratch/true-versions.log").write_text(done.stderr)
made = to / "SwiftUI.swiftmodule"
print(f"{len(true)} version marks; the module has {made.stat().st_size >> 20} MB" if made.exists() else done.stderr[-1500:])
