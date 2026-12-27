"""bundle.py: what a Mac app is built on, read from the bundle alone (a folder, .zip or .dmg). facts(tree) says engine, exact version, the app's own JavaScript,
its native pieces and the protections it carries; it judges nothing (engine_swap.py does). The asar format is read here, no npm needed."""
import hashlib, json, plistlib, posixpath, re, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "compat/demand"))
import needs  # the main agents' reader of Mac programs

FUSES = ("RunAsNode", "CookieEncryption", "NodeOptions", "NodeCliInspect", "AsarIntegrity", "OnlyLoadAppFromAsar", "BrowserV8Snapshot", "FileProtocolPrivileges",
         "WasmTrapHandlers")
SENTINEL = b"dL7pKGdnNz796PbbjQWNKmHXBZaB9tsX"
MACHO = (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf")


class Asar:
    """An app.asar inside a tree. files: {path: entry}; entry has size and offset, or unpacked, or link."""

    def __init__(self, tree, path):
        self.tree, self.path = tree, path
        _, size, _, length = struct.unpack("<IIII", tree.read(path, 0, 16))
        self.base, self.text = 8 + size, tree.read(path, 16, length)
        self.files, todo = {}, [("", json.loads(self.text))]
        while todo:
            at, node = todo.pop()
            for name, entry in node.get("files", {}).items():
                (todo.append((f"{at}{name}/", entry)) if "files" in entry else self.files.__setitem__(at + name, entry))

    def read(self, path, size=None):
        e = self.files[path]
        if "link" in e:
            return self.read(e["link"], size)
        if e.get("unpacked"):
            return self.tree.read(f"{self.path}.unpacked/{path}", 0, size)
        return self.tree.read(self.path, self.base + int(e["offset"]), e["size"] if size is None else min(size, e["size"]))

    def header_hash(self):
        """What Electron compares with ElectronAsarIntegrity of Info.plist."""
        return hashlib.sha256(self.text).hexdigest()

    def broken(self):
        """Files in the archive whose blocks aren't what its list says, as Electron checks them; one without a hash counts too. Files lying unpacked beside it
        aren't looked at, by Electron neither: programs and libraries get their signature after the list was written, so they differ in every signed app."""
        bad = []
        for name, e in self.files.items():
            if "link" in e or e.get("unpacked"):
                continue
            i, data = e.get("integrity"), self.read(name)
            step = (i or {}).get("blockSize", 4 << 20)
            if not i or [hashlib.sha256(data[n:n + step]).hexdigest() for n in range(0, len(data) or 1, step)] != i["blocks"][:max(1, -(-len(data) // step))]:
                bad.append(name)
        return bad


def app_root(tree):
    """The outermost, largest .app of a tree ('' if the tree itself is one)."""
    if "Contents/Info.plist" in tree.files:
        return ""
    size = {}
    for p, n in tree.files.items():
        if m := re.match(r"(.*?\.app/)Contents/", p):
            size[m[1]] = size.get(m[1], 0) + n
    return max(size, key=size.get) if size else None


def plist(tree, path):
    try:
        return plistlib.loads(tree.read(path)) if path in tree.files else {}
    except Exception:
        return {}


MODULES = ("node_modules", "node_modules.asar.unpacked")  # the second is how VS Code and its many relatives keep them


def package_of(path, read):
    """(name, package.json) of the npm package a file lies in."""
    parts = path.split("/")
    for i in range(len(parts) - 1, 0, -1):
        if parts[i - 1] in MODULES or (i > 1 and parts[i - 2] in MODULES and parts[i - 1][:1] == "@"):
            folder = "/".join(parts[:i + 1])
            try:
                p = json.loads(read(folder.replace("node_modules.asar.unpacked", "node_modules.asar") + "/package.json"))
                if p.get("name"):
                    return p["name"], p
            except (KeyError, ValueError, OSError):
                pass
            return "/".join(parts[i - 1 if parts[i - 1][:1] == "@" else i:i + 1]), {}
    return None, {}


def program(data):
    """What a Mac program or library asks for: kind, processors, frameworks, and of Node whether the stable interface or its insides."""
    import tempfile
    with tempfile.NamedTemporaryFile() as f:
        f.write(data)
        f.flush()
        halves = needs.slices(f.name)
    if not halves:
        return None
    s = halves.get(needs.ARM) or next(iter(halves.values()))
    names = {n for n, _, _ in s.undefined()}
    return {"archs": sorted({needs.ARM: "arm64", needs.INTEL: "x86_64"}[c] for c in halves), "program": struct.unpack_from("<I", s.d, s.o + 12)[0] == 2,
            "frameworks": sorted({l[0].split("/")[-1] for l in s.libs if l[0].startswith("/System/")}),
            "size": len(data), "node": "napi" if any(n.startswith("_napi_") for n in names) or "_napi_register_module_v1" in s.exports() else "v8" if any("2v8" in n or n == "_node_module_register" for n in names) else None}


def electron(tree, root, out):
    frame = root + "Contents/Frameworks/Electron Framework.framework/"
    version = next((plist(tree, p).get("CFBundleVersion") for p in tree.files if p.startswith(frame) and p.endswith("Resources/Info.plist") and p.count(".framework") == 1), None)
    if version is None:
        return False
    out["engine"], out["engine_version"] = "electron", version
    binary = next((p for p in tree.files if re.fullmatch(re.escape(frame) + r"(Versions/[^/]+/)?Electron Framework", p)), None)
    data = tree.read(binary) if binary else b""
    at = data.find(SENTINEL)
    if at >= 0:
        n = data[at + 33]
        out["fuses"] = {FUSES[i] if i < len(FUSES) else str(i): chr(c) for i, c in enumerate(data[at + 34:at + 34 + n])}
    if m := re.search(rb"Chrome/(\d+\.\d+\.\d+\.\d+) Electron/([\w.-]+)", data):
        out["chrome"], out["says"] = m[1].decode(), m[2].decode()
    res = root + "Contents/Resources/"
    asars = [p for p in tree.files if p.startswith(res) and p.endswith(".asar")]
    out["asars"] = {p[len(res):]: tree.files[p] for p in asars}
    if res + "app.asar" in tree.files:
        out["code"] = "app.asar"
        box = Asar(tree, res + "app.asar")
        read, files = box.read, {p: e for p, e in box.files.items()}
        declared = plist(tree, root + "Contents/Info.plist").get("ElectronAsarIntegrity", {}).get("Resources/app.asar", {}).get("hash")
        out["asar_hash"] = "none declared" if not declared else "agrees" if declared == box.header_hash() else "DIFFERS"
        loose = {p[len(res) + 18:]: p for p in tree.files if p.startswith(res + "app.asar.unpacked/")}
        heads = {p: (lambda p=p: box.read(p, 4)) for p, e in files.items() if not e.get("unpacked") and "link" not in e and e.get("size", 0) > 4096}
        heads.update({p: (lambda q=q: tree.read(q, 0, 4)) for p, q in loose.items() if tree.files[q] > 4096})

        def whole(p):
            return tree.read(loose[p]) if p in loose else box.read(p)
    elif any(p.startswith(res + "app/") for p in tree.files):
        out["code"], out["asar_hash"] = "app/", "no archive"
        files = {p[len(res) + 4:]: {"size": n} for p, n in tree.files.items() if p.startswith(res + "app/")}

        second = Asar(tree, res + "app/node_modules.asar") if res + "app/node_modules.asar" in tree.files else None

        def read(p, size=None):
            if p.startswith("node_modules.asar/"):
                return second.read(p[18:], size)
            return tree.read(f"{res}app/{p}", 0, size)
        whole, heads = read, {p: (lambda p=p: read(p, 4)) for p, e in files.items() if e["size"] > 4096}
    else:
        out["code"] = None
        return True
    out["package"] = {k: v for k, v in json.loads(read("package.json")).items() if k in ("name", "productName", "version", "main", "type", "desktopName", "v8Flags", "license", "dependencies", "optionalDependencies")}
    out["native"] = []
    for p, head in sorted(heads.items()):
        if p.endswith((".js", ".map", ".json", ".html", ".css", ".png", ".ts", ".svg", ".wasm", ".md")) or head() not in MACHO:
            continue
        if info := program(whole(p)):
            name, pack = package_of(p, whole)
            out["native"].append({"path": p, "package": name, "version": pack.get("version"), "os": pack.get("os"), **info})
    # programs and libraries beside the code
    skip = (root + "Contents/Frameworks/", res + "app.asar", res + "app/")
    main = root + "Contents/MacOS/" + plist(tree, root + "Contents/Info.plist").get("CFBundleExecutable", "")
    out["beside"] = []
    for p, n in sorted(tree.files.items()):
        if p.startswith(root) and not p.startswith(skip) and p != main and n > 4096 and not p.endswith((".pak", ".js", ".icns", ".png")) and tree.read(p, 0, 4) in MACHO:
            if info := program(tree.read(p)):
                name, pack = package_of(p, tree.read)
                out["beside"].append({"path": p[len(root) + 9:], "package": name, "version": pack.get("version"), "os": pack.get("os"), **info})
    own = {"Electron Framework", "Mantle", "ReactiveObjC", "ReactiveCocoa", "Squirrel"}
    out["frameworks"] = sorted({m[1] for p in tree.files if (m := re.match(re.escape(root) + r"Contents/Frameworks/([^/]+)\.framework/", p))} - own)
    out["platform_packages"] = sorted({m[1] for p in files if (m := re.search(r"node_modules/((?:@[^/]+/)?[^/]*(?:linux|darwin)[^/]*)/package\.json$", p))})
    out["linux_inside"] = sorted(p for p in list(files) + (list(loose) if out["code"] == "app.asar" else []) if re.search(r"linux[-_/]?(arm64|x64)?.*\.node$", p))
    return True


def others(tree, root, out):
    c, has = root + "Contents/", lambda pattern: next((p for p in tree.files if re.search(pattern, p[len(root):])), None)
    if p := has(r"nwjs Framework\.framework/.*Info\.plist$"):
        out["engine"], out["engine_version"] = "nwjs", plist(tree, p).get("CFBundleShortVersionString")
    elif p := has(r"Contents/Resources/[^/]+\.pck$"):
        magic, _, major, minor, patch = struct.unpack("<4sIIII", tree.read(p, 0, 20))
        if magic == b"GDPC":
            out["engine"], out["engine_version"] = "godot", f"{major}.{minor}.{patch}"
            out["extensions"] = sorted(q[len(root):] for q in tree.files if q.startswith(c) and q.endswith((".dylib", ".gdextension")))
            out["mono"] = bool(has(r"GodotSharp|\.dll$"))
    elif p := has(r"Contents/Frameworks/love\.framework/(Versions/\w+/)?Resources/Info\.plist$"):
        out["engine"], out["engine_version"] = "love", plist(tree, p).get("CFBundleShortVersionString")
        out["game"] = (q := has(r"Contents/Resources/[^/]+\.love$")) and q[len(root):]
    elif p := has(r"autorun/renpy/(__init__|vc_version)\.py$"):
        text = tree.read(p).decode("utf-8", "replace")
        m = re.search(r"version(?:_tuple)?\s*=\s*(?:VersionTuple\()?\W*(\d+)[.,]\s*(\d+)[.,]\s*(\d+)", text)
        out["engine"], out["engine_version"] = "renpy", m and ".".join(m.groups())
        out["linux_inside"] = sorted({m[1] for q in tree.files if (m := re.search(r"autorun/lib/((?:py\d-)?linux-[\w]+)/", q))})
    elif has(r"\.jar$") and (has(r"Contents/(Java|app)/.*\.(jar|cfg)$") or has(r"libjli\.dylib$|libjvm\.dylib$")):
        out["engine"] = "java"
        rel = has(r"(Home|runtime|jre|jbr|jdk).*/release$")
        m = re.search(r'JAVA_VERSION="([^"]+)"', tree.read(rel).decode("utf-8", "replace")) if rel else None
        out["engine_version"] = m and m[1]
        jars, out["jar_native"] = [q for q in tree.files if q.startswith(c) and q.endswith(".jar")], {}
        import io, zipfile
        for q in jars:
            try:
                names = zipfile.ZipFile(io.BytesIO(tree.read(q))).namelist()
            except zipfile.BadZipFile:
                continue
            mac = [n for n in names if n.endswith((".dylib", ".jnilib"))]
            if mac:
                out["jar_native"][q.split("/")[-1]] = {"mac": len(mac), "linux": sum(n.endswith(".so") for n in names),
                                                       "linux_arm64": sum(n.endswith(".so") and bool(re.search("aarch64|arm64|armv8", n)) for n in names)}
        home = re.compile(r"/(jre|jdk|jbr|runtime|Home|PlugIns|Plugins)[^/]*/")
        out["loose_native"] = sorted(q[len(root):] for q in tree.files if q.startswith(c) and q.endswith((".dylib", ".jnilib")) and not home.search(q))
        out["jars"] = len(jars)
    elif p := has(r"\.runtimeconfig\.json$"):
        out["engine"] = "dotnet"
        r = json.loads(tree.read(p).decode("utf-8-sig"))["runtimeOptions"]
        out["engine_version"] = (r.get("framework") or (r.get("frameworks") or r.get("includedFrameworks") or [{}])[0]).get("version")
        dll = {q.split("/")[-1] for q in tree.files if q.endswith(".dll")}
        out["mac_ui"] = sorted(dll & {"Microsoft.macOS.dll", "Xamarin.Mac.dll", "Microsoft.MacCatalyst.dll", "Microsoft.Maui.dll"})
        out["portable_ui"] = sorted(dll & {"Avalonia.Base.dll", "Avalonia.dll", "Eto.dll", "MonoGame.Framework.dll", "FNA.dll", "Photino.NET.dll", "SDL2-CS.dll"})
        out["loose_native"] = sorted(q[len(root):] for q in tree.files if q.startswith(c) and q.endswith(".dylib"))
    else:
        native = {"flutter": r"FlutterMacOS\.framework/", "cef": r"Chromium Embedded Framework\.framework/", "unity": r"UnityPlayer\.dylib$", "qt": r"QtCore(\.framework/|.*\.dylib$)"}
        out["engine"] = next((k for k, v in native.items() if has(v)), "native")


def facts(tree):
    root = app_root(tree)
    if root is None:
        return {"engine": None, "why": "no app in it"}
    info = plist(tree, root + "Contents/Info.plist")
    out = {"app": root.rstrip("/").split("/")[-1], "id": info.get("CFBundleIdentifier"), "name": info.get("CFBundleDisplayName") or info.get("CFBundleName"),
           "version": info.get("CFBundleShortVersionString"), "schemes": sorted(s for t in info.get("CFBundleURLTypes", []) for s in t.get("CFBundleURLSchemes", [])),
           "files_opened": sorted({e for t in info.get("CFBundleDocumentTypes", []) for e in t.get("CFBundleTypeExtensions", [])}),
           "agent": bool(info.get("LSUIElement")), "store": root + "Contents/_MASReceipt/receipt" in tree.files}
    if not electron(tree, root, out):
        others(tree, root, out)
    return out
