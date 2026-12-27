#!/usr/bin/env python3
"""prepare.py CHECKOUT TO [FILE...]: copies the test files that the authors build for macOS (their Xcode project names them) into TO,
without the file that imports XCTest, and with a main.swift that lists the classes that are there. SKIP_FILES names files to leave out."""
import os, re, shutil, sys
from pathlib import Path

checkout, to, only = Path(sys.argv[1]), Path(sys.argv[2]), set(sys.argv[3:])
project = (checkout / "DarwinCompatibilityTests.xcodeproj/project.pbxproj").read_text()
on_macos = set(re.findall(r"(\w+)\.swift in Sources", project))
tests = checkout / "Tests/Foundation"
always = {"Utilities", "FixtureValues", "HTTPServer", "TestBundle"}

for old in to.glob("*.swift"):
    old.unlink()
kept = []
for file in sorted([*tests.glob("*.swift"), *(tests / "Tests").glob("*.swift")]):
    if file.stem in ("Imports", "main") or file.stem not in on_macos:
        continue
    if only and file.stem not in only | always or file.stem in os.environ.get("SKIP_FILES", "").split():
        continue
    text = file.read_text()
    # Our own kit stands in for XCTest, in the same module.
    text = re.sub(r"^\s*(@testable )?import (XCTest|SwiftFoundation\w*|FoundationNetworking|FoundationXML)\s*$", "", text, flags=re.M)
    (to / file.name).write_text(text)
    kept.append(text)
have = set(re.findall(r"\bclass (Test\w+)\s*:", "\n".join(kept)))
main = (tests / "main.swift").read_text()
main = "\n".join(line for line in main.splitlines() if not (m := re.search(r"testCase\((\w+)\.allTests\)", line)) or m[1] in have)
(to / "main.swift").write_text(main + "\n")
left = sorted(have - set(re.findall(r"testCase\((\w+)\.allTests\)", main)))
print(f"{len(kept)} files, {len(have)} classes" + (f"; in no list: {' '.join(left)}" if left else ""))
