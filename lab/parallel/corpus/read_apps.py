#!/usr/bin/env python3
"""read_apps.py LIST OUT [APP...]: downloads Mac apps one after another, reads what each needs of the system, keeps only those facts and throws the app away. Nothing is run. Goes on where it stopped.

LIST: what casks.py wrote. OUT gets, in the forms that the tools here already read:
  needs/APP.json     compat/demand/needs.py    (then: compat/scoreboard.py, compat/demand/demand.py, compat/shape/dead.py)
  nibkeys/APP.json   compat/shape/nibkeys.py collect   (then: nibkeys.py report|parents)
  paths/APP          the system's files that its programs name, by farm/survey.py's own rule
  facts/APP.json     what no tool collected yet: the image it comes in, its engine, shaders, helpers, extensions, signature's rights, private frameworks
  metal/APP-N.metal  Metal source text found in its programs. For this disk only (they are the apps' own): facts/ has their hash, size and who wrote them
PREFER=intel: which half of a program is read first (Apple Silicon's, as needs.py does; the survey of 24 December was in part made on an Intel machine and read that half).
JOBS (4) at a time, LIMIT_MB (400) for a download. BLIND: apps of the lists in farm/reference/BLIND are refused.
A program is told whole by its own signature: every page of it is hashed and held against the list that its maker signed (facts: "pages")."""
import collections, concurrent.futures, hashlib, json, os, plistlib, re, shutil, struct, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEV = next(p for p in HERE.parents if (p / "compat/demand/needs.py").exists())
sys.path[:0] = [str(HERE), str(DEV / "compat/demand")]
sys.dont_write_bytecode = True
import macimage, needs  # noqa: E402

PREFER = needs.INTEL if os.environ.get("PREFER") == "intel" else needs.ARM
LIMIT = int(os.environ.get("LIMIT_MB", "400"))
PATH = eval(re.search(r"^PATH = (re\.compile\(.*\))$", (DEV / "farm/survey.py").read_text(), re.M)[1])  # one rule for both
BLIND = {t for n in re.findall(r"\d+", (DEV / "farm/reference/BLIND").read_text().split("#")[0]) for t in (DEV / f"farm/unseen-{n}.txt").read_text().split()}
MACHO = (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf", b"\xce\xfa\xed\xfe")


def get(url, digest, to, limit=LIMIT):
    r = subprocess.run(["curl", "-sSfL", "--retry", "3", "--retry-delay", "2", "-m", "600", "--max-filesize", str(limit << 20), "-o", str(to), url], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("not fetched: " + ("larger than %d MB" % limit if r.returncode == 63 else r.stderr.strip()[-120:]))
    if digest and hashlib.file_digest(open(to, "rb"), "sha256").hexdigest() != digest:
        raise RuntimeError("not fetched: another checksum")


def app_in(file, work, want=""):
    """(the app's folder, what it came in), images in archives and archives in images too"""
    todo, came, rounds = [Path(file)], [], 0
    while todo and rounds < 6:
        rounds += 1
        f, at = todo.pop(0), work / f"x{rounds}"
        about = macimage.unpack(f, at)
        came.append({k: v for k, v in about.items() if k != "lost"} | ({"lost": about["lost"][:5], "lost_count": len(about["lost"])} if about.get("lost") else {}))
        if about["kind"] == "disk image" and len(todo) == 0 and rounds > 1:
            Path(f).unlink(missing_ok=True)
        found = [p for p in at.rglob("*.app") if p.is_dir() and not p.is_symlink() and ".app/" not in str(p.relative_to(at)) and "__MACOSX" not in str(p)]
        if found:
            return next((p for p in found if p.name == want), None) or max(found, key=lambda p: sum(1 for _ in p.rglob("*"))), came
        todo += [p for p in at.rglob("*") if p.is_file() and not p.is_symlink() and p.suffix.lower() in (".dmg", ".zip", ".pkg", ".tar", ".tgz", ".xz", ".gz") and p.stat().st_size > 20000]
    raise RuntimeError("no app inside" + "".join(f"; {c['kind']}" for c in came))


# ---- facts ----

def signature(data, half):
    """(pages, pages that are not as signed, the rights that the maker asked for) of one half of a program"""
    at, pages, wrong, rights = half + 32, 0, 0, {}
    for _ in range(struct.unpack_from("<I", data, half + 16)[0]):
        cmd, size = struct.unpack_from("<II", data, at)
        if cmd == 0x1D:
            top = half + struct.unpack_from("<I", data, at + 8)[0]
            for i in range(min(struct.unpack_from(">I", data, top + 8)[0], 40)):
                slot, off = struct.unpack_from(">II", data, top + 12 + 8 * i)
                b = top + off
                if slot == 0:
                    hashes, = struct.unpack_from(">I", data, b + 16)
                    count, end = struct.unpack_from(">II", data, b + 28)
                    length, kind, _, bits = data[b + 36:b + 40]
                    name = {1: "sha1", 2: "sha256", 3: "sha256", 4: "sha384"}[kind]
                    for k in range(count if bits else 0):
                        pages += 1
                        page = data[half + (k << bits):half + min(k + 1 << bits, end)]
                        wrong += hashlib.new(name, page).digest()[:length] != data[b + hashes + k * length:b + hashes + (k + 1) * length]
                elif slot == 5:
                    try:
                        rights = plistlib.loads(bytes(data[b + 8:b + struct.unpack_from(">I", data, b + 4)[0]]))
                    except Exception:
                        pass
        at += size
    return pages, wrong, rights


WRITERS = [("ANGLE", rb"ANGLE_|angle_"), ("Tint (Dawn)", rb"tint_"), ("Skia", rb"\bsk_FragColor|\bsk_Position|_umainS|struct Globals \{\n"), ("naga", rb"// language: metal|_mslBufferSizes|metal::float4x4 .*naga|naga_"),
           ("SPIRV-Cross", rb"spvUnsafeArray|\bmain0\b|\[\[user\(locn\d"), ("Slang", rb"_slang|slang_"), ("ggml", rb"ggml|GGML_"), ("bgfx", rb"xlatMtlMain|u_modelViewProj"), ("HLSLcc (Unity)", rb"xlatMtlMain|UNITY_|Globals_Type"), ("MLX", rb"mlx|instantiate_kernel"), ("MoltenVK", rb"MoltenVK|cmdClearAttachments|ClearAttachments|cmdCopyBuffer"), ("GStreamer", rb"gst_"),
           ("Dear ImGui", rb"ProjectionMatrix;\s.*\n?.*\n?.*float4 col")]
MARK = re.compile(rb"#include\s*<metal_|using\s+namespace\s+metal\b|\[\[ ?(?:stage_in|vertex_id|position|buffer\(\w+\)|thread_position_in_grid) ?\]\]")
TEXT = re.compile(rb"[\t\n\r\x20-\x7e\x80-\xff]+")


def metal_texts(data):
    """The pieces of text in a program that hold Metal source: from the zero byte before the mark to the one after"""
    out, done = [], -1
    if b"metal" not in data and b"stage_in" not in data:
        return out
    for m in MARK.finditer(data):
        if m.start() < done:
            continue
        a = m.start()
        low = max(0, a - 400000)
        a = max(data.rfind(b"\0", low, a) + 1, low)
        run = TEXT.match(data, m.start())
        done = min(run.end(), m.start() + 2000000)
        whole = data[a:done]
        bad = [b.end() for b in re.finditer(rb"[^\t\n\r\x20-\x7e\x80-\xff]", whole)]
        whole = whole[bad[-1] if bad and a + bad[-1] <= m.start() else 0:]
        if len(whole) > 60 and re.search(rb"\b(?:vertex|fragment|kernel)\b", whole) or re.search(rb"\[\[|struct\s+\w+\s*\{", whole):
            out.append(whole)
    return out


def metallibs(data):
    """[(platform, version it is for, size, functions)] of compiled shader libraries inside DATA"""
    out, at = [], data.find(b"MTLB")
    while at >= 0:
        try:
            platform, _, _, kind, system, major, minor, size, names, _ = struct.unpack_from("<HHHBBHHQQQ", data, at + 4)
            if platform & 0x7FFF in (0, 1) and 88 <= size <= len(data) - at and names < size:
                out.append(({0x81: "macOS", 0x82: "iOS", 0x83: "tvOS", 0x86: "Catalyst", 0x87: "iOS simulator"}.get(system, hex(system)), f"{major}.{minor}", size, struct.unpack_from("<I", data, at + names)[0]))
                at += size - 1
        except struct.error:
            break
        at = data.find(b"MTLB", at + 1)
    return out


def engine(app, programs, frameworks):
    """What the app is built on, told from its own files"""
    has = lambda pattern: any(re.search(pattern, f) for f in frameworks)
    out = []

    def version(name):
        try:
            p = next(app.rglob(f"{name}.framework/**/Info.plist"))
            info = plistlib.loads(p.read_bytes())
            return info.get("CFBundleShortVersionString") or info.get("CFBundleVersion") or ""
        except Exception:
            return ""
    if has(r"^Electron Framework$"):
        out.append(["Electron", version("Electron Framework"), "asar" if any(app.rglob("app.asar")) else "folder"])
    elif has(r"^nwjs Framework$"):
        out.append(["NW.js", version("nwjs Framework"), ""])
    elif has(r"^Chromium Embedded Framework$"):
        out.append(["CEF", version("Chromium Embedded Framework"), ""])
    if has(r"^FlutterMacOS$"):
        out.append(["Flutter", version("FlutterMacOS"), ""])
    if has(r"^QtCore$|^libQt\dCore"):
        out.append(["Qt", version("QtCore"), "WebEngine" if has(r"QtWebEngineCore") else ""])
    names = {p.name for p in programs}
    if any(n in names for n in ("libjvm.dylib", "libjli.dylib")) or (app / "Contents/Java").is_dir():
        out.append(["Java", "", "own runtime" if "libjvm.dylib" in names else "asks for one"])
    if any(n.startswith(("libcoreclr", "libmonosgen", "libhostfxr", "libclrjit", "libmono-")) for n in names) or any(app.rglob("*.deps.json")):
        out.append([".NET", "", "Avalonia" if "libAvaloniaNative.dylib" in names else ""])
    if "UnityPlayer.dylib" in names:
        out.append(["Unity", "", ""])
    if "libMoltenVK.dylib" in names:
        out.append(["MoltenVK", "", ""])
    if any(n.startswith("libpython") for n in names) or has(r"^Python3?$"):
        out.append(["Python", "", ""])
    if any(app.rglob("*.pck")):
        out.append(["Godot", "", ""])
    if any(n.startswith("libgtk-") for n in names):
        out.append(["GTK", "", next(n for n in names if n.startswith("libgtk-"))])
    if any(n.startswith(("libSDL2", "libSDL3", "libSDL-")) for n in names) or has(r"^SDL[23]?$"):
        out.append(["SDL", "", ""])
    if any(n.startswith("libwx_") for n in names):
        out.append(["wxWidgets", "", ""])
    if has(r"^love$"):
        out.append(["LÖVE", "", ""])
    return out


# Plain words, no patterns: looking for one takes a hundredth of the time, and a browser's engine has 200 MB
INSIDE = {"Tauri": ["__TAURI_", "tauri://"], "Wails": ["wailsapp/wails"], "egui": ["/eframe-", "/egui-0"], "GPUI": ["/gpui/", "/gpui-", "crates/gpui"], "iced": ["/iced_winit", "/iced_core"], "wgpu": ["/wgpu-core-", "/wgpu-hal-"], "Go": ["Go build ID:", "go:buildid"], "Rust": ["/rustc/"],
          "SDL (built in)": ["SDL_VIDEODRIVER", "SDL_VIDEO_DRIVER"], "Qt (built in)": ["QCocoaWindow"], "GLFW": ["GLFWWindow", "GLFWContentView"], "ImGui": ["Dear ImGui"], "JUCE": ["JUCE_", "juce_"], "FLTK": ["FLWindow"], "Godot": ["GodotWindow", "godotengine.org"], "Unreal": ["UnrealEngine", "FCocoaWindow"],
          "Sparkle": ["SUFeedURL", "SPUUpdater"], "Catalyst": ["/System/iOSSupport/"], "Compose (Skiko)": ["org/jetbrains/skiko"], "Fyne": ["fyne.io/fyne"], "wxWidgets (built in)": ["wxNSWindow", "wxNSApplication"]}


# Words by which programs ask the system for things without a symbol: services, settings and notices; kernel values; devices in the registry; pages of System Settings
ASKED = {"apple_names": re.compile(rb"(?<![\w.])com\.apple\.[A-Za-z][\w.\-]{3,80}"), "sysctl": re.compile(rb"(?<=\0)(?:hw|kern|machdep|vm|net|security)\.[a-z][a-z0-9_.]{2,50}(?=\0)"),
         "registry": re.compile(rb"(?<=\0)(?:IO|Apple|AGX)[A-Z][A-Za-z0-9_]{4,40}(?=\0)"), "settings_pages": re.compile(rb"x-apple\.systempreferences:[\w.?\-]*")}


def facts(app, token, out):
    programs, found, texts, libs = [], collections.defaultdict(list), {}, collections.Counter()
    frameworks, inside, swift, pages, wrong, rights = set(), set(), False, 0, [], {}
    main = info = None
    try:
        info = plistlib.loads((app / "Contents/Info.plist").read_bytes())
    except Exception:
        info = {}
    main = info.get("CFBundleExecutable")
    paths, asked = set(), {k: set() for k in ASKED}
    for p in app.rglob("*"):
        if p.is_dir() and not p.is_symlink():
            if p.suffix == ".framework":
                frameworks.add(p.stem)
            continue
        if p.is_symlink() or not p.is_file() or p.stat().st_size < 64:
            continue
        with p.open("rb") as f:
            head = f.read(8)
        rel = str(p.relative_to(app))
        if head[:4] == b"MTLB":
            for one in metallibs(p.read_bytes()):
                found["metallib"].append([rel, *one])
        elif p.suffix == ".metal":
            texts.setdefault(hashlib.sha256(d := p.read_bytes()).hexdigest(), (rel, d))
        if head[:4] not in MACHO or head[:3] == b"\xca\xfe\xba" and struct.unpack(">I", head[4:8])[0] > 20:
            continue
        data = p.read_bytes()
        if len(data) > 4096:
            paths |= {m.decode().rstrip(" .") for m in PATH.findall(data)}
        programs.append(p)
        try:  # where a program keeps its texts
            half = needs.slices(p)
            half = half.get(needs.ARM) or half.get(needs.INTEL)
            words = b"\0".join(b"\0" + data[half.o + off:half.o + off + size] for name, (_, size, off) in half.sections.items() if name in ("__cstring", "__const", "__rodata")) if half else b""
        except (struct.error, IndexError):
            words = b""
        for name, mark in ASKED.items():
            asked[name] |= {m.decode() for m in mark.findall(words)}
        for name, marks in INSIDE.items():
            if name not in inside and any(m.encode() in data for m in marks):
                inside.add(name)
        for text in metal_texts(data):
            texts.setdefault(hashlib.sha256(text).hexdigest(), (rel, text))
        for one in metallibs(data):
            found["metallib"].append([rel, *one])
        if p.suffix == ".node":
            found["node"].append(rel)
        halves = [0] if head[:4] in (b"\xcf\xfa\xed\xfe",) else [struct.unpack_from(">I", data, 16 + 20 * i)[0] for i in range(struct.unpack(">I", head[4:8])[0])] if head[:4] == b"\xca\xfe\xba\xbe" else []
        for half in halves:
            if data[half:half + 4] != b"\xcf\xfa\xed\xfe":
                continue
            try:
                n, bad, r = signature(data, half)
            except Exception:
                continue
            pages += n
            if bad:
                wrong.append([rel, bad, n])
            if r and p.name == main and rel.startswith("Contents/MacOS/"):
                rights = r
    os.makedirs(out / "metal", exist_ok=True)
    for i, (digest, (rel, text)) in enumerate(sorted(texts.items())):
        (out / "metal" / f"{token}-{digest[:12]}.metal").write_bytes(text)
        found["metal_source"].append({"in": rel, "sha256": digest, "bytes": len(text), "writers": [n for n, m in WRITERS if re.search(m, text)] or ["by hand or unknown"], "functions": len(re.findall(rb"^\s*(?:\[\[[^\]]*\]\]\s*)?(?:vertex|fragment|kernel)\s", text, re.M))})
    contents = app / "Contents"
    for p in contents.rglob("*"):
        if p.suffix in (".appex", ".xpc", ".systemextension", ".kext", ".dext", ".prefPane", ".qlgenerator", ".mdimporter", ".saver", ".plugin", ".driver") and p.is_dir() and not p.is_symlink():
            kind = ""
            try:
                kind = (plistlib.loads((p / "Contents/Info.plist").read_bytes()).get("NSExtension") or {}).get("NSExtensionPointIdentifier", "")
            except Exception:
                pass
            found["parts"].append([p.suffix[1:], p.name, kind])
        elif p.parent.name in ("LoginItems", "LaunchAgents", "LaunchDaemons", "LaunchServices") and p.parent.parent.name == "Library":
            found["services"].append([p.parent.name, p.name])
    if info.get("SMPrivilegedExecutables"):
        found["services"] += [["privileged helper", k] for k in info["SMPrivilegedExecutables"]]
    keys = ("CFBundleIdentifier", "LSMinimumSystemVersion", "LSUIElement", "LSBackgroundOnly", "NSPrincipalClass", "NSMainNibFile", "NSMainStoryboardFile", "LSRequiresNativeExecution", "LSApplicationCategoryType", "UIDeviceFamily", "NSAppleScriptEnabled", "LSArchitecturePriority")
    return {"token": token, "app": app.name, "engine": engine(app, programs, frameworks), "inside": sorted(inside), "programs": len(programs), "info": {k: info[k] for k in keys if k in info},
            "usage": sorted(k for k in info if k.endswith("UsageDescription")), "url_schemes": sorted({s for t in info.get("CFBundleURLTypes") or [] if isinstance(t, dict) for s in t.get("CFBundleURLSchemes") or [] if isinstance(s, str)}),
            "documents": sum(len(t.get("CFBundleTypeExtensions") or t.get("LSItemContentTypes") or []) for t in info.get("CFBundleDocumentTypes") or [] if isinstance(t, dict)), "rights": sorted(rights), "frameworks": sorted(frameworks),
            "pages": pages, "damaged": wrong, **{k: sorted(v) for k, v in asked.items()}, **found}, paths


def one(token, spec, out, work):
    if token in BLIND:
        return f"BLIND {token}"
    if (out / "facts" / f"{token}.json").exists():
        return None
    at, start = work / token, time.time()
    shutil.rmtree(at, ignore_errors=True)
    at.mkdir(parents=True)
    try:
        file = at / "download"
        get(spec["url"], spec["sha256"], file)
        size = file.stat().st_size
        app, came = app_in(file, at, spec["app"])
        file.unlink(missing_ok=True)
        found = needs.needs(app, PREFER)
        if not found["files"]:
            raise RuntimeError("no 64-bit program inside")
        found.update(token=token, version=spec["version"], installs=0, app=[app.name])
        fact, paths = facts(app, token, out)
        fact.update(version=spec["version"], url=spec["url"], download=size, came_in=came, private=sorted({l for l in found["libs"] + found["missing_ok"] if "/PrivateFrameworks/" in l}))
        subprocess.run([sys.executable, "-I", str(DEV / "compat/shape/nibkeys.py"), "collect", str(out / "nibkeys" / f"{token}.json"), str(app)], stderr=subprocess.DEVNULL, check=True)
        (out / "needs" / f"{token}.json").write_text(json.dumps(found))
        (out / "paths" / token).write_text("\n".join(sorted(paths)))
        (out / "facts" / f"{token}.json").write_text(json.dumps(fact))
        return f"ok {token} {size >> 20} MB {time.time() - start:.0f} s, {found['files']} programs, {len(fact['damaged'])} damaged, {fact['engine'] or fact['inside'][:3]}"
    except Exception as e:
        (out / "failed").mkdir(exist_ok=True)
        (out / "failed" / token).write_text(f"{type(e).__name__}: {e}"[:400])
        return f"FAILED {token}: {type(e).__name__} {str(e)[:200]}"
    finally:
        subprocess.run(["chmod", "-R", "u+rwX", str(at)], capture_output=True)
        shutil.rmtree(at, ignore_errors=True)


def main(listing, out, *tokens):
    specs, out = json.loads(Path(listing).read_text()), Path(out)
    for f in ("needs", "nibkeys", "paths", "facts", "metal"):
        (out / f).mkdir(parents=True, exist_ok=True)
    work = Path(os.environ.get("WORK", out / "work"))
    macimage.apple("adc", b"\x80a", 1)  # builds unpress.c once, before the others start
    with concurrent.futures.ProcessPoolExecutor(int(os.environ.get("JOBS", "4")), max_tasks_per_child=8) as pool:
        for done in concurrent.futures.as_completed([pool.submit(one, t, specs[t], out, work) for t in tokens or specs]):
            try:
                if said := done.result():
                    print(said, flush=True)
            except Exception as e:
                print("LOST A WORKER", e, flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
