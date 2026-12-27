#!/usr/bin/env python3
"""Our Darling patches, and a Darling checkout to change them in.

    patches.py checkout FOLDER                 get Darling's pinned source with our patches applied
    patches.py save [NAME...]                  write patches again from the checkout (all, or the ones named)
    patches.py new NAME MODULE WHY PART... -- FILE...
                                               make a new patch from files changed in the checkout
    patches.py check                           say whether checkout and patches agree, and which files no patch owns
    patches.py upstream                        for each patch: does Darling's newest source still need it, does it still fit,
                                               and who changed those files since our version
    patches.py place TARGET                    where a built part goes in a Mac folder (build.sh asks)
    patches.py settle                          tell Git to overlook what only the build changed (configure.sh does it)

DARLING_SRC names the checkout, except for the first. Each changed file belongs to one patch, so a patch can be sent
upstream or dropped by itself. MODULE is "." or the submodule's folder. PART is BUILT=INSTALLED: what ninja calls the
part, and where it goes in the package (see the entries in nixos/darling-upstream.json).
"""
import json, os, re, subprocess, sys, tempfile
from pathlib import Path

NIXOS = Path(__file__).resolve().parent.parent / "nixos"
LIST, FOLDER = NIXOS / "darling-upstream.json", NIXOS / "darling/patches"
# Changed by the build or left out of our checkout, never by a patch.
NOT_OURS = ("src/external/swift",)


def git(folder, *arguments, **options):
    return subprocess.run(["git", "-C", str(folder), *arguments], check=True, text=True, **options)


def files_of(patch):
    return re.findall(r"^diff --git a/(\S+) b/", (FOLDER / patch["file"]).read_text(), re.M)


def difference(checkout, module, files):
    git(checkout / module, "add", "-N", "--", *files)
    return git(checkout / module, "-c", "core.abbrev=9", "diff", "--no-color", "--no-ext-diff", "--ignore-submodules",
               "--", *files, capture_output=True).stdout


def lines(text):
    """A patch without the fingerprints Git abbreviates differently in different checkouts."""
    return re.sub(r"^index .*\n", "", text, flags=re.M)


def write(source):
    LIST.write_text(json.dumps(source, indent=2, ensure_ascii=False) + "\n")


def get_checkout(source, folder):
    script = (NIXOS / "darling/get-source.sh").read_text()
    kept = [line for line in script.splitlines() if "-name .git -prune" not in line]
    assert len(kept) + 1 == len(script.splitlines()), "get-source.sh changed: look for the line that removes .git"
    url = f"https://github.com/{source['owner']}/{source['repo']}.git"
    subprocess.run(["bash", "-c", "\n".join(kept), "get-source", url, source["sourceRev"], str(folder)], check=True)
    for patch in source["patches"]:
        git(folder / patch["module"], "apply", "--intent-to-add", str(FOLDER / patch["file"]))
        print("applied", patch["file"])


def place(source, target):
    """Inside the Mac folder: from the patch list, or the framework of that name in the package."""
    for patch in source["patches"]:
        if target in patch["parts"]:
            return patch["parts"][target].removeprefix("libexec/darling/")
    name, system = Path(target).name, Path(os.environ["DARLING"]) / "opt/libexec/darling"
    for folder in ("Frameworks", "PrivateFrameworks"):
        for found in sorted((system / "System/Library" / folder).glob(f"**/{name}.framework/Versions/[A-Z]/{name}")):
            return str(found.relative_to(system))
    sys.exit(f"Where does {target} go? Add it to a patch in darling-upstream.json.")


def upstream(source, checkout):
    """Compares with Darling's newest source; only fetches, the checkout's files stay as they are."""
    git(checkout, "fetch", "-q", "origin", source["ref"])
    newest = git(checkout, "rev-parse", "FETCH_HEAD", capture_output=True).stdout.strip()
    print("Darling's newest source:", git(checkout, "log", "-1", "--format=%h, %cs", newest, capture_output=True).stdout)
    commits = {".": (source["sourceRev"], newest)}
    for patch in source["patches"]:
        module, files = patch["module"], files_of(patch)
        if module not in commits:
            old, new = (git(checkout, "ls-tree", c, module, capture_output=True).stdout.split()[2] for c in (source["sourceRev"], newest))
            git(checkout / module, "fetch", "-q", "origin", new)
            commits[module] = old, new
        old, new = commits[module]
        with tempfile.TemporaryDirectory() as folder:
            for file in files:
                got = subprocess.run(["git", "-C", str(checkout / module), "show", f"{new}:{file}"], capture_output=True)
                if not got.returncode:
                    Path(folder, file).parent.mkdir(parents=True, exist_ok=True)
                    Path(folder, file).write_bytes(got.stdout)

            def fits(*options):
                with (FOLDER / patch["file"]).open() as text:
                    return not subprocess.run(["patch", "-d", folder, "-p1", "--dry-run", "--force", "-r", "-", *options],
                                              stdin=text, capture_output=True).returncode
            state = "HAS IT NOW, drop ours" if fits("--reverse") else "still needed, still fits" if fits() else "NO LONGER FITS, look"
        print(f"{patch['file'].removesuffix('.patch')}: {state}")
        since = git(checkout / module, "log", "--no-merges", "--format=    %h %cs %s", f"{old}..{new}", "--", *files,
                    capture_output=True).stdout
        print(since, end="")


def settle(source, checkout):
    ours = {(checkout / p["module"] / f).resolve() for p in source["patches"] for f in files_of(p)}
    for marker in [checkout / ".git", *checkout.glob("src/external/**/.git")]:
        module = marker.parent
        changed = git(module, "diff", "--name-only", "--ignore-submodules", capture_output=True).stdout.splitlines()
        if changed := [f for f in changed if (module / f).resolve() not in ours]:
            git(module, "update-index", "--skip-worktree", "--stdin", input="\n".join(changed) + "\n")


def main():
    source = json.loads(LIST.read_text())
    command, *rest = sys.argv[1:] or ["help"]
    if command == "checkout" and len(rest) == 1:
        return get_checkout(source, Path(rest[0]).absolute())
    if command == "place" and len(rest) == 1:
        return print(place(source, rest[0]))
    if command not in ("save", "new", "check", "settle", "upstream"):
        sys.exit(__doc__)
    checkout = Path(os.environ["DARLING_SRC"]).resolve()
    if command in ("settle", "upstream"):
        return {"settle": settle, "upstream": upstream}[command](source, checkout)
    patches = {p["file"].removesuffix(".patch"): p for p in source["patches"]}
    if command == "new":
        name, module, why, *more = rest
        split = more.index("--")
        parts, files = dict(p.split("=", 1) for p in more[:split]), more[split + 1:]
        text = difference(checkout, module, files)
        assert parts and text and name not in patches, "needs a new name, a part and a changed file"
        (FOLDER / f"{name}.patch").write_text(text)
        source["patches"].append({"file": f"{name}.patch", "module": module, "why": why, "parts": parts})
        return write(source)
    bad = 0
    owned = {}
    for name, patch in patches.items():
        for file in files_of(patch):
            other = owned.setdefault((patch["module"], file), name)
            if other != name:
                bad += 1
                print(f"{file} is in both {other} and {name}")
        if command == "save" and rest and name not in rest:
            continue
        new, old = difference(checkout, patch["module"], files_of(patch)), (FOLDER / patch["file"]).read_text()
        if lines(new) == lines(old):
            continue
        if command == "save" and new:
            (FOLDER / patch["file"]).write_text(new)
            print("saved", name)
        else:
            bad += 1
            print(name, "differs from the checkout")
    if command == "check":
        for module in sorted({p["module"] for p in source["patches"]}):
            changed = git(checkout / module, "diff", "--name-only", "--ignore-submodules", capture_output=True).stdout.split()
            for file in changed:
                if (module, file) not in owned and file not in NOT_OURS:
                    bad += 1
                    print("no patch owns", module, file)
        print("checkout and patches agree" if not bad else f"{bad} differences")
    return bad


if __name__ == "__main__":
    sys.exit(main())
