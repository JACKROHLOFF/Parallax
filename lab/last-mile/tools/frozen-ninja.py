#!/usr/bin/env python3
"""Keep specified CMake Ninja edges and reuse other inputs from a private warm build."""
import argparse
from pathlib import Path
import re


def reduced_manifest(original, targets):
    globals_to_keep = ("ninja_required_version = ", "cmake_ninja_workdir = ", "CONFIGURATION = ")
    variables = [line for line in original.splitlines() if line.startswith(globals_to_keep)]
    rule_includes = [
        line for line in original.splitlines()
        if line in ("include CMakeFiles/rules.ninja", "include lab-rules.ninja")
    ]
    if len(rule_includes) != 1:
        raise ValueError("Expected one CMake-generated rule include.")
    blocks = re.findall(r"^build [^\n]+\n(?:  [^\n]*\n)*", original, flags=re.MULTILINE)
    by_output = {}
    for block in blocks:
        outputs, separator, _ = block.partition(": ")
        if separator:
            for output in outputs.split()[1:]:
                by_output.setdefault(output, []).append(block)

    kept = [*variables, rule_includes[0], ""]
    for target in targets:
        matching = by_output.get(target, [])
        if len(matching) != 1:
            raise ValueError(f"Expected one generated edge for {target}.")
        edge, *bindings = matching[0].splitlines()
        if edge.startswith("build ") and ": phony " in edge:
            raise ValueError(f"{target} is an alias. Use its concrete output path.")
        kept.extend([edge.split(" || ", 1)[0], *bindings, ""])
    return "\n".join(kept) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="build.ninja or lab-build.ninja in a private snapshot")
    parser.add_argument("output", type=Path, help="new manifest alongside the original")
    parser.add_argument("targets", nargs="+", help="concrete build-edge output paths in dependency order")
    args = parser.parse_args()
    if args.manifest.parent.resolve() != args.output.parent.resolve():
        parser.error("Write the reduced manifest alongside the original so its includes resolve.")
    if len(set(args.targets)) != len(args.targets):
        parser.error("Each build-edge output should be listed once.")
    try:
        manifest = reduced_manifest(args.manifest.read_text(), args.targets)
        with args.output.open("x") as output:
            output.write(manifest)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
