#!/usr/bin/env python3
"""read_installers.py LIST OUT [CASK...]: opens the installer packages of Homebrew's casks and writes down what installing them would take. Nothing of a package is run; scripts are only read.

LIST: what casks.py wrote. OUT/pkg/CASK.json: per package file its form, title, options, checks and the functions that its JavaScript calls; per part inside its PackageInfo, how payload and scripts are packed,
which commands the scripts call, what the payload lays where (kinds, not files). The programs that a package brings are read like an app's: OUT/needs/CASK.json, facts/, paths/, nibkeys/.
installers.py then holds all of it against Darling."""
import collections, concurrent.futures, json, os, plistlib, re, shutil, subprocess, sys, time
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import macimage, read_apps  # noqa: E402
import needs  # noqa: E402  (read_apps knows where)

BUILTIN = set("if then else elif fi for while until do done case esac in function select time { } [ [[ ! : . alias bg bind break builtin caller cd command compgen complete continue declare dirs disown echo enable eval exec exit export false fc fg getopts hash help history jobs kill let local logout mapfile popd printf "
              "pushd pwd read readarray readonly return set setopt shift shopt source suspend test times trap true type typeset ulimit umask unalias unset wait autoload emulate zmodload print".split())
BEFORE = {"sudo", "exec", "nohup", "time", "command", "env", "xargs", "nice", "eval", "!", "if", "then", "else", "elif", "while", "until", "do", "{", "}", "in"}
VALUE = {"sudo": "ugCDhpT", "nice": "n", "xargs": "IJLnPERS", "env": "uP", "exec": "a"}  # options that take the next word


def commands(text):
    """Counter of the programs that a shell script calls: a small reader of the shell's own grammar (quotes, $( ), ` `, here-documents, comments), so that words inside texts, awk programs and lists of cases aren't taken for commands.
    Nothing is run; a command that stands in a variable is given as $NAME."""
    out, own, n = collections.Counter(), set(re.findall(r"^\s*(?:function\s+)?([\w\-.]+)\s*\(\s*\)", text, re.M)) | set(re.findall(r"^\s*function\s+([\w\-.]+)", text, re.M)), len(text)

    def quoted(i, words):
        """past a "..." whose first quote is behind; commands inside are read"""
        got = ""
        while i < n and text[i] != '"':
            if text[i] == "\\":
                got += text[i + 1:i + 2]; i += 2
            elif text.startswith("$(", i) and not text.startswith("$((", i):
                i = read(i + 2, ")"); got += "$()"
            elif text[i] == "`":
                i = read(i + 1, "`"); got += "$()"
            else:
                got += text[i]; i += 1
        return i + 1, got

    def brace(i):
        depth = 0
        while i < n:
            depth += (text[i] == "{") - (text[i] == "}")
            i += 1
            if not depth:
                break
        return i

    def read(i, stop):
        words, word, here, begun = [], "", [], False

        def flush():
            nonlocal words
            w = words
            words = []
            while w:
                x = w[0]
                if re.match(r"\w+(?:\[[^\]]*\])?\+?=", x):
                    w = w[1:]
                elif x in BEFORE:
                    if x in ("sudo", "nohup", "env", "xargs", "nice"):
                        out[x] += 1
                    w = w[1:]
                    while w and w[0].startswith("-") and x in VALUE:
                        w = w[2 if len(w[0]) == 2 and w[0][1] in VALUE[x] else 1:]
                else:
                    break
            if not w or w[0] in ("for", "case", "select", "function"):
                return
            x = w[0]
            if x.startswith(("$(", "-", "[")) or x in BUILTIN or x in own or re.fullmatch(r"[\W\d]*", x):
                return
            if m := re.match(r"\$\{?(\w+)", x):
                x = "$" + m[1] + (x[m.end():].lstrip("}") if "/" in x else "")
            if re.fullmatch(r"[$\w./ +\-~\[\]@]+", x):
                out[x] += 1

        def end():
            nonlocal word, begun
            if begun:
                words.append(word)
            word, begun = "", False
        while i < n:
            c = text[i]
            if c == stop:
                end(); flush()
                return i + 1
            if c == "\\":
                if text[i + 1:i + 2] != "\n":
                    word += text[i + 1:i + 2]; begun = True
                i += 2
            elif c == "'":
                j = text.find("'", i + 1); j = n if j < 0 else j
                word += text[i + 1:j]; begun = True; i = j + 1
            elif c == '"':
                i, got = quoted(i + 1, words); word += got; begun = True
            elif text.startswith("$((", i):
                j = text.find("))", i); i = n if j < 0 else j + 2; word += "0"; begun = True
            elif text.startswith("$(", i):
                i = read(i + 2, ")"); word += "$()"; begun = True
            elif text.startswith("${", i):
                j = brace(i + 1); word += text[i:j]; begun = True; i = j
            elif c == "`":
                i = read(i + 1, "`"); word += "$()"; begun = True
            elif c == "#" and not begun:
                j = text.find("\n", i); i = n if j < 0 else j
            elif c in "<>":
                if re.fullmatch(r"\d+", word):
                    word, begun = "", False
                end()
                m = re.compile(r"<<-?\s*(['\"]?)([\w.]+)\1").match(text, i)
                if m and not text.startswith("<<<", i):
                    here.append(m[2]); i = m.end()
                else:
                    i = re.compile(r"[<>]+[&|]?\s*(?:\"[^\"]*\"|'[^']*'|[^\s;|&()<>`]+)?").match(text, i).end()
            elif c == "\n":
                end(); i += 1
                if words and words[0] == "case" and words[-1] == "in":
                    words.clear(); i = pattern(i)
                    continue
                flush()
                for mark in here:
                    m = re.compile(rf"^\s*{re.escape(mark)}[ \t]*$", re.M).search(text, i)
                    i = m.end() + 1 if m else n
                here = []
            elif c in ";|&(":
                end()
                if c == "(" and words and words[-1] in own:
                    words.clear()
                flush(); i += 1
                if c == ";" and text.startswith(";", i) or c == ";" and text.startswith("&", i):  # ;; : the next pattern of a case
                    i = pattern(i + 1)
            elif c == ")":
                end(); words.clear(); i += 1
            elif c.isspace():
                end(); i += 1
                if words and words[0] == "case" and words[-1] == "in":
                    words.clear(); i = pattern(i)
                elif words and words[-1] in ("do", "then", "else", "{") and len(words) > 1:
                    words[:] = words[-1:]
            else:
                word += c; begun = True; i += 1
        end(); flush()
        return i

    def pattern(i):
        """past the pattern of a case, up to its )"""
        m = re.compile(r"(?:\s|#[^\n]*\n)*(?:esac\b|\(?(?:\"[^\"]*\"|'[^']*'|\\.|[^)\"'\\])*\))").match(text, i)
        return m.end() if m else i
    read(0, None)
    return out


def strict(head, text):
    """The script ends at its first command that fails, and the installation with it"""
    return bool(re.search(r"\s-\w*e", head) or re.search(r"^\s*set +(?:-\w+ +)*-\w*e|^\s*set +-o +errexit", text, re.M))


def script_facts(folder):
    """{script: language, commands, "called": it is one that the installer runs or that such a one names}. Many packages carry their maker's other scripts too."""
    out, texts = {}, {}
    for p in sorted(Path(folder).rglob("*")):
        if not p.is_file() or p.is_symlink():
            continue
        rel, data = str(p.relative_to(folder)), p.read_bytes()
        if data[:4] in read_apps.MACHO:
            out[rel] = {"language": "program"}
        elif data[:2] == b"#!" or rel in ("preinstall", "postinstall", "preflight", "postflight", "preupgrade", "postupgrade"):
            head = data.split(b"\n")[0][2:].strip().decode("utf-8", "replace") if data[:2] == b"#!" else "none"
            text = data.decode("utf-8", "replace")
            texts[rel] = text
            shell = head == "none" or re.search(r"\b(?:sh|bash|zsh|ksh|dash)\b", head)
            out[rel] = {"language": head, "lines": text.count("\n") + 1, "commands": dict(commands(text)) if shell else {}, "strict": strict(head, text), "sha": __import__("hashlib").sha256(data).hexdigest()[:16],
                        "paths": sorted(set(re.findall(r"(?<![\w.])/(?:System/)?(?:Library|usr|etc|Applications|private|var|opt|bin|sbin)/[\w.@+\-/]+", text)))[:80], "env": sorted(set(re.findall(r"\$\{?(DSTROOT|DSTVOLUME|USER|HOME|INSTALLER_\w+|PACKAGE_PATH|SHARED_INSTALLER_TEMP|COMMAND_LINE_INSTALL|SCRIPT_NAME|TMPDIR|[123])\b", text)))}
    todo = [r for r in texts if Path(r).name in ("preinstall", "postinstall", "preflight", "postflight", "preupgrade", "postupgrade", "InstallationCheck", "VolumeCheck")]
    while todo:
        r = todo.pop()
        if not out[r].get("called"):
            out[r]["called"] = True
            todo += [q for q in texts if Path(q).name in texts[r] and q != r]
    if keep := os.environ.get("SCRIPTS"):  # for this disk only
        for r, text in texts.items():
            if out[r].get("called"):
                (Path(keep) / f"{out[r]['sha']}-{Path(r).name}").write_text(text)
    return out


JS = re.compile(r"\b((?:system|my|choices|tell|document)(?:\.\w+)+)\s*(\(?)")


def distribution(data):
    root = ET.fromstring(data)
    text = data.decode("utf-8", "replace")
    code = "\n".join("".join(s.itertext()) for s in root.iter("script"))
    code += "\n" + "\n".join(v for e in root.iter() for k, v in e.attrib.items() if k in ("script", "selected", "enabled", "visible", "active", "start_selected", "start_enabled", "start_visible") and v not in ("true", "false"))
    code = re.sub(r"/\*.*?\*/|(?<!:)//[^\n]*", "", code, flags=re.S)
    calls = collections.Counter(re.sub(r"^choices\.\w+", "choices.*", m[1]) + ("()" if m[2] else "") for m in JS.finditer(code))
    tags = collections.Counter(e.tag for e in root.iter())
    options = {k: v for o in root.iter("options") for k, v in o.attrib.items()}
    return {"root": root.tag, "spec": root.get("minSpecVersion") or root.get("minspecversion"), "tags": dict(tags), "options": options, "domains": [d.attrib for d in root.iter("domains")], "js": dict(calls), "js_lines": code.count("\n"), "javascript": bool(re.sub(r"\s", "", code)),
            "checks": [e.tag for e in root.iter() if e.tag in ("installation-check", "volume-check")], "os": [e.attrib for e in root.iter("os-version")], "must_close": [a.get("id") for m in root.iter("must-close") for a in m.iter("app")], "run": re.findall(r"system\.run(?:Once)?\(\s*['\"]([^'\"]+)", code),
            "choices": sum(1 for _ in root.iter("choice")), "conditional_choices": sum(1 for c in root.iter("choice") if any(c.get(k, "true") not in ("true", "false") for k in ("selected", "enabled", "visible"))), "active": [e.get("active") for e in root.iter("pkg-ref") if e.get("active")],
            "auth": sorted({e.get("auth") for e in root.iter("pkg-ref") if e.get("auth")}), "conclusion_action": sorted({e.get("onConclusion") for e in root.iter("pkg-ref") if e.get("onConclusion")}), "refs": len({e.get("id") for e in root.iter("pkg-ref")}),
            "resources": sorted({e.tag + ":" + (e.get("mime-type") or Path(e.get("file") or "").suffix) for e in root.iter() if e.tag in ("license", "readme", "welcome", "conclusion", "background")})}


def package_info(data):
    root = ET.fromstring(data)
    return {"attributes": {k: v for k, v in root.attrib.items() if k not in ("generator-version",)}, "tags": dict(collections.Counter(e.tag for e in root.iter())), "scripts": [dict(tag=e.tag, **e.attrib) for s in root.iter("scripts") for e in s], "relocate": [b.get("id") for r in root.iter("relocate") for b in r.iter("bundle")],
            "bundles": [b.get("path") for b in root.findall("bundle")][:20], "must_close": [a.get("id") for m in root.iter("must-close") for a in m.iter("app")]}


def where(prefix, files):
    """What a payload lays where, by kind"""
    out = collections.Counter()
    for p in files.rglob("*"):
        rel = "/" + os.path.normpath(os.path.join(prefix.strip("/"), str(p.relative_to(files)))).lstrip("/.")
        if p.is_symlink() or p.is_file():
            out["/".join(rel.split("/")[:3 if not rel.startswith(("/Library", "/usr/local", "/System")) else 4])] += 1
    return dict(out.most_common(12))


def one(token, spec, out, work):
    result = out / "pkg" / f"{token}.json"
    if result.exists():
        return None
    at = work / token
    shutil.rmtree(at, ignore_errors=True)
    at.mkdir(parents=True)
    fact = {"token": token, "version": spec["version"], "kind": spec["kind"], "wanted": spec["pkg"], "packages": []}
    try:
        file = at / ("download.pkg" if spec["url"].lower().split("?")[0].endswith(".pkg") else "download")
        read_apps.get(spec["url"], spec["sha256"], file, 900)
        fact["download"] = file.stat().st_size
        with file.open("rb") as f:
            flat = f.read(4) == b"xar!"
        if flat:
            todo = [file]
        else:
            fact["came_in"] = [macimage.unpack(file, at / "x")]
            file.unlink()
            todo = [p for p in (at / "x").rglob("*") if p.suffix.lower() in (".pkg", ".mpkg") and not p.is_symlink() and not any(q.suffix.lower() in (".pkg", ".mpkg") and q.is_dir() for q in p.parents)]
            if spec["pkg"]:
                names = {Path(n).name for n in spec["pkg"]}
                todo = [p for p in todo if p.name in names] or todo
            if not todo:
                inner = [p for p in (at / "x").rglob("*") if p.is_file() and p.suffix.lower() in (".dmg", ".zip")]
                for p in inner:
                    fact["came_in"].append(macimage.unpack(p, at / "y"))
                todo = [p for p in (at / "y").rglob("*.*pkg")] if inner else []
        if not todo:
            fact["verdict_note"] = "no package inside: " + ", ".join(sorted(p.name for p in (at / "x").iterdir())[:8])
        files = at / "files"
        for n, p in enumerate(todo):
            pack = {"name": p.name if p.name != "download.pkg" else Path(spec["url"]).name, "form": "bundle" if p.is_dir() else "flat", "parts": []}
            fact["packages"].append(pack)
            if p.is_dir():
                pack["holds"] = sorted(str(q.relative_to(p)) for q in p.rglob("*") if len(q.relative_to(p).parts) < 4)[:60]
                for d in p.rglob("*.dist"):
                    pack["distribution"] = distribution(d.read_bytes())
                scripts = {}
                for r in p.rglob("Resources"):
                    scripts.update(script_facts(r))
                pack["parts"].append({"name": p.name, "scripts": {k: v for k, v in scripts.items()}})
                for a in p.rglob("Archive.pax.gz"):
                    raw, packing = macimage.plain(a.read_bytes())
                    items, form = macimage.entries(raw)
                    macimage.put(items, files / str(n) / a.parent.parent.name)
                    pack["parts"][-1].update(packing=packing, form=form)
                continue
            to = at / f"p{n}"
            about = macimage.package(p, to)
            x = macimage.Xar(p)
            pack["plugins"] = sorted({f.split("/")[1] for f in x.files if f.startswith("Plugins/")})
            pack["signed"] = b"<signature" in x.toc
            if (to / "main/Distribution").exists():
                pack["distribution"] = distribution((to / "main/Distribution").read_bytes())
            by = collections.defaultdict(dict)
            for part in about["parts"]:
                by[part["part"]][part["what"]] = part
            for folder in sorted({f.rpartition("/")[0] for f in x.files if f.rpartition("/")[2] in ("PackageInfo", "Payload", "Scripts")}):
                here = to / (folder.replace("/", "_") or "main")
                part = {"name": folder, "info": package_info((here / "PackageInfo").read_bytes()) if (here / "PackageInfo").exists() else None, "payload": by[folder].get("Payload"), "script_archive": by[folder].get("Scripts"), "scripts": script_facts(here / "scripts") if (here / "scripts").exists() else {}}
                if (here / "files").exists():
                    prefix = ((part["info"] or {}).get("attributes") or {}).get("install-location", "/")
                    part["lays"] = where(prefix, here / "files")
                    sizes = [q.stat().st_size for q in (here / "files").rglob("*") if q.is_file() and not q.is_symlink()]
                    part["files"], part["bytes"] = len(sizes), sum(sizes)
                    files.mkdir(exist_ok=True)
                    shutil.move(str(here / "files"), str(files / f"{n}-{folder.replace('/', '_') or 'main'}"))
                pack["parts"].append(part)
        if files.exists():
            found = needs.needs(files)
            fact["programs"], fact["archs"] = found["files"], found["archs"]
            fact["kinds"] = dict(collections.Counter(p.suffix[1:] for p in files.rglob("*") if p.is_dir() and p.suffix in (".app", ".kext", ".systemextension", ".prefPane", ".vst3", ".vst", ".component", ".clap", ".framework", ".bundle", ".plugin", ".driver", ".dext", ".fs", ".aaxplugin", ".appex", ".qlgenerator", ".saver")))
            fact["launchd"] = sorted(str(p.relative_to(files)).split("/", 1)[1] for d in ("LaunchDaemons", "LaunchAgents") for p in files.rglob(f"{d}/*.plist"))
            if found["files"]:
                found.update(token=token, version=spec["version"], installs=0, app=sorted(p.name for p in files.rglob("*.app") if ".app/" not in str(p.relative_to(files)))[:3])
                apps = [p for p in files.rglob("*.app") if p.is_dir() and ".app/" not in str(p.relative_to(files))]
                about, paths = read_apps.facts(max(apps, key=lambda p: sum(1 for _ in p.rglob("*"))) if apps else files, token, out)
                about.update(version=spec["version"], url=spec["url"], download=fact["download"], came_in=[{"kind": "package"}], private=sorted({l for l in found["libs"] + found["missing_ok"] if "/PrivateFrameworks/" in l}))
                subprocess.run([sys.executable, "-I", str(read_apps.DEV / "compat/shape/nibkeys.py"), "collect", str(out / "nibkeys" / f"{token}.json"), str(files)], stderr=subprocess.DEVNULL, check=True)
                (out / "needs" / f"{token}.json").write_text(json.dumps(found))
                (out / "paths" / token).write_text("\n".join(sorted(paths)))
                (out / "facts" / f"{token}.json").write_text(json.dumps(about))
        result.write_text(json.dumps(fact, indent=0))
        return f"ok {token} {fact['download'] >> 20} MB, {len(fact['packages'])} packages, {sum(len(p['parts']) for p in fact['packages'])} parts, {fact.get('programs', 0)} programs {fact.get('verdict_note', '')}"
    except Exception as e:
        import traceback
        (out / "failed").mkdir(exist_ok=True)
        (out / "failed" / token).write_text(traceback.format_exc()[-1500:])
        return f"FAILED {token}: {type(e).__name__} {str(e)[:200]}"
    finally:
        subprocess.run(["chmod", "-R", "u+rwX", str(at)], capture_output=True)
        shutil.rmtree(at, ignore_errors=True)


def main(listing, out, *tokens):
    specs, out = json.loads(Path(listing).read_text()), Path(out)
    for f in ("needs", "nibkeys", "paths", "facts", "metal", "pkg"):
        (out / f).mkdir(parents=True, exist_ok=True)
    work = Path(os.environ.get("WORK", out / "work"))
    macimage.apple("adc", b"\x80a", 1)
    specs = {t: s for t, s in specs.items() if s["kind"] in ("pkg", "installer") and t not in read_apps.BLIND}
    with concurrent.futures.ProcessPoolExecutor(int(os.environ.get("JOBS", "3")), max_tasks_per_child=8) as pool:
        for done in concurrent.futures.as_completed([pool.submit(one, t, specs[t], out, work) for t in tokens or specs]):
            if said := done.result():
                print(said, flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
