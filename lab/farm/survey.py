#!/usr/bin/env python3
"""survey.py [APP...]: what the apps of the farm need, read from their files without running them.
Writes LAB/farm/needs/APP.json, the libraries, names and methods that each asks the system for (compat/demand/demand.py says which of them Darling lacks:
demand.py LAB/farm/needs ROOT OVER), and LAB/farm/nibkeys/APP.json, what their interface files say (compat/shape/nibkeys.py report: what of that Darling never reads), and prints the files and folders of macOS that apps name in their programs and that Darling doesn't have.
Looks into every app that farm.py has fetched (LAB/farm/downloads). What it finds is a hint, not a fault: many programs only try a path and do without."""
import collections, concurrent.futures, json, os, re, shutil, subprocess, sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "compat/demand"))
import farm  # noqa: E402
import needs  # noqa: E402

DARLING = (farm.LAB / "builds/all95-lab/darling/opt/libexec/darling").resolve()
PATH = re.compile(rb"(?<![\w.~}/])/(?:System/Library|usr/(?:lib|bin|sbin|share|libexec)|Library|bin|sbin|private|Applications|System/Applications)/[\w .+@()-]+(?:/[\w .+@()-]+)*")
NOT = re.compile(r"/(?:Preferences|Caches|Logs|Application Support|homebrew|local|Keychains|Receipts|LaunchAgents|LaunchDaemons|PrivilegedHelperTools|Developer|Xcode)|\.(?:o|c|h|cc|cpp|rs|go|swift)$|/private/tmp|/private/var")


def named(token):
    """The paths that the programs of one app name."""
    out, to, known = set(), farm.LAB / "apps/new/survey" / token, farm.FARM / "paths" / token
    asked = farm.FARM / "needs" / f"{token}.json"
    nibs = farm.FARM / "nibkeys" / f"{token}.json"
    if known.exists() and asked.exists() and nibs.exists():
        return token, set(known.read_text().splitlines())
    try:
        farm.fetch(token, SPECS[token], to.parent)
        for p in to.rglob("*"):
            if p.is_file() and not p.is_symlink() and p.stat().st_size > 4096 and p.open("rb").read(4) in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"):
                out |= {m.decode().rstrip(" .") for m in PATH.findall(p.read_bytes())}
        found = needs.needs(to / "app", needs.INTEL if os.uname().machine == "x86_64" else needs.ARM)
        asked.write_text(json.dumps({**found, "token": token, "version": SPECS[token]["version"], "installs": 0, "app": [p.name for p in (to / "app").glob("*.app")]}))
        subprocess.run([sys.executable, "-I", str(Path(__file__).resolve().parent.parent / "compat/shape/nibkeys.py"), "collect", str(nibs), str(to / "app")], stderr=subprocess.DEVNULL)
        known.write_text("\n".join(sorted(out)))
    except Exception as e:
        print(f"{token}: {e}"[:150], file=sys.stderr)
    finally:
        subprocess.run(["chmod", "-R", "u+w", str(to)], capture_output=True)
        shutil.rmtree(to, ignore_errors=True)
    return token, out


SPECS = json.loads((farm.FARM / "list.json").read_text())


def main():
    os.environ.setdefault("SEVENZIP", subprocess.run(["nix", "build", "--impure", "--no-link", "--print-out-paths", "--expr", f"(import {os.environ['MACLAB_NIXPKGS']} {{}})._7zz"], capture_output=True, text=True).stdout.strip() + "/bin/7zz")
    tokens = sys.argv[1:] or sorted({p.name.split(".")[0] for p in (farm.FARM / "downloads").iterdir()} & SPECS.keys())
    for folder in ("paths", "needs", "nibkeys"):
        (farm.FARM / folder).mkdir(exist_ok=True)
    users = collections.defaultdict(set)
    with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("JOBS", "3"))) as pool:
        for token, paths in pool.map(named, tokens):
            for path in paths:
                users[path].add(token)
    gone = {p: u for p, u in users.items() if not NOT.search(p) and not os.path.lexists(f"{DARLING}{p}")}
    (farm.FARM / "paths.json").write_text(json.dumps({p: sorted(u) for p, u in users.items()}, indent=0))
    print(f"{len(tokens)} apps name {len(users)} paths of the system, {len(gone)} aren't there:")
    for p, u in sorted(gone.items(), key=lambda x: -len(x[1]))[:int(os.environ.get("TOP", "60"))]:
        print(f"  {len(u):3}  {p[:130]}   {', '.join(sorted(u)[:3])}")


main()
