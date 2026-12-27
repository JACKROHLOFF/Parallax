#!/usr/bin/env python3
"""package.py: our changes as large, clean packages for Darling's authors, always on their newest version. A package is a folder beside this file: package.json, REPO/*.patch (its commits),
REPO.md (the text of the request), explained.md (for the owner, in plain words), results.tsv (tests without and with it).

  package.py begin NAME            makes the branches from our saved patches, as package.json says ("from"); what doesn't fit is left with conflict marks to settle
  package.py save [NAME...]        writes the commits of the branches into the package's folder. The branches are what one works on: edit, commit, save
  package.py restore [NAME...]     makes the branches again from the saved commits (a fresh machine)
  package.py refresh [NAME...]     fetches their newest version and moves the branches onto it; says what has to be settled, and what they have taken over meanwhile
  package.py lay WORLD NAME...     makes the source of worlds/WORLD the untouched one with these packages on it (none: only untouched). Then world.sh build WORLD
  package.py prove WORLD [NAME...] runs the tests in the packages' commits on the untouched version (parts-pure) and on the one with the packages (parts-WORLD), writes NAME/results.tsv
  package.py native [NAME...]      on a Mac: builds the same tests with Apple's compiler and runs them on genuine macOS, writes NAME/mac.tsv. A test that fails there is wrong, or says what macOS does
  package.py send NAME...          shows which branches and requests would go to Darling's authors, and from whose account. Only with --yes does it send them; the owner says when
  package.py say [NAME...]         gives the commits the texts of NAME/REPO.commits: a text per commit, first commit first, separated by lines of "====". The lines of the file "end" go below each
  package.py show [NAME...]        what is in each: repositories, commits, lines, tests, how far behind

Branches are named package/NAME and live in $LAB/packages/NAME/REPO, with only the folders that the package touches. Nothing but send --yes sends anything. LAB is the lab's folder."""
import fnmatch, json, os, re, shutil, subprocess, sys
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab"))
HERE = Path(__file__).resolve().parent
CLONES, TREES = LAB / "upstream-watch-git", LAB / "packages"
NEWEST = "refs/watch/main"
WHO = ["-c", "user.name=Claude", "-c", "user.email=noreply@anthropic.com", "-c", "rerere.enabled=true", "-c", "rerere.autoupdate=true", "-c", "gc.auto=0"]


def git(at, *a, check=True, **more):
    r = subprocess.run(["git", "-C", str(at), *WHO, *a], capture_output=True, text=True, errors="surrogateescape", **more)
    if check and r.returncode:
        raise SystemExit(f"git {' '.join(a[:3])} in {at}: {(r.stderr or r.stdout)[-900:]}")
    return r.stdout


def packages(names):
    known = sorted(p.parent.name for p in HERE.glob("*/package.json"))
    for n in names:
        if n not in known:
            raise SystemExit(f"no package {n}; there are: {' '.join(known)}")
    return names or known


def read(name):
    return json.loads((HERE / name / "package.json").read_text())


def clone(repo, fetch=False):
    at = CLONES / repo
    if not at.exists():
        subprocess.run(["git", "clone", "-q", "--bare", "--filter=blob:none", f"https://github.com/darlinghq/{repo}", str(at)], check=True)
        fetch = True
    if fetch:
        git(at, "fetch", "-q", "origin", "+HEAD:refs/watch/main")
    return at


def folders(repo):
    """what a checkout needs: not the whole of Darling's main tree"""
    return sorted({p for p in repo.get("folders", [])})


def tree(name, repo, start=NEWEST):
    """the package's checkout of a repository, made if it isn't there"""
    at, branch = TREES / name / repo["repo"], f"package/{name}"
    if not at.exists():
        source = clone(repo["repo"])
        git(source, "worktree", "prune")
        git(source, "branch", "-D", branch, check=False)
        at.parent.mkdir(parents=True, exist_ok=True)
        git(source, "worktree", "add", "-q", "--no-checkout", "-b", branch, str(at), start)
        if folders(repo):
            git(at, "sparse-checkout", "set", "--no-cone", *[f"/{f}" for f in folders(repo)])
        git(at, "checkout", "-q", branch)
    return at


def pieces(patch, wanted, unwanted=()):
    """the files of a saved patch that fit the patterns; a pattern may end in "@TEXT": then only the changes that contain it"""
    out = []
    for section in re.split(r"^(?=diff --git )", patch.read_bytes().decode("utf-8", "surrogateescape"), flags=re.M)[1:]:
        path = re.match(r"diff --git a/(\S+) b/(\S+)", section)[2]
        fits = [w for w in wanted if fnmatch.fnmatch(path, w.split("@")[0])]
        if not fits or any(fnmatch.fnmatch(path, u) for u in unwanted):
            continue
        words = [w.split("@", 1)[1] for w in fits if "@" in w]
        if words and len(words) == len(fits):
            head, *hunks = re.split(r"^(?=@@ )", section, flags=re.M)
            hunks = [h for h in hunks if any(re.search(w, h) for w in words)]
            if not hunks:
                continue
            section = head + "".join(hunks)
        out.append(section)
    return "".join(out)


def begin(name):
    saved = max((HERE.parent / "unfinished").glob("rebase-*"), key=lambda p: p.stat().st_mtime) / "patches"
    for repo in read(name)["repositories"]:
        if (TREES / name / repo["repo"]).exists():
            print(f"{name}/{repo['repo']}: there already")
            continue
        at = tree(name, repo)
        for commit in repo["commits"]:
            open_ones = []
            for part in commit["from"]:
                text = pieces(saved / f"{part['patch']}.patch", part.get("files", ["*"]), part.get("not", []))
                if not text:
                    print(f"  nothing in {part['patch']} fits {part.get('files')}")
                    continue
                r = subprocess.run(["git", "-C", str(at), *WHO, "apply", "--3way", "--recount", "--whitespace=nowarn", "-"], input=text.encode("utf-8", "surrogateescape"), capture_output=True)
                said = r.stderr.decode(errors="replace")
                open_ones += re.findall(r"^U (.+)$", said, re.M)
                if r.returncode and not open_ones:
                    print(f"  {part['patch']}: {said[-600:]}")
            if open_ones:
                print(f"{name}/{repo['repo']}: settle, then commit \"{commit['message'].splitlines()[0]}\": {' '.join(sorted(set(open_ones)))}")
                break
            git(at, "add", "-A")
            if git(at, "status", "--porcelain").strip():
                git(at, "commit", "-q", "-m", commit["message"])
        else:
            print(f"{name}/{repo['repo']}: {git(at, 'diff', '--shortstat', NEWEST).strip()}")


def unnamed(at, base):
    """new source files that no build list above them names: they would be left out without a word, and what needs them wouldn't link"""
    out = []
    for file in git(at, "diff", "--name-only", "--diff-filter=A", base, "HEAD").split("\n"):
        if not re.search(r"\.(c|m|mm|cc|cpp|cxx|s|S|swift)$", file) or re.search(r"(^|/)tests?/", file):
            continue
        lists, folder = [], (at / file).parent
        while True:
            lists += [folder / "CMakeLists.txt", *folder.glob("*.cmake")]
            if folder == at:
                break
            folder = folder.parent
        word = re.escape(file.split("/")[-1])
        if not any(re.search(rf"(?<![\w+-]){word}(?!\w)", x.read_text(errors="replace")) for x in lists if x.is_file()):
            # a list may gather a whole folder
            if not any(re.search(r"file\s*\(\s*GLOB", x.read_text(errors="replace")) for x in lists if x.is_file()):
                out.append(file)
    return out


def save(name):
    for repo in read(name)["repositories"]:
        at, to = TREES / name / repo["repo"], HERE / name / repo["repo"]
        if not at.exists():
            continue
        if git(at, "status", "--porcelain").strip():
            print(f"{name}/{repo['repo']}: not everything is committed there")
        base = git(at, "merge-base", "HEAD", NEWEST).strip()
        for file in unnamed(at, base):
            print(f"{name}/{repo['repo']}: NO BUILD LIST NAMES {file}")
        # Darling's .gitignore hides new files in tests/: "git add -A" passes over them in silence, they need "git add -f"
        for file in git(at, "ls-files", "--others", "--ignored", "--exclude-standard").split("\n"):
            if file and not file.endswith((".pyc", ".orig", ".rej")):
                print(f"{name}/{repo['repo']}: NOT IN A COMMIT, .gitignore hides it: {file}")
        shutil.rmtree(to, ignore_errors=True)
        to.mkdir(parents=True)
        git(at, "format-patch", "-q", "--no-signature", "--zero-commit", "--binary", "-o", str(to), f"{base}..HEAD")
        (to / "base").write_text(base + "\n")
        print(f"{name}/{repo['repo']}: {len(list(to.glob('*.patch')))} commits on {base[:10]}")


def say(name):
    """new texts for the commits, without touching their content"""
    for repo in read(name)["repositories"]:
        at, texts = TREES / name / repo["repo"], HERE / name / f"{repo['repo']}.commits"
        if not at.exists() or not texts.exists():
            continue
        if git(at, "status", "--porcelain").strip():
            raise SystemExit(f"{name}/{repo['repo']}: not everything is committed there")
        parent = git(at, "merge-base", "HEAD", NEWEST).strip()
        commits = git(at, "rev-list", "--reverse", f"{parent}..HEAD").split()
        texts = [t.strip() for t in re.split(r"^====+$", texts.read_text(), flags=re.M) if t.strip()]
        if len(texts) != len(commits):
            raise SystemExit(f"{name}/{repo['repo']}: {len(commits)} commits, {len(texts)} texts")
        end = (HERE / "end").read_text().strip() if (HERE / "end").exists() else ""
        for commit, text in zip(commits, texts):
            parent = git(at, "commit-tree", f"{commit}^{{tree}}", "-p", parent, input=f"{text}\n\n{end}\n").strip()
        git(at, "reset", "-q", "--soft", parent)
        print(f"{name}/{repo['repo']}: " + "; ".join(t.splitlines()[0] for t in texts))


def restore(name):
    for repo in read(name)["repositories"]:
        there = HERE / name / repo["repo"]
        if (TREES / name / repo["repo"]).exists() or not (there / "base").exists():
            continue
        base = (there / "base").read_text().strip()
        source = clone(repo["repo"])
        if subprocess.run(["git", "-C", str(source), "cat-file", "-e", base], capture_output=True).returncode:
            git(source, "fetch", "-q", "origin", base)
        at = tree(name, repo, base)
        git(at, "am", "-q", "--committer-date-is-author-date", *[str(p) for p in sorted(there.glob("*.patch"))])
        print(f"{name}/{repo['repo']}: {git(at, 'log', '-1', '--format=%h %s').strip()}")


def refresh(name):
    for repo in read(name)["repositories"]:
        at = TREES / name / repo["repo"]
        if not at.exists():
            restore(name)
        before = git(at, "merge-base", "HEAD", NEWEST).strip()
        count = git(at, "rev-list", "--count", f"{before}..{NEWEST}").strip()
        r = subprocess.run(["git", "-C", str(at), *WHO, "rebase", "-q", NEWEST], capture_output=True, text=True)
        settle = git(at, "diff", "--name-only", "--diff-filter=U").split()
        print(f"{name}/{repo['repo']}: {count} commits newer; " + (f"settle: {' '.join(settle)}" if settle else r.stderr.strip()[-300:] if r.returncode else "fits"))


def lay(world, names):
    """the untouched source with the packages on it, in the world's source folder; only what differs gets a new age"""
    sys.path.insert(0, str(HERE.parent / "cloud"))
    sys.dont_write_bytecode = True
    where = LAB / "worlds" / world
    paths = {m["path"].split("/")[-1]: m["path"] for m in modules(where)}
    state = where / "laid.json"
    laid = set(json.loads(state.read_text())) if state.exists() else set()
    wanted = {}
    for name in names:
        for repo in read(name)["repositories"]:
            at = TREES / name / repo["repo"]
            module = "" if repo["repo"] == "darling" else repo.get("module") or paths[repo["repo"].removeprefix("darling-")]
            # What the world has of this repository can be older than what the package stands on: then what they changed between comes along.
            there = pinned(where, module) if module else ""
            base = there or git(at, "merge-base", "HEAD", NEWEST).strip()
            between = git(at, "rev-list", "--count", f"{base}..{NEWEST}").strip()
            if there and between != "0":
                print(f"{name}/{repo['repo']}: with {between} commits of theirs that {world} doesn't have yet")
            for line in git(at, "-c", "diff.ignoreSubmodules=all", "diff", "--name-status", "--no-renames", base, "HEAD").splitlines():
                kind, file = line.split("\t")
                full = os.path.join(module, file)
                if full in wanted and wanted[full][0] != name:
                    mine = None if kind == "D" else (at / file).read_bytes() if (at / file).exists() else subprocess.run(["git", "-C", str(at), "show", f"HEAD:{file}"], capture_output=True, check=True).stdout
                    if mine != wanted[full][1]:  # what they changed in between stands in both
                        combine(where, full, wanted, mine, name)
                elif kind == "D" or (at / file).exists():
                    wanted[full] = (name, None if kind == "D" else (at / file).read_bytes(), 0o755 if kind != "D" and os.access(at / file, os.X_OK) else 0o644)
                else:  # outside of the folders that are checked out here
                    data = subprocess.run(["git", "-C", str(at), "show", f"HEAD:{file}"], capture_output=True, check=True).stdout
                    mode = git(at, "ls-tree", "HEAD", "--", file).split()[0]
                    wanted[full] = (name, data, 0o755 if mode == "100755" else 0o644)
    changed = 0
    for full in sorted(laid | set(wanted)):
        to, pure = where / "src" / full, where / "pure" / full
        data, mode = (wanted[full][1], wanted[full][2]) if full in wanted else (pure.read_bytes() if pure.is_file() else None, pure.stat().st_mode & 0o777 if pure.is_file() else 0o644)
        if (to.read_bytes() if to.is_file() else None) == data:
            continue
        changed += 1
        if data is None:
            to.unlink()
            continue
        to.parent.mkdir(parents=True, exist_ok=True)
        to.write_bytes(data)
        to.chmod(mode)
    state.write_text(json.dumps(sorted(wanted)))
    print(f"{world}: {len(wanted)} files of {len(names)} packages, {changed} written")


def pinned(where, module):
    """the commit of a submodule that the world's Darling asks for"""
    commit = Path(f"{where / 'pure'}.commit")
    main = commit.read_text().strip() if commit.exists() else NEWEST
    line = git(CLONES / "darling", "ls-tree", main, "--", module).split()
    return line[2] if len(line) > 2 else ""


def combine(where, full, wanted, mine, name):
    """two packages change the same file: both changes, three ways over the untouched file"""
    import tempfile
    pure = where / "pure" / full
    with tempfile.TemporaryDirectory() as d:
        for n, data in (("one", wanted[full][1]), ("base", pure.read_bytes() if pure.is_file() else b""), ("two", mine)):
            (Path(d) / n).write_bytes(data)
        r = subprocess.run(["git", "merge-file", "-p", "one", "base", "two"], cwd=d, capture_output=True)
    if r.returncode:
        raise SystemExit(f"{full}: {wanted[full][0]} and {name} change the same lines")
    wanted[full] = (name, r.stdout, wanted[full][2])


def tests(name):
    """the tests that the package's commits bring or change, as files of its checkouts"""
    out = []
    for repo in read(name)["repositories"]:
        at = TREES / name / repo["repo"]
        base = git(at, "merge-base", "HEAD", NEWEST).strip()
        out += [at / f for f in git(at, "diff", "--name-only", "--diff-filter=d", base, "HEAD").split() if re.search(r"(^|/)tests/.*\.(c|m|mm|cpp|sh|swift)$", f)]
    return out


def run(world, files, parts, side):
    """what cloud/t.sh says about each test there: ok, FAIL, SKIP or NOT (built), and its last line"""
    env = {**os.environ, "LAB": str(LAB), "MACLAB_PARTS": str(LAB / parts), "SIDE": side, "LIMIT": os.environ.get("LIMIT", "100")}
    r = subprocess.run(["bash", str(HERE.parent / "cloud/world.sh"), "in", world, "bash", str(HERE.parent / "cloud/t.sh"), *map(str, files)], capture_output=True, text=True, errors="replace", env=env)
    (LAB / f"scratch/prove-{parts}.log").write_text(r.stdout + r.stderr)
    said = {}
    for line in (r.stdout + r.stderr).splitlines():
        m = re.match(r"(ok|FAIL|SKIP|NOT\w*)\s+(\S+?)-(?:x86_64|arm64)\b\s*(.*)", line)
        if m:
            said[m[2]] = (m[1], re.sub(r"\s+", " ", m[3])[:160])
    return said


def prove(world, names):
    from concurrent.futures import ThreadPoolExecutor
    files = {n: tests(n) for n in names}
    every = [f for n in names for f in files[n]]
    with ThreadPoolExecutor(2) as pool:
        before, after = pool.map(lambda a: run(world, every, *a), (("parts-pure", "pure"), (f"parts-{world}", "src")))
    for name in names:
        rows = [(f.stem, *before.get(f.stem, ("no answer", "")), *after.get(f.stem, ("no answer", ""))) for f in files[name]]
        (HERE / name / "results.tsv").write_text("test\twithout\tsaid\twith\tsaid\n" + "".join("\t".join(r) + "\n" for r in rows))
        for r in rows:
            print(f"{'proves' if r[1] != 'ok' and r[3] == 'ok' else 'passes both' if r[1] == r[3] == 'ok' else 'NOT PROVEN'}  {name}: {r[0]}: {r[1]} -> {r[3]}  {r[4] if r[3] != 'ok' else ''}")


def native(names):
    if sys.platform != "darwin":
        raise SystemExit("native is for a Mac: it asks genuine macOS")
    import tempfile
    from concurrent.futures import ThreadPoolExecutor
    sys.path.insert(0, str(HERE.parent / "mac-suite/suite"))
    sys.dont_write_bytecode = True
    import recipe
    ask = lambda *a: subprocess.run(a, capture_output=True, text=True).stdout.strip()
    sdk = ask("xcrun", "--show-sdk-path")
    system = f"macOS {ask('sw_vers', '-productVersion')} ({ask('sw_vers', '-buildVersion')}), {ask('uname', '-m')}, SDK {ask('xcrun', '--show-sdk-version')}"
    print(system)
    only = os.environ.get("ONLY", "")

    def ours(file):  # Java's frameworks are on every Mac, not all of their headers: ours, only where the SDK has none
        return [w for d in file.parents for h in d.glob("src/frameworks/Java*/include") for w in ("-idirafter", str(h))]

    def one(file):
        flags, libraries, main = recipe.recipe(file, sdk)
        if not main:
            return file.stem, "no test", ""
        with tempfile.TemporaryDirectory() as d:
            program = Path(d) / file.stem
            built = subprocess.run(["xcrun", "clang", "-isysroot", sdk, "-O1", "-w", "-fblocks", "-mmacosx-version-min=14.0", "-I", str(file.parent), *ours(file), *flags, str(file), "-o", str(program), *libraries], capture_output=True, text=True, errors="replace")
            if built.returncode:
                return file.stem, "NOT BUILT", " | ".join(built.stderr.strip().splitlines()[:6])[:900]
            results = []
            for _ in range(3):
                try:
                    r = subprocess.run([str(program)], cwd=d, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", timeout=float(os.environ.get("LIMIT", "90")))
                    code, said = r.returncode, r.stdout
                except subprocess.TimeoutExpired as e:
                    code, said = "no end", (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
                results.append("ok" if code == 0 else f"FAIL ({code})")
                if code == 0 and len(results) == 1:
                    break
            lines = [x.strip().replace("\t", " ") for x in said.strip().splitlines()]
            wrong = [x for x in lines if re.match(r"(FAIL|not ok|open)", x)]
            return file.stem, "/".join(dict.fromkeys(results)), " | ".join((wrong or lines)[-20:])[-1500:]

    for name in names:
        files = [f for f in tests(name) if f.suffix in (".c", ".m", ".mm", ".cpp") and re.search(only, f.stem)]
        with ThreadPoolExecutor(1) as pool:  # one after the other: some show windows or look at the screen
            rows = list(pool.map(one, files))
        (HERE / name / "mac.tsv").write_text(f"# {system}\ntest\tresult\tsaid\n" + "".join("\t".join(row) + "\n" for row in rows))
        for row in rows:
            print(f"{row[1]:10} {name}: {row[0]}  {row[2] if row[1] != 'ok' else ''}"[:600])


def send(names, yes):
    """a request for each repository of each package, from a copy (fork) in the owner's account"""
    if not names:
        raise SystemExit("send which package?")
    who = subprocess.run(["gh", "api", "user", "--jq", ".login"], capture_output=True, text=True).stdout.strip() or "OWNER"
    for name in names:
        package = read(name)
        for repo in package["repositories"]:
            at, full = TREES / name / repo["repo"], f"darlinghq/{repo['repo']}"
            text = HERE / name / f"{repo['repo']}.md"
            behind = git(at, "rev-list", "--count", f"HEAD..{NEWEST}").strip()
            if git(at, "status", "--porcelain").strip():
                raise SystemExit(f"{at} has changes that are in no commit")
            branch = re.search(r"ref: refs/heads/(\S+)", git(CLONES / repo["repo"], "ls-remote", "--symref", "origin", "HEAD"))[1]
            title = text.read_text().splitlines()[0].lstrip("# ") if text.exists() else package["title"]
            commits = git(at, "log", "--reverse", "--format=%h %s", f"{NEWEST}..HEAD").strip()
            print(f"== {full} <- {who}:{name}\n   {title}\n   {git(at, 'diff', '--shortstat', NEWEST, 'HEAD').strip()}, {behind} commits behind\n   " + commits.replace("\n", "\n   ")
                  + ("" if text.exists() else f"\n   MISSING: the text {text}"))
            if not yes:
                continue
            if behind != "0" or not text.exists():
                raise SystemExit("first: package.py refresh, and the text of the request")
            body = "\n".join(text.read_text().splitlines()[1:]).strip()
            for command in (["gh", "repo", "fork", full, "--clone=false"],
                            ["git", "-C", str(at), "push", f"https://github.com/{who}/{repo['repo']}.git", f"HEAD:refs/heads/{name}"],
                            ["gh", "pr", "create", "--repo", full, "--base", branch, "--head", f"{who}:{name}", "--title", title, "--body", body]):
                r = subprocess.run(command, capture_output=True, text=True)
                print("  ", " ".join(command[:4]), "->", (r.stdout + r.stderr).strip()[-300:])
                if r.returncode:
                    raise SystemExit("stopped here")
    if not yes:
        print("Nothing was sent. With the owner's yes: the same command with --yes")


def modules(where):
    text = (where / "pure/.gitmodules").read_text()
    for block in text.split("[submodule ")[1:]:
        path = re.search(r"path\s*=\s*(\S+)", block)
        if path:
            yield {"path": path[1]}


def show(name):
    p = read(name)
    print(f"== {name}: {p['title']}")
    for repo in p["repositories"]:
        at = TREES / name / repo["repo"]
        if at.exists():
            base = git(at, "merge-base", "HEAD", NEWEST).strip()
            print(f"   {repo['repo']}: {git(at, 'rev-list', '--count', f'{base}..HEAD').strip()} commits, {git(at, 'diff', '--shortstat', base, 'HEAD').strip()}; {git(at, 'rev-list', '--count', f'{base}..{NEWEST}').strip()} behind")


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("begin", "save", "say", "restore", "refresh", "lay", "prove", "native", "send", "show"):
        raise SystemExit(__doc__)
    what, names = sys.argv[1], sys.argv[2:]
    if what == "native":
        return native(packages(names))
    if what == "send":
        return send(packages([n for n in names if n != "--yes"]) if [n for n in names if n != "--yes"] else [], "--yes" in names)
    if what == "prove":
        return prove(names[0], packages(names[1:]))
    if what == "lay":
        return lay(names[0], packages(names[1:]) if names[1:] else [])
    names = packages(names)
    if what == "refresh":
        for repo in sorted({r["repo"] for n in names for r in read(n)["repositories"]}):
            clone(repo, True)
    for n in names:
        globals()[what](n)


if __name__ == "__main__":
    main()
