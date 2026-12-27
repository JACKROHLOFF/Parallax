#!/usr/bin/env python3
"""farm.py: real Mac apps by the hundred, run by themselves and judged. What it answers: how likely is it that an app that nobody has tried works, and what stands in the way most often?

farm.py list                                 LAB/farm/list.json: every app of Homebrew's public list that GitHub serves (about 2,000 for one kind of processor), with its checksum
farm.py run TAG PARTS [--sample N] [--seed S] [APP...]   fetch, open, use a little, judge. A sample is drawn at random but always the same for a seed, so two versions can be compared and nobody
                                             has picked the apps that work. Goes on where it stopped. LAB/farm/results/TAG/APP.json and .png. --again: also those that have a result
farm.py fetch [--sample N] [--seed S] [APP...]   only the downloads, for a run later on
farm.py report TAG [OLD]                     how many work, what stops the others, grouped by cause; with OLD what changed since. GAPS=40: the most called of what Darling lacks
farm.py why TAG APP                          everything about one app

SEAM=20: with the border recorder in the app (seam/), LAB/farm/results/TAG/APP.seam.txt.xz. With TEACH=1 the app also gets the answers that macOS gave it (farm/reference/seam-*; lists of BLIND are left out) wherever Darling's
differ, so it stays on macOS's way and one run shows every wrong answer along it: "seam.py wrong TAG" ranks them over all apps. TEACH=compare: the wrong answers are written down, the app keeps them.
SWAP=FILE: single methods of Darling do something else in this run: "nothing", "self" or "inherit" and then -[Class selector], a line each. Shows whether a method is the cause before anybody repairs it.
JOBS sandboxes at a time (3), GROUP apps in each (4). An app is thrown away after its run, its download stays in LAB/farm/downloads (KEEP_MB, 6000).
Programs from strangers only ever run in the lab's sandbox: no network, no files of ours, a memory limit."""
import collections, concurrent.futures, hashlib, json, os, platform, random, re, shutil, subprocess, sys, threading, time, stat, zipfile
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab"))
FARM, HERE = LAB / "farm", Path(__file__).resolve().parent
SYSTEM = {p.stem for d in ("Frameworks", "PrivateFrameworks") for p in (LAB / "builds/all95-lab/darling/opt/libexec/darling/System/Library" / d).glob("*.framework")}
LIMIT_MB = int(os.environ.get("LIMIT_MB", "130"))
# The kind of processor that the apps are run for: this computer's, unless ARCH says otherwise. MINE and OTHER are Homebrew's words for the two.
ARCH = os.environ.get("ARCH") or ("arm64" if platform.machine() in ("arm64", "aarch64") else "x86_64")
MINE, OTHER = ("arm", "intel") if ARCH == "arm64" else ("intel", "arm")
CPU = {"arm64": 0x100000C, "x86_64": 0x1000007}[ARCH]


# ---- which apps there are ----

def value(text, word):
    """The value of a line of a cask: the half for this processor if it has two."""
    m = re.search(rf'^\s*{word}\s+((?:.*,\s*\n)*.*)$', text, re.M)
    if not m:
        return None
    if two := re.search(rf'\b{MINE}:\s*(?:on_system_conditional\(macos:\s*)?"([^"]*)"', m[1]):
        return two[1]
    one = re.match(r'"([^"]*)"', m[1])
    return one[1] if one else None


def fill(text, version, arch):
    parts = version.split(",")
    dots = parts[0].split(".")
    known = {"version": version, "arch": arch or "", "version.csv.first": parts[0], "version.csv.second": parts[1] if len(parts) > 1 else "", "version.before_comma": parts[0], "version.after_comma": parts[-1], "version.major": dots[0],
             "version.minor": dots[1] if len(dots) > 1 else "", "version.patch": dots[2] if len(dots) > 2 else "", "version.major_minor": ".".join(dots[:2]), "version.major_minor_patch": ".".join(dots[:3]),
             "version.no_dots": version.replace(".", ""), "version.dots_to_underscores": version.replace(".", "_"), "version.dots_to_hyphens": version.replace(".", "-")}
    out = re.sub(r"#\{([\w.]+)\}", lambda m: known.get(m[1], m[0]), text)
    return None if "#{" in out else out


def cask(text, anywhere=bool(os.environ.get("ANYWHERE"))):
    """What a cask says for the processor ARCH: (spec, None), or (None, why not). pin.py reads old casks with it too."""
    # what counts for the newest macOS and this processor: the parts for older systems, the other one and Linux are cut out
    text = re.sub(r"^  on_(?:\w+ :or_older|arm|linux|\w+) do\n(.*?)^  end\n", lambda m: "" if re.match(rf"  on_(\w+ :or_older|{OTHER}|linux)", m[0]) else m[1], text, flags=re.S | re.M)
    text = re.sub(r"^  (livecheck|zap|uninstall|caveats)\b.*?(?=^  \w|^end)", "", text, flags=re.S | re.M)
    app = re.findall(r'^\s*app "([^"]+\.app)"', text, re.M)
    version, arch, url, digest = value(text, "version"), value(text, "arch"), value(text, "url"), value(text, "sha256")
    if not app or not version or not url or not anywhere and "github.com" not in url and "sourceforge.net" not in url:
        return None, "no app, or another place"
    url = fill(url, version, arch)
    if not url or url.endswith((".pkg", ".tar.zst")):
        return None, "address not understood"
    if ARCH == "x86_64" and re.search(r"arm64|aarch64|apple-?silicon", url, re.I) and not re.search(r"x86|x64|intel|universal", url, re.I):
        return None, "not for this processor, or given up"
    return {"url": url, "sha256": digest if digest and len(digest) == 64 else None, "app": app[0].split("/")[-1], "version": version}, None


def listing():
    casks = FARM / "casks"
    if not casks.exists():
        subprocess.run(["git", "clone", "-q", "--depth", "1", "https://github.com/Homebrew/homebrew-cask", str(casks)], check=True)
    out, no = {}, collections.Counter()
    for p in sorted((casks / "Casks").rglob("*.rb")):
        text = p.read_text()
        if p.stem.startswith("font-") or "@" in p.stem:
            continue
        if re.search(rf"depends_on arch: :{'x86_64' if ARCH == 'arm64' else 'arm64'}|^\s*(deprecate|disable)!", text, re.M):
            no["not for this processor, or given up"] += 1
            continue
        spec, why = cask(text)
        if why:
            no[why] += 1
            continue
        out[p.stem] = spec
    FARM.mkdir(exist_ok=True)
    (FARM / "list.json").write_text(json.dumps(out, indent=0))
    print(len(out), "apps;", dict(no))


# ---- getting one ----

def checksum(file):
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def listed():
    """The apps that there are: LAB/farm/list.json, or the file that FARM_LIST names (pin.py writes one with the versions that macOS recorded)."""
    return json.loads(Path(os.environ.get("FARM_LIST") or FARM / "list.json").read_text())


def download(token, spec):
    downloads = FARM / "downloads"
    downloads.mkdir(exist_ok=True)
    file = downloads / (token + "".join(re.findall(r"(\.(?:tar\.\w+|dmg|zip|7z|tgz|tbz|tar))$", spec["url"].split("?")[0], re.I)[-1:] or [".bin"]))
    if file.exists() and spec["sha256"] and checksum(file) != spec["sha256"]:  # another version that was fetched before must not be tested in its place
        file.unlink()
    if not file.exists():
        part = downloads / (token + ".part")
        while part.exists() and time.time() - part.stat().st_mtime < 20 and not file.exists(): time.sleep(1)  # somebody else is fetching it
        if file.exists(): return file
        r = subprocess.run(["curl", "-sSfL", "--retry", "2", "-m", os.environ.get("FETCH_SECONDS", "90"), "--max-filesize", str(LIMIT_MB << 20), "-o", str(part), spec["url"]], capture_output=True, text=True)
        if r.returncode:
            part.unlink(missing_ok=True)
            raise RuntimeError("not fetched: " + ("too large" if r.returncode == 63 else r.stderr.strip()[-120:]))
        if spec["sha256"] and checksum(part) != spec["sha256"]:
            part.unlink()
            raise RuntimeError("not fetched: another checksum")
        part.rename(file)
    return file


def seven_zip():
    if "SEVENZIP" not in os.environ:
        os.environ.setdefault("SEVENZIP", subprocess.run(["nix", "build", "--impure", "--no-link", "--print-out-paths", "--expr", f"(import {os.environ['MACLAB_NIXPKGS']} {{}})._7zz"], capture_output=True, text=True).stdout.strip() + "/bin/7zz")
    return os.environ["SEVENZIP"]


def put_links(links, at):
    """7-Zip leaves an empty file where an archive has a link that leads through another link, as all frameworks have them (Sparkle -> Versions/Current/Sparkle) and many libraries.
    The app then seems to have faults that are ours: "the updater failed to start", "file too short". So the links are made again as the archive names them: LINKS is [(name, target)]."""
    at = at.resolve()
    for name, target in links:
        link = at / name
        if ".." in link.parts or link.is_symlink() or not link.parent.is_dir() or at not in [link.parent.resolve(), *link.parent.resolve().parents] or target.startswith("/"):
            continue
        if link.is_file() and link.stat().st_size == 0 or not link.exists():
            link.unlink(missing_ok=True)
            link.symlink_to(target)


def links_in(file, seven):
    if zipfile.is_zipfile(file):
        with zipfile.ZipFile(file) as z:
            return [(one.filename, z.read(one).decode()) for one in z.infolist() if stat.S_ISLNK(one.external_attr >> 16)]
    told = subprocess.run([seven, "l", "-slt", str(file)], capture_output=True, timeout=120).stdout.decode("utf-8", "replace")
    return re.findall(r"^Path = (.+)\n(?:.+\n)*?Symbolic Link = (.+)$", told, re.M)


def plain_in(file, seven):
    """The small files that the archive itself calls ordinary ("Mode = -rw-r--r--"), as APP.app/...: they are no links, whatever stands in them"""
    if zipfile.is_zipfile(file):
        with zipfile.ZipFile(file) as z: some = [one.filename for one in z.infolist() if one.external_attr >> 16 and stat.S_ISREG(one.external_attr >> 16) and one.file_size < 300]
    else:
        told = subprocess.run([seven, "l", "-slt", str(file)], capture_output=True, timeout=120).stdout.decode("utf-8", "replace")
        some = [m[1] for b in told.split("\n\n") if re.search(r"^Mode = -", b, re.M) and (n := re.search(r"^Size = (\d+)$", b, re.M)) and int(n[1]) < 300 and (m := re.search(r"^Path = (.+)$", b, re.M))]
    return [m[1] for x in some if (m := re.search(r"([^/]+\.app/.+)$", x))]


def fetch(token, spec, base=LAB / "apps/new"):
    """The app, unpacked in BASE/TOKEN/app. Raises with a reason."""
    to, file = base / token, download(token, spec)
    shutil.rmtree(to, ignore_errors=True)
    (to / "app").mkdir(parents=True)
    seven, todo, rounds, plain_files = seven_zip(), [file], 0, []
    try:
        while todo and rounds < 6:
            rounds += 1
            f, at = todo.pop(0), to / f"x{rounds}"
            if re.search(r"\.(tar|tgz|tbz|tar\.\w+)$", f.name):
                at.mkdir()
                subprocess.run(["tar", "-xf", str(f), "-C", str(at)], capture_output=True, timeout=120)
            else:
                subprocess.run([seven, "x", "-y", "-snld", "-bso0", "-bsp0", f"-o{at}", str(f)], capture_output=True, timeout=120)
                if at.exists():
                    put_links(links_in(f, seven), at)
                    plain_files += plain_in(f, seven)
            if not at.exists():
                continue
            found = [p for p in at.rglob("*.app") if p.is_dir() and ".app/" not in str(p.relative_to(at)) and "__MACOSX" not in str(p)]
            if found:
                best = next((p for p in found if p.name == spec["app"]), max(found, key=lambda p: sum(1 for _ in p.rglob("*"))))
                shutil.move(str(best), str(to / "app" / best.name))
                break
            todo += [p for p in at.rglob("*") if p.is_file() and (p.suffix.lower() in (".dmg", ".zip", ".hfs", ".apfs", ".tar", ".img") or p.name.endswith("~"))]
        apps = list((to / "app").glob("*.app"))
        if not apps:
            raise RuntimeError("not unpacked")
    finally:
        for x in to.glob("x*"):
            subprocess.run(["chmod", "-R", "u+w", str(x)], capture_output=True)
            shutil.rmtree(x, ignore_errors=True)
    (to / "plain-files").write_text("\n".join(plain_files))
    subprocess.run([sys.executable, str(HERE.parent / "mac-suite/suite/fixlinks.py"), str(apps[0])], capture_output=True, env={**os.environ, "FARM_PLAIN": str(to / "plain-files")})
    programs = [p for p in (apps[0] / "Contents/MacOS").glob("*") if p.is_file()] if (apps[0] / "Contents/MacOS").is_dir() else []
    for p in programs:
        p.chmod(0o755)
    for p in apps[0].rglob("*"):  # 7-Zip forgets which files are programs in some images
        if p.is_file() and not p.is_symlink() and p.stat().st_size > 4096 and p.open("rb").read(4) in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"):
            p.chmod(0o755)
    if programs and not any(ours(p) for p in programs):
        raise RuntimeError("only for Intel" if ARCH == "arm64" else "only for Apple Silicon")
    subprocess.run(["chmod", "-R", "a+rX", str(to)])


def ours(p):
    """Is the program (also) for this processor?"""
    d = p.open("rb").read(4096)
    if d[:4] == b"\xcf\xfa\xed\xfe":
        return int.from_bytes(d[4:8], "little") == CPU
    if d[:4] == b"\xca\xfe\xba\xbe":
        return any(int.from_bytes(d[8 + 20 * i:12 + 20 * i], "big") == CPU for i in range(min(d[7], 8)))
    return d[:2] == b"#!"


# ---- judging ----

CAUSES = [("library missing", r"dyld: Library not loaded: (\S+)"), ("name missing", r"Symbol not found: (\S+)"), ("missing function called", r"Darling doesn't have this function yet: (_\$\S+)"),
          ("exception", r"uncaught exception '(\w+)', reason: '(.{0,160})"), ("exception", r"\*\*\* Terminating app due to (.{0,200})"), ("Swift stopped", r"(?:Fatal error|fatalError)[:.]? ?(.{0,160})"), ("not written yet", r"(\S*nimplemented\S* ?.{0,120})"),
          ("assertion", r"(?:Assertion failed|assertion failed|ASSERT)[:]? ?(.{0,140})"), ("a helper isn't there", r"(posix_spawn\S* failed.{0,80}|No such file or directory.{0,60})"), ("panic", r"panicked at ([^\n]*\n?.{0,140})(?s:.*)"), ("Java or Electron", r"(.{0,40}FATAL.{0,140})")]
GAP = [("method", r"Darling doesn't have this method yet: (\S+ \S+\]) "), ("function", r"Darling doesn't have this function yet: (\S+)"), ("placeholder class", r"Stub called: (\S+ in \S+)"), ("placeholder", r"^STUB: (\S+)"),
       ("library", r"Darling doesn't have (/\S+),"), ("name", r"going on without (\S+), which"), ("not written yet", r"((?:Unimplemented|UNIMPLEMENTED|unimplemented)[^\n]{0,80})")]


def plain(text):
    return re.sub(r"0x[0-9a-fA-F]+|\b[0-9a-f]{8,}\b|\d{4,}", "N", text).strip()


def crash(text):
    """The end of a crash in a few words: the function that died and the first callers that are of another library."""
    if "\nTHREAD " in text:  # ARM's debugger script: every thread; the one that died tells where it was interrupted
        threads = text.split("\nTHREAD ")[1:]
        text = "at " + next((t for t in threads if "INTERRUPTED" in t or "_sig_restorer" in t), threads[0]).partition("\n")[2].strip()
    frames = [m.groups() for m in re.finditer(r"^(?:at |   ?)?(\S.*?)\s{2,}(\S+?)(?:\+0x[0-9a-f]+)?$", text[text.rfind("\nat ") + 1:], re.M)]
    frames = [(lib.removeprefix("at ").strip(), re.sub(r"17h[0-9a-f]{16}E$|Cs\w{10,13}_", "", name)) for lib, name in frames if name not in ("__pthread_start", "_thread_start", "_start")]
    out = frames[:1]
    for lib, name in frames[1:]:
        if lib != out[-1][0] and len(out) < 4:
            out.append((lib, name))
    return " < ".join(f"{name[:70]} ({lib})" if i == 0 or lib != out[i - 1][0] else name for i, (lib, name) in enumerate(out))


def judge(r):
    """(state, cause). States, best first: works, draws, blank, runs, ends, dead; none: it never got to a run."""
    if "trouble" in r and "log" not in r:
        return "none", r["trouble"][:80]
    log, code = r.get("log", ""), r.get("code")
    why = ""
    for kind, pattern in CAUSES:
        hits = re.findall(pattern, log)
        if hits:
            hit = hits[-1]
            why = f"{kind}: {plain(' '.join(hit) if isinstance(hit, tuple) else hit)[:150]}"
            break
    if not why and r.get("callers"):
        why = ("crash: " if (code or 0) > 128 else "waits in ") + crash(r["callers"])[:230]
    fell = [s for s, v in r.get("steps", {}).items() if v.startswith("ended") and s != "quit"]
    if r.get("alive") and r.get("windows"):
        if r.get("colours", 0) < 12:
            return "blank", why or "a window with nothing in it"
        if fell:
            return "ends", why or f"after {fell[0]}: code {code}"
        quit = r["steps"].get("quit", "")
        return ("works", "") if quit == "ended with 0" else ("draws", f"Quit {quit}" + (f"; {why}" if why and quit.startswith("ended") else ""))
    if r.get("alive"):
        if r.get("menu bar only") and ((r.get("use") or {}).get("status") or {}).get("items"):
            return "works", ""
        return "runs", why or ("neither a window nor an item in the menu bar" if r.get("menu bar only") else "no window")
    if code == 0:
        return "ends", why or "ended by itself with 0"
    return "dead", why or f"ended with {code}" + (f" (signal {code - 128})" if code and code > 128 else "")


ORDER = ["proven", "bypassed", "partly", "works", "draws", "blank", "runs", "ends", "dead", "none"]
SHOWS = ("proven", "bypassed", "partly", "works", "draws")


# ---- does it do its work, or does it only look like it? ----

DOCUMENTED = dict(l.split("\t")[:2] for l in (HERE.parent / "compat/shape/empty.tsv").read_text().splitlines() if l)  # by compat/shape/empty.py
DOCUMENTED |= {l.split("\t")[0]: "empty here" for l in (HERE.parent / "compat/shape/empty-here.tsv").read_text().splitlines() if l}  # judged by hand, with the reason


def meant_to_be_empty(name):
    """Apple's documentation says that the method does nothing, or, where it doesn't know the method, the name does: a call that tells a class below something, or asks whether it wants something."""
    if verdict := DOCUMENTED.get(name.removeprefix("~")):
        if verdict.split()[0] != "undescribed" and not (verdict.startswith("wanted") and re.search(r"[ ](?:did|will|view(?:Did|Will))[A-Z]", name)):
            return verdict.startswith("empty")
    selector = name.split(" ")[-1].rstrip("]")
    return bool(re.match(r"(?:\w+?(?:Did|Will|Should)[A-Z]|(?:did|will|should|wants|prefers|accepts|allows|supports|needs|is|has|can)[A-Z])", selector)) and not selector.startswith("set")


def bypassed(r):
    """{(kind, name): first step}: what the app asked of Darling and didn't get although nothing failed: a method or function that isn't there and was answered with nothing, a placeholder,
    a method that is there and does nothing. The witness's marks in the log say which step of the use met it first."""
    out, step = {}, "start"
    for line in r.get("log", "").splitlines():
        if m := re.match(r"WITNESS step (.*)", line):
            step = m[1]
        elif m := re.match(r"WITNESS hollow (.*)", line):
            if not meant_to_be_empty(m[1]):
                out.setdefault(("hollow", m[1]), step)
        elif m := re.match(r"WITNESS kept (\S+ \S+\]) (\S+)", line):
            out.setdefault(("kept, no effect", m[1]), step)
        else:
            for kind, pattern in GAP:
                for g in re.findall(pattern, line):
                    out.setdefault((kind, plain(g)), step)
    return out


def errors(r):
    """{(domain, code, who in the system made it): what it was about}: errors that the app was given. Most apps go on without a word, so nobody hears of them. Those that the app made itself don't count."""
    out = {}
    for domain, code, who, about in re.findall(r"^WITNESS error (\S+) (-?\d+) by (.*?) \| ?(.*)$", r.get("log", ""), re.M):
        library, _, name = who.split(" < ")[0].partition("  ")
        if library.endswith(".dylib") or library in SYSTEM:
            out.setdefault((domain, code, plain(f"{library} {re.sub(r'[+]0x[0-9a-f]+$', '', name)}")), about)
    return out


def problems(r):
    """[(what, which)]: checks of farm_use.py that failed. `which` is said so that the same trouble in two apps reads the same."""
    use, out = r.get("use") or {}, []
    if use.get("trouble"):
        return [("not checked", use["trouble"])]
    texts, typed, document, commands = use.get("texts") or {}, use.get("typing"), use.get("document"), use.get("commands") or {}
    if len(texts.get("undrawn", [])) >= max(1, texts.get("count", 0) * 0.1):
        out.append(("text not drawn", texts["undrawn"][0].split(":")[0]))
    if len(texts.get("unread", [])) >= max(2, texts.get("to read", 0) * 0.34):
        out.append(("text can't be read", texts["unread"][0].split(":")[0]))
    out += [("table without rows", t.split(" with")[0]) for t in texts.get("tables without rows", [])[:2]]
    if typed:
        out += [("typing", f"{word} in {typed['field']}") for key, word in (("arrives", "doesn't arrive"), ("copied", "can't be copied"), ("taken back", "can't be taken back")) if typed.get(key) is False]
    if document and document["result"] != "shown":
        out.append(("document", f"{document['kind']}: {document['result']}"[:110]))
    if document and document.get("saves it") is False:
        out.append(("document", "what was typed into it isn't in the file after Cmd+S"))
    out += [("command", re.sub(r"^.*\[(\S+)\]: ", r"\1 ", w)) for w in commands.get("wrong", []) if "[" in w]
    out += [("command raises", plain(re.sub(r"^.*?\[(\S+)\]: ", r"\1 ", e))[:140]) for e in commands.get("exceptions", [])]
    if status := use.get("status"):
        out += [("status item", "shows nothing")] * bool(status["shows nothing"]) + [("status item", f"a click does nothing: {s}") for s in status["silent"]]
        out += [("status item raises", plain(e)[:140]) for e in status.get("exceptions", [])]
    # An app may quit in good order with its last window: Goxel and Manila do that on macOS as well. Where macOS keeps it running, against.py says so.
    if commands.get("ended by") and not re.search(r"\bclose\w*:\]: 0$", commands["ended by"], re.I):
        out.append(("command ends the app", re.sub(r"^.*\[(\S+)\]: ", r"\1 ", commands["ended by"])))
    if commands.get("tried", 0) >= 4 and len(commands["silent"]) > commands["tried"] / 2:
        out.append(("commands do nothing", f"more than half"))
    log = r.get("log", "")
    for view in {json.dumps(v, sort_keys=True): v for views in (use.get("web") or {}).values() for v in views}.values():
        if view.get("hidden") or min(view.get("at", [0, 0, 0, 0])[2:]) < 40:
            continue
        asked = "WITNESS web load" in log
        if view.get("silent") or view.get("trouble"):
            out.append(("web view", "the page doesn't answer"))
        elif view.get("address") == "about:blank" and view.get("elements", 0) <= 3:
            out.append(("web view", "stays empty after the app gave it a page" if asked else "never given a page"))
        elif view.get("read", 1) < 0.34:
            out.append(("web view", "its text isn't on the screen"))
        out += [("web script", plain(e)[:140]) for e in (view.get("said") or [])[:3] if e.startswith(("error", "rejected", "not loaded"))]
    out += [("swallowed exception", plain(e)[:140]) for e in dict.fromkeys(re.findall(r"^WITNESS exception (\S.*)", log, re.M)) if not e.startswith("from \"press")]
    if stalls := [int(n) for n in re.findall(r"^WITNESS stall (\d+) ms", log, re.M) if int(n) > 3000]:
        out.append(("doesn't answer for seconds", "more than 10 s" if max(stalls) > 10000 else "3 to 10 s"))
    return list(dict.fromkeys(out))


def evidence(r):
    """What was seen to do its work. An app without any of it may be fine, but nobody knows."""
    use = r.get("use") or {}
    texts, commands = use.get("texts") or {}, use.get("commands") or {}
    return [name for name, seen in (("text", texts.get("count", 0) > len(texts.get("undrawn", []))), ("typing", (use.get("typing") or {}).get("arrives")), ("document", (use.get("document") or {}).get("result") == "shown"), ("saving", (use.get("document") or {}).get("saves it")),
                                    ("status item", (use.get("status") or {}).get("answers")), ("commands", commands.get("answered"))) if seen]


def grade(r):
    """judge(), and for an app that shows something how much of that is real: proven (every check that applies passed, at least one of them by something that the app did, and nothing that it
    asked for was missing), bypassed (passed, but something that it asked for was answered with nothing), partly (a check failed). Works: it shows something, and there was nothing to check."""
    state, why = judge(r)
    if state not in ("works", "draws") or not r.get("use"):
        return state, why
    if bad := problems(r):
        return "partly", "; ".join(f"{a}: {b}" for a, b in bad)[:300]
    if not set(evidence(r)) - {"text"}:
        return "works", "but nothing in it was seen to do its work"
    if gone := bypassed(r):
        return "bypassed", f"{len(gone)}: " + ", ".join(name for _, name in gone)[:250]
    return "proven", ""


def funnel(results, states):
    """How far the apps come, check by check, and the causes that they share."""
    seen = {t: r for t, r in results.items() if (r.get("use") or {}).get("windows") or (r.get("use") or {}).get("status")}
    if not seen:
        return
    use = [r["use"] for r in seen.values()]
    texts = [u["texts"] for u in use if (u.get("texts") or {}).get("count")]
    typed, documents, commands = [u["typing"] for u in use if u.get("typing")], [u["document"] for u in use if u.get("document")], [u["commands"] for u in use if u.get("commands")]
    n = lambda xs: sum(map(bool, xs))
    status = [u["status"] for u in use if u.get("status")]
    print(f"\nwhat {len(seen)} apps with a window or an item in the menu bar really do:")
    print(f"  menu bar items         {sum(s['answers'] for s in status)} of {sum(s['items'] for s in status)} answer a click, {sum(s['shows nothing'] for s in status)} show nothing ({len(status)} apps)")
    print(f"  text is drawn          {n(len(t['undrawn']) < max(1, t['count'] * 0.1) for t in texts)} of {len(texts)} apps with labels")
    reads = [t for t in texts if t.get("to read")]
    print(f"  text can be read       {sum(t['read'] for t in reads)} of {sum(t['to read'] for t in reads)} labels in {len(reads)} apps; {n(t.get('words in the picture') for t in texts)} apps show words")
    print(f"  typing arrives         {n(t['arrives'] for t in typed)} of {len(typed)} with a field; copied {n(t.get('copied') for t in typed)}, taken back {n(t.get('taken back') for t in typed)}")
    print(f"  opens its documents    {n(d['result'] == 'shown' for d in documents)} of {len(documents)} that say they open a kind we can make; {n(d.get('takes a word') for d in documents)} take a word more, {n(d.get('saves it') for d in documents)} save it")
    print(f"  menu commands          {sum(c['tried'] for c in commands)} tried, {sum(c['answered'] for c in commands)} do something, {sum(len(c['silent']) for c in commands)} nothing, {sum(len(c['exceptions']) for c in commands)} raise, {n(c['ended by'] for c in commands)} end the app")
    causes = collections.defaultdict(set)
    for t, r in seen.items():
        for what, which in problems(r):
            causes[what, which].add(t)
        for c in (r["use"].get("commands") or {}).get("silent", []):
            selector = re.search(r"\[(\S+)\]$", c)[1]
            causes["does nothing", selector].add(t)
    print("\nshared causes of checks that failed:")
    for (what, which), apps in sorted(causes.items(), key=lambda c: -len(c[1]))[:int(os.environ.get("CAUSES", "25"))]:
        print(f"  {len(apps):3}  {what}: {which[:150]}   {', '.join(sorted(apps)[:4])}")
    gone = collections.defaultdict(set)
    for t, r in seen.items():
        for key in bypassed(r):
            gone[key].add(t)
    print("\nasked for and answered with nothing, although the app went on:")
    for (kind, name), apps in sorted(gone.items(), key=lambda c: -len(c[1]))[:int(os.environ.get("CAUSES", "25"))]:
        print(f"  {len(apps):3}  {kind:18} {name[:120]}")
    given = collections.defaultdict(dict)
    for t, r in results.items():
        for key, about in errors(r).items():
            given[key][t] = about
    wrote = collections.defaultdict(set)
    for t, r in results.items():
        for kind, who, text in re.findall(r"^WITNESS log (\w+) by (\S.*?): (.*)", r.get("log", ""), re.M):
            wrote[kind, who, plain(text)[:150]].add(t)
    if wrote:
        print("\nwhat libraries and apps wrote to the system log as an error or a fault:")
    for (kind, who, text), apps in sorted(wrote.items(), key=lambda c: -len(c[1]))[:int(os.environ.get("CAUSES", "25"))]:
        print(f"  {len(apps):3}  {kind} by {who}: {text}   {', '.join(sorted(apps)[:3])}")
    if given:
        print("\nerrors that the system gave to an app:")
    for (domain, code, who), apps in sorted(given.items(), key=lambda c: -len(c[1]))[:int(os.environ.get("CAUSES", "25"))]:
        print(f"  {len(apps):3}  {domain} {code} by {who[:110]}   {', '.join(sorted(apps)[:3])}   {next((a for a in apps.values() if a), '')[:90]}")




def load(tag):
    out = {}
    for p in sorted((FARM / "results" / tag).glob("*.json")):
        try:
            out[p.stem] = json.loads(p.read_text())
        except ValueError:
            pass
    return out


def gaps(log):
    return {(kind, plain(g)) for kind, pattern in GAP for g in re.findall(pattern, log, re.M)}


# ---- commands ----

def run(tag, parts, tokens, again):
    specs, results = listed(), FARM / "results" / tag
    results.mkdir(parents=True, exist_ok=True)
    os.chmod(results, 0o777)
    for t in [t for t in tokens if t not in specs]:
        print(f"{t} isn't in the list: nothing for this processor, or not on GitHub")
    tokens = [t for t in tokens if t in specs]
    todo = [t for t in tokens if again or not (results / f"{t}.json").exists()]
    if parts != "none":  # as they are now: what is built and laid in the meantime must not get into this run
        frozen = FARM / "parts" / tag
        if again or not frozen.exists():
            subprocess.run(["rm", "-rf", str(frozen)], check=True)
            frozen.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["cp", "-al", str(Path(parts).resolve()), str(frozen)], check=True)
        parts = str(frozen)
        os.utime(frozen)  # the copy came with the date of what it was made from: every run's would be equally old
        for old in sorted((p for p in frozen.parent.iterdir() if p != frozen), key=lambda p: p.stat().st_mtime)[:-20]:  # (they are hard links; with 5, one of several runs at a time lost its Darling: "Can't find source path")
            subprocess.run(["rm", "-rf", str(old)])
    watch(parts, results)
    if os.environ.get("TEACH"):
        teach(todo)
    if plan := os.environ.get("SWAP"):  # other behaviour for single methods in every app of this run (mac-suite/suite/swap.m)
        subprocess.run(["bash", str(HERE.parent / "cloud/probe.sh"), "swap"], check=True)
        (LAB / "probes/swap").mkdir(exist_ok=True)
        shutil.copy(plan, LAB / "probes/swap" / tag)
        os.chmod(LAB / "probes/swap" / tag, 0o644)
        os.environ["SWAP"] = tag
    group, jobs = int(os.environ.get("GROUP", "4")), int(os.environ.get("JOBS", "3"))
    apps = LAB / "apps/new" / f"farm-{tag}"  # each run has its own: two at a time may well look at the same app
    ready, lock, done = [], threading.Condition(), {"fetching": True}

    import against
    ways = {}
    for t, r in against.genuine(blind=not os.environ.get("SHUT")).items():  # SHUT=1: the recordings of the lists in reference/BLIND stay closed, also to this program
        there = r.get("use") or {}
        if there.get("eye"):
            ways.setdefault(t, {})["eye"] = [c["label"] for c in there["eye"].get("clicks", [])]
        if road := [f["name"] for f in (there.get("explored") or {}).get("functions", [])]:
            ways.setdefault(t, {})["road"] = road
    if os.environ.get("ONLY"):  # FILE from "functions.py again OLD": only the functions that failed then, and nothing else about the app
        only = json.loads(Path(os.environ["ONLY"]).read_text())
        tokens = [t for t in tokens if only.get(t)] or sys.exit("nothing of these apps failed")
        todo = [t for t in todo if t in tokens]
        ways = {t: {"only": only[t]} for t in tokens}

    def get(token):
        try:
            fetch(token, specs[token], apps)
            if token in ways:  # the same labels are clicked in the same order as on the genuine macOS
                (apps / token / "path.json").write_text(json.dumps(ways[token]))
        except Exception as e:
            (results / f"{token}.json").write_text(json.dumps({"app": token, "trouble": str(e) or type(e).__name__}))
            shutil.rmtree(apps / token, ignore_errors=True)
            return
        with lock:
            ready.append(token)
            lock.notify_all()

    def work():
        while True:
            with lock:
                lock.wait_for(lambda: len(ready) >= group or not done["fetching"])
                mine = [ready.pop(0) for _ in range(min(group, len(ready)))]
                lock.notify_all()  # there is room for the next ones
                if not mine:
                    return
            look(tag, parts, mine, results)
            for t in mine:
                subprocess.run(["chmod", "-R", "u+w", str(apps / t)], capture_output=True)
                shutil.rmtree(apps / t, ignore_errors=True)

    begin = time.monotonic()
    workers = [threading.Thread(target=work) for _ in range(jobs)]
    for w in workers:
        w.start()
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for i in range(0, len(todo), 8):  # not everything at once: unpacked apps are large
            with lock:
                lock.wait_for(lambda: len(ready) < 3 * group, timeout=600)
            list(pool.map(get, todo[i:i + 8]))
    with lock:
        done["fetching"] = False
        lock.notify_all()
    for w in workers:
        w.join()
    print(f"{len(todo)} apps in {time.monotonic() - begin:.0f} s")
    report(tag)
    if os.environ.get("EXPLORE", "1") == "1":  # what a number rests on goes into the repository with it
        subprocess.run([sys.executable, "-B", str(HERE / "keep.py"), "pack", tag, parts])


def watch(parts, results):
    """What the witness looks out for: methods of this Darling that do nothing, properties that it keeps and nobody looks at. The second list comes from the source, so only with our own parts."""
    shape, facts, hollow, kept = HERE.parent / "compat/shape", str(LAB / "scratch/shape/facts.json"), results / "hollow.txt", results / "kept.txt"
    over = [f"{parts}/libexec/darling"] if parts != "none" else []
    jobs = [subprocess.Popen([sys.executable, str(shape / "hollow.py"), facts, str(LAB / "builds/all95-lab/darling/opt/libexec/darling"), *over], env={**os.environ, "OUT": str(hollow)}, stdout=(results / "hollow.log").open("w"))]
    if over:
        jobs.append(subprocess.Popen([sys.executable, str(shape / "inert.py"), facts, str(LAB / "src/darling-work")], env={**os.environ, "OUT": str(kept)}, stdout=(results / "kept.log").open("w")))
    for j in jobs:
        j.wait()
    subprocess.run(["bash", str(HERE.parent / "cloud/probe.sh"), "witness"], check=True)  # without it the apps run all the same and nobody notices that no one looked
    (LAB / "probes/hollow.txt").write_text((hollow.read_text() if hollow.exists() else "") + "".join("~" + line + "\n" for line in (kept.read_text().splitlines() if kept.exists() else [])))


def teach(tokens):
    """LAB/probes/teach/APP.txt: macOS's answers to the app, for the border recorder"""
    subprocess.run(["bash", str(HERE.parent / "cloud/probe.sh"), "seam"], check=True)
    sys.path.insert(0, str(HERE.parent / "seam"))
    import seam
    to, blind = LAB / "probes/teach", set((HERE / "reference/BLIND").read_text().split("#")[0].split())
    to.mkdir(parents=True, exist_ok=True)
    if here := os.environ.get("TEACH_FROM"):  # an experiment: its own lessons and plans (factory-next/intelligence/experiment.py)
        for f in [*to.glob("*.txt"), *to.glob("*.plan")]:
            f.unlink()
        for f in (f for t in tokens for f in (Path(here, f"{t}.txt"), Path(here, f"{t}.plan")) if f.exists()):
            shutil.copy(f, to)
        return
    for f in sorted((HERE / "reference").glob("seam-unseen-*/*.txt.xz")):
        token = f.name.removesuffix(".txt.xz")
        if token in tokens and f.parent.name.split("-")[-1] not in blind:
            (to / f"{token}.txt").write_text(seam.questions(f))
    print(f"{sum((to / f'{t}.txt').exists() for t in tokens)} of {len(tokens)} apps have a teacher", flush=True)


EACH = int(os.environ.get("EACH", "170"))  # seconds an app may take: opened, used, explored, and started again when it ends or hangs


def look(tag, parts, tokens, results):
    folder = LAB / "runs" / f"farm-{tag}-{tokens[0]}"
    env = {**os.environ, "BUILD": str(LAB / "builds/all95-lab"), "MACLAB_PARTS": parts if parts != "none" else "", "MACLAB_RUN": str(folder), "LIMIT": str(60 + EACH * len(tokens)), "LAB": str(LAB)}
    subprocess.run(["rm", "-rf", str(folder)])
    # The lab draws with Mesa's software renderer, and LLVM 21.1.8 writes without end when it translates some shaders for vectors of 256 bits (DAGTypeLegalizer::WidenVecRes_BITCAST; found with vassal on 26 December:
    # it looked like a crash of Darling's). With 128 bits it doesn't. The owner's Mac draws with its own graphics processor.
    os.environ.setdefault("LOOK_ENV", "LP_NATIVE_VECTOR_WIDTH=128")
    names = [n for n in ("WITNESS_AS", "WITH_GDB", "WITNESSED", "LOOK_ENV", "LOOK_SECONDS", "FRAME", "EXPLORE", "EXPLORE_ONLY", "EXPLORE_MOST", "EXPLORE_SECONDS", "SEAM", "TEACH", "BY_HAND", "MENU", "EXPLORE_UNDO", "SWAP", "ATLAS") if n in os.environ]  # farm_look.py's own settings, into the sandbox
    settings = [f"{n}={os.environ[n]}" for n in names] + [f"MACLAB_PASS={' '.join(names)} FARM_APPS"]
    subprocess.run(["timeout", str(100 + EACH * len(tokens)), str(HERE.parent / "cloud/as-lab.sh"), "env", f"MACLAB_RUN={folder}", *settings, f"FARM_APPS=/apps/new/farm-{tag}", "suite/debug.sh", "farm_look.sh", *tokens], env=env, capture_output=True)
    said = Path(f"{folder}.log").read_text(errors="replace") if Path(f"{folder}.log").exists() else ""
    for t in tokens:
        for end in (".json", ".png", "-settings.png", "-document.png", "-edited.png", ".used.xz", ".seam.txt.xz"):
            f = folder / "results" / (t + end)
            if f.exists():
                shutil.copy(f, results / f.name)
        if not (results / f"{t}.json").exists():
            (results / f"{t}.json").write_text(json.dumps({"app": t, "trouble": "the sandbox ended first: " + said[-300:]}))
        state = grade(json.loads((results / f"{t}.json").read_text()))
        print(f"{state[0]:6} {t:28} {state[1][:150]}", flush=True)
    subprocess.run(["chmod", "-R", "u+w", str(folder)], capture_output=True)
    subprocess.run(["rm", "-rf", str(folder), f"{folder}.log"])


def report(tag, old=None):
    results = load(tag)
    states = {t: grade(r) for t, r in results.items()}
    tried = [t for t in states if states[t][0] != "none"]
    count = collections.Counter(states[t][0] for t in tried)
    good = sum(count[s] for s in SHOWS)
    print(f"\n{tag}: of {len(tried)} apps {good} ({100 * good / max(len(tried), 1):.0f}%) show a window with something in it: " + ", ".join(f"{count[s]} {s}" for s in ORDER if count[s]) + f"; {len(states) - len(tried)} never got to a run")
    groups = collections.defaultdict(list)
    for t in tried:
        if states[t][0] not in SHOWS:
            groups[re.sub(r"\[\w+\s", "[* ", states[t][1])].append(t)
    for cause, apps in sorted(groups.items(), key=lambda g: -len(g[1])):
        print(f"  {len(apps):3}  {cause[:170]}   {', '.join(apps[:4])}" + ("..." if len(apps) > 4 else ""))
    if n := int(os.environ.get("GAPS", "0")):
        users = collections.defaultdict(set)
        for t in tried:
            for g in gaps(results[t].get("log", "")):
                users[g].add(t)
        print("\nwhat was asked for and isn't there:")
        for (kind, name), apps in sorted(users.items(), key=lambda u: -len(u[1]))[:n]:
            bad = sum(states[t][0] not in SHOWS for t in apps)
            print(f"  {len(apps):3} apps, {bad} of them in trouble  {kind:18} {name[:120]}")
    funnel(results, states)
    if old:
        before = {t: grade(r) for t, r in load(old).items()}
        both = [t for t in tried if before.get(t, ("none",))[0] != "none"]
        better = [t for t in both if ORDER.index(states[t][0]) < ORDER.index(before[t][0])]
        worse = [t for t in both if ORDER.index(states[t][0]) > ORDER.index(before[t][0])]
        print(f"\nagainst {old}, {len(both)} apps in both: {len(better)} better, {len(worse)} worse")
        for word, some in (("better", better), ("WORSE", worse)):
            for t in some:
                print(f"  {word} {t}: {before[t][0]} -> {states[t][0]}  {states[t][1][:110]}")


def main():
    args = sys.argv[1:]
    options = {"--sample": None, "--seed": "1"}
    for o in options:
        if o in args:
            i = args.index(o)
            options[o] = args[i + 1]
            del args[i:i + 2]
    again = "--again" in args
    args = [a for a in args if a != "--again"]
    if not args or args[0] not in ("list", "run", "fetch", "report", "why"):
        sys.exit(__doc__)
    if args[0] == "list":
        return listing()
    if args[0] == "report":
        return report(*args[1:3])
    if args[0] == "why":
        r = json.loads((FARM / "results" / args[1] / f"{args[2]}.json").read_text())
        log = r.get("log", "")
        print(log, {k: v for k, v in r.items() if k not in ("log", "debugger", "callers")}, r.get("debugger", ""), r.get("callers", ""), grade(r), sep="\n")
        return
    if not os.environ.get("FARM_LIST") and not (FARM / "list.json").exists():
        listing()
    tokens = args[1 if args[0] == "fetch" else 3:]
    if options["--sample"]:
        everything = sorted(listed())
        random.Random(int(options["--seed"])).shuffle(everything)
        tokens += everything[:int(options["--sample"])]
    if args[0] == "fetch":
        specs = listed()
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            for t, f in {t: pool.submit(download, t, specs[t]) for t in tokens if t in specs}.items():
                if f.exception():
                    print(t, f.exception())
        return
    run(args[1], args[2], list(dict.fromkeys(tokens)), again)


if __name__ == "__main__":
    main()
