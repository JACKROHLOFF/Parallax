"""upstream_index.py CLONES OUT [NAME...]: what Darling's newest sources and its unmerged requests define, so that nothing is written twice.
CLONES holds bare clones (refs/watch/main, refs/watch/prN or refs/watch/prhead/N, and branches in refs/watch/heads; see watch.py). OUT gets main-REPO.txt and requests-REPO.txt: a line for each method or function that is defined there.
Swift counts too: types, functions, and properties that others can use.
With NAMEs nothing is fetched or read again: tells where each of them is defined. A repository without refs/watch/main is named as never fetched, because "nothing found" would be wrong there. REPOS="A B" reads only these again."""
import concurrent.futures, os, re, subprocess, sys
from pathlib import Path

clones, out = Path(sys.argv[1]), Path(sys.argv[2])
METHOD = r"^[-+] *\("
DEFINES = re.compile(r"^(?:[-+] *\(|(?:[A-Za-z_][\w *]*\s\*?)([A-Za-z_]\w*)\()")
KINDS = ["*.m", "*.mm", "*.c", "*.cpp", "*.swift"]
SWIFT = re.compile(r"^\s*(?:@\w+(?:\([^)]*\))? +)*(?:(?:public|package|internal|open|nonisolated|static|final|class|indirect|mutating|override|convenience|required|fileprivate|private)(?:\([a-z]+\))? +)*(struct|class|enum|protocol|actor|typealias|func|var|let|macro)\s+`?(\w+)")


def git(repo, *args):
    return subprocess.run(["git", "-C", str(clones / repo), *args], capture_output=True).stdout.decode("utf-8", "replace")


def files_at_once(repo):
    """The clones hold no file contents. git grep would fetch them one by one, for hours; here they come in a few large pieces."""
    wanted = [l.split()[2] for l in git(repo, "ls-tree", "-r", "refs/watch/main").split("\n") if l.endswith(tuple(k[1:] for k in KINDS))]
    known = subprocess.run(["git", "-C", str(clones / repo), "cat-file", "--batch-check"], input="\n".join(wanted), capture_output=True, text=True, env={**os.environ, "GIT_NO_LAZY_FETCH": "1"}).stdout
    missing = [l.split()[0] for l in known.split("\n") if l.endswith("missing")]
    for i in range(0, len(missing), 4000):
        subprocess.run(["git", "-C", str(clones / repo), "-c", "fetch.negotiationAlgorithm=noop", "-c", "gc.auto=0", "fetch", "-q", "origin", "--no-tags", "--no-write-fetch-head", "--filter=blob:none", "--stdin"],
                       input="\n".join(missing[i:i + 4000]) + "\n", text=True, capture_output=True)
    return len(missing)


def swift_name(line):
    """The type, function or property that a line of Swift declares; not what is private or only local."""
    m = SWIFT.match(line)
    return m[2] if m and "private" not in line[:m.start(1)] and (m[1] not in ("var", "let") or re.search(r"\b(public|package|open)\b", line[:m.start(1)])) else ""


def selector(line):
    """The name of the method that starts on this line, or of the function."""
    if line[:1] in "-+":
        depth, bare = 0, ""
        for c in line:
            depth += (c == "(") - (c == ")")
            if depth <= 0:
                bare += c if c != ")" else " "
        parts = re.findall(r"(\w*)\s*:", bare)
        return "".join(p + ":" for p in parts) if parts else next(iter(re.findall(r"\w+", bare)), "")
    m = re.match(r"[A-Za-z_][\w *]*?\b([A-Za-z_]\w*)\(", line)
    return m[1] if m and not line.rstrip().endswith(";") else ""


def main_of(repo):
    files_at_once(repo)
    text = git(repo, "grep", "-hE", r"^([-+] *\(|[A-Za-z_][A-Za-z_0-9 *]* \*?[A-Za-z_][A-Za-z_0-9]*\()", "refs/watch/main", "--", *KINDS, ":!*tests/*")
    names = {n for l in text.split("\n") if l and (n := selector(l))}
    text = git(repo, "grep", "-hE", r"\b(struct|class|enum|protocol|actor|typealias|func|var|let|macro) +`?[A-Za-z_]", "refs/watch/main", "--", "*.swift", ":!*Tests/*")
    names = sorted(names | {n for l in text.split("\n") if (n := swift_name(l))})
    (out / f"main-{repo}.txt").write_text("\n".join(names) + "\n")
    return len(names)


def requests_of(repo, open_only=600):
    refs = [r for r in git(repo, "for-each-ref", "--no-merged", "refs/watch/main", "--format=%(refname)", "refs/watch/pr*", "refs/watch/prhead", "refs/watch/heads").split() if r]
    refs.sort(key=lambda r: -int(re.sub(r"\D", "", r.split("/")[-1]) or 0))
    rows = []
    for r in refs[:open_only]:
        swift = False
        for l in git(repo, "diff", "-U0", "--no-color", f"refs/watch/main...{r}", "--", *KINDS, ":!*tests/*").split("\n"):
            if l[:3] == "+++":
                swift = l.endswith(".swift")
            elif l[:1] == "+" and (n := swift_name(l[1:]) if swift else selector(l[1:])):
                rows.append(f"{n}\t{r.split('/')[-1]}")
    (out / f"requests-{repo}.txt").write_text("\n".join(sorted(set(rows))) + "\n")
    return len(refs)


if len(sys.argv) > 3:
    found = {n: [] for n in sys.argv[3:]}
    for f in sorted(out.glob("*.txt")):
        for l in f.read_text().split("\n"):
            name, _, request = l.partition("\t")
            for n in found:
                if name == n or (not n.endswith(":") and name.split(":")[0] == n):
                    found[n].append(f"{f.stem.split('-', 1)[1]}{' ' + request if request else ''} ({name})")
    for n, w in found.items():
        print(f"{n}: {'; '.join(sorted(set(w))[:6]) or 'nowhere'}")
else:
    out.mkdir(parents=True, exist_ok=True)
    repos = sorted(p.name for p in clones.iterdir() if (p / "HEAD").exists() or (p / ".git").exists())
    never = [r for r in repos if not git(r, "rev-parse", "-q", "--verify", "refs/watch/main").strip()]
    if never:
        print("never fetched, so unknown:", " ".join(never))
    only = os.environ.get("REPOS", "").split()
    repos = [r for r in repos if r not in never and (not only or r in only)]
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for r, n, p in zip(repos, pool.map(main_of, repos), pool.map(requests_of, repos)):
            print(f"{r}: {n} names, {p} unmerged requests")
