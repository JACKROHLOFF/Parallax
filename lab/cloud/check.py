#!/usr/bin/env python3
"""Does a changed source file compile? One file in a second or two, without a build: check.py [--tree DIR] [FILE ...]

For whoever writes a repair while a build runs, or in a second copy of the tree (a git worktree). It takes the command that the lab's build
uses for the file (devbuild must be configured, not built; generated headers have to exist), points it at DIR instead of the lab's own tree
and asks clang for the errors only. Without FILE: every C, C++ or Objective-C file that git calls changed in DIR.
It does not show what linking or running shows."""
import argparse, concurrent.futures, json, os, pathlib, shlex, subprocess, sys

lab = pathlib.Path(os.environ.get("LAB", "/srv/lab"))
work = lab / "src/darling-work"


def main():
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("--tree", type=pathlib.Path, default=work)
    options.add_argument("--all", action="store_true", help="every variant of a file (i386, dyld ...), not the first")
    options.add_argument("files", nargs="*")
    given = options.parse_args()
    tree = given.tree.resolve()
    if given.files:
        files = [os.path.relpath(os.path.abspath(f), tree) for f in given.files]
    else:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        if tree == work.resolve():
            env.update(GIT_DIR=str(work) + ".git", GIT_WORK_TREE=str(work))
        said = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=tree, env=env, capture_output=True, text=True, check=True).stdout
        files = [line[3:] for line in said.splitlines() if line.endswith((".c", ".m", ".mm", ".cpp", ".cc"))]
    commands, plan, kept = {}, lab / "devbuild/build.ninja", lab / "scratch/compile-commands.json"
    if not kept.exists() or kept.stat().st_mtime < plan.stat().st_mtime:
        with open(kept, "w") as out:
            subprocess.run([lab / "build-shell.sh", "ninja", "-C", lab / "devbuild", "-t", "compdb"], stdout=out, check=True)
    text = kept.read_text()
    for entry in json.loads(text[text.index("["):]):
        name = os.path.relpath(os.path.join(entry["directory"], entry["file"]), work)
        commands.setdefault(name, []).append(entry)

    def one(job):
        name, entry = job
        words = shlex.split(entry["command"].replace(str(work) + "/", str(tree) + "/"))
        if "-o" in words:
            at = words.index("-o")
            del words[at:at + 2]
        ran = subprocess.run([w for w in words if w not in ("-MD", "-MMD")] + ["-fsyntax-only", "-Wno-macro-redefined"], cwd=entry["directory"], capture_output=True, text=True)
        return name, ran.returncode, ran.stderr

    jobs, bad = [], 0
    for name in files:
        found = commands.get(name, [])
        if not found:
            print(f"??   {name}: the build does not compile it")
        jobs += [(name, entry) for entry in (found if given.all else found[:1])]
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
        for name, code, text in pool.map(one, jobs):
            print("ok  " if code == 0 else "BAD ", name)
            if code or ": warning:" in text.replace("clang: warning:", ""):
                print("\n".join("     " + line for line in text.splitlines() if "error:" in line or (": warning:" in line and not line.startswith("clang"))))
            bad += code != 0
    return bad != 0


if __name__ == "__main__":
    sys.exit(main())
