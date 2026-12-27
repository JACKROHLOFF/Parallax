"""natives.py: is there a Linux build of a native Node module that a Mac app brings, in the very same version? Asks the public npm registry and, for modules that keep
their builds there, the module's own GitHub releases; looks into the packages to see that a build is really one (the file's own header says for which processor).

    natives.py NAME VERSION [ELECTRON]          one module
    natives.py --facts FACTS.json...            all modules of these apps; answers are kept in tables/natives.json and not asked again
    natives.py --fetch NAME VERSION FOLDER ARCH puts the package with its Linux build into FOLDER/node_modules, checked against the registry's sha512

Answers: ready (published for Linux), build (its source is published and doesn't rule Linux out), mac (made for macOS only), private (nobody publishes it)."""
import base64, concurrent.futures, functools, hashlib, io, json, os, re, struct, sys, tarfile, urllib.error, urllib.parse, urllib.request
from pathlib import Path

TABLE = Path(__file__).resolve().parent / "tables/natives.json"
REGISTRY = os.environ.get("NPM_REGISTRY", "https://registry.npmjs.org")
ELF = {183: "arm64", 62: "x64"}
MAC = re.compile(r"(^|[-_/.])(darwin|mac|macos|osx)(?=$|[-_/.])")


@functools.lru_cache(None)
def get(url, head=False):
    """The bytes at an address (or True for a head), None if there is nothing."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD" if head else "GET", headers={"User-Agent": "engines"}), timeout=60) as r:
            return True if head else r.read()
    except urllib.error.HTTPError as e:
        if e.code in (403, 404, 405, 410):
            return None
        raise


def meta(name, version):
    data = get(f"{REGISTRY}/{name.replace('/', '%2f')}/{version}")
    return json.loads(data) if data else None


def processor(head):
    """arm64, x64 or None: what an ELF file is for."""
    return ELF.get(struct.unpack_from("<H", head, 18)[0]) if head[:4] == b"\x7fELF" else None


def inside(blob):
    """Linux builds in a package: {arch: [files]}, and whether there is source to build."""
    found, source = {}, False
    with tarfile.open(fileobj=io.BytesIO(blob)) as t:
        for m in t:
            if not m.isfile():
                continue
            source |= m.name.endswith("/binding.gyp") and m.name.count("/") == 1 or m.name.endswith("/Cargo.toml") and m.name.count("/") == 1
            if m.size > 64 and not m.name.endswith((".js", ".ts", ".json", ".map", ".h", ".c", ".cc", ".cpp")):
                if (arch := processor(t.extractfile(m).read(20))) and "musl" not in m.name and "android" not in m.name:
                    found.setdefault(arch, []).append(m.name.split("/", 1)[1])
    return found, source


def siblings(name):
    """The names a package made for the Mac could have for Linux."""
    out = []
    for new in ("linux", ):
        base = MAC.sub(lambda m: m[1] + new, name).removesuffix("-metal").replace("-universal", "-arm64")
        for arch in ("arm64", "x64"):
            n = re.sub(r"-(arm64|x64|aarch64|x86_64|universal)(?=$|-)", "-" + arch, base)
            out += [(arch, n + tail) for tail in ("", "-gnu", "-glibc")]
        out += [(None, base)]
    return out


@functools.lru_cache(None)
def abis():
    """{major of Electron: number of its module interface}, from the package node-abi (MIT)."""
    blob = get(json.loads(get(f"{REGISTRY}/node-abi/latest"))["dist"]["tarball"])
    with tarfile.open(fileobj=io.BytesIO(blob)) as t:
        rows = json.load(t.extractfile("package/abi_registry.json"))
    return {r["target"].split(".")[0]: r["abi"] for r in rows if r.get("runtime") == "electron" and "abi" in r}


def released(m, electron):
    """Builds beside the module's releases, as prebuild-install and node-pre-gyp name them: {arch: address}"""
    name, version, binary = m["name"], m["version"], m.get("binary") or {}
    repo = re.search(r"github\.com[/:]([^/]+/[^/#]+?)(?:\.git)?(?:[/#]|$)", str((m.get("repository") or {}).get("url") if isinstance(m.get("repository"), dict) else m.get("repository")))
    install, abi, out = " ".join((m.get("scripts") or {}).values()), abis().get(str(electron).split(".")[0]) if electron else None, {}
    short = name.split("/")[-1]
    for arch in ("arm64", "x64"):
        tries = []
        if binary.get("host"):  # node-pre-gyp
            for napi in binary.get("napi_versions") or [3]:
                for libc in ("glibc", "unknown"):
                    word = {"name": short, "version": version, "major": version.split(".")[0], "platform": "linux", "arch": arch, "napi_build_version": str(napi), "libc": libc, "configuration": "Release",
                            "node_abi": f"electron-v{'.'.join(str(electron).split('.')[:2])}", "node_napi_label": f"napi-v{napi}", "toolset": "", "module_name": binary.get("module_name", short)}
                    path = "/".join(x.strip("./") for x in (binary["host"].replace("https://", "https:§§"), binary.get("remote_path", ""), binary.get("package_name", "{module_name}-v{version}-{node_abi}-{platform}-{arch}.tar.gz")) if x.strip("./"))
                    tries.append(re.sub(r"\{(\w+)\}", lambda w: word.get(w[1], ""), path).replace("§§", "//"))
        elif repo and re.search(r"prebuild|node-gyp-build|install", install):
            tag = f"https://github.com/{repo[1]}/releases/download/v{version}/{short}-v{version}-"
            tries += [f"{tag}napi-v{n}-linux{libc}-{arch}.tar.gz" for n in binary.get("napi_versions") or (3, 6, 8) for libc in ("", "glibc")]
            tries += [f"{tag}electron-v{abi}-linux-{arch}.tar.gz"] if abi else []
        if hit := next((u for u in dict.fromkeys(tries) if get(u, head=True)), None):
            out[arch] = hit
    return out


def linux(name, version, electron=None):
    """{"verdict", "arm64", "x64" (where the build is), "why"}"""
    if not version:
        return {"verdict": "private", "why": "no version in the app"}
    m = meta(name, version)
    if MAC.search(name) or (m and m.get("os") == ["darwin"]):
        found = {}
        if MAC.search(name):
            for arch, other in siblings(name):
                if arch in found or not (o := meta(other, version)):
                    continue
                files, _ = inside(get(o["dist"]["tarball"]))
                for a in files:
                    found.setdefault(a, f"npm:{other}")
        return {"verdict": "ready" if found else "mac", **found, "why": "a package of its own for each system" if found else "made for macOS only"}
    if not m:
        return {"verdict": "private", "why": "not on npm in this version"}
    files, source = inside(get(m["dist"]["tarball"]))
    if files:
        return {"verdict": "ready", **{a: f"npm:{name}" for a in files}, "why": "in the package itself"}
    found = {}
    for dep, v in {**(m.get("optionalDependencies") or {}), **(m.get("dependencies") or {})}.items():
        if re.search(r"linux", dep) and not re.search("musl|android", dep) and re.fullmatch(r"[\d.]+[\w.-]*", v) and (o := meta(dep, v)):
            for a in inside(get(o["dist"]["tarball"]))[0]:
                found.setdefault(a, f"npm:{dep}")
    if found:
        return {"verdict": "ready", **found, "why": "a package of its own for each system"}
    if found := released(m, electron):
        return {"verdict": "ready", **found, "why": "beside its release"}
    if m.get("os") and "linux" not in m["os"] and not any(o.startswith("!") for o in m["os"]):
        return {"verdict": "mac", "why": f"only for {', '.join(m['os'])}"}
    return {"verdict": "build" if source or m.get("gypfile") else "private", "why": "source on npm, no Linux build found" if source or m.get("gypfile") else "no source and no build on npm"}


def fetch(name, version, folder, arch):
    """The package itself, and its build for Linux where that lies elsewhere; no script of it is run."""
    answer, done = linux(name, version, os.environ.get("ELECTRON")), []

    def unpack(package, v):
        m = meta(package, v)
        blob, want = get(m["dist"]["tarball"]), m["dist"]["integrity"].split("-", 1)
        if want[0] != "sha512" or base64.b64encode(hashlib.sha512(blob).digest()).decode() != want[1]:
            raise SystemExit(f"{package} {v}: the download is not what the registry says")
        put(blob, Path(folder) / "node_modules" / package, 1)
        done.append(package)
        for dep, v in {**(m.get("dependencies") or {}), **(m.get("optionalDependencies") or {})}.items():  # sharp keeps its library in a package of its own
            if f"linux-{arch}" in dep and "musl" not in dep and re.fullmatch(r"\d+\.\d+\.\d+[\w.-]*", v) and dep not in done:
                unpack(dep, v)

    def put(blob, to, strip):
        with tarfile.open(fileobj=io.BytesIO(blob)) as t:
            for m in t:
                parts = m.name.split("/")[strip:]
                if m.isfile() and parts and ".." not in parts and not m.name.startswith("/"):
                    p = to.joinpath(*parts)
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_bytes(t.extractfile(m).read())
    if answer["verdict"] != "ready" or arch not in answer:
        raise SystemExit(f"{name} {version}: no build for Linux on {arch} ({answer['why']})")
    place = answer[arch]
    if not MAC.search(name):
        unpack(name, version)
    if place.startswith("npm:") and place[4:] != name and place[4:] not in done:
        m = meta(name, version) or {}
        unpack(place[4:], {**(m.get("dependencies") or {}), **(m.get("optionalDependencies") or {})}.get(place[4:], version))
    elif not place.startswith("npm:"):
        blob = get(place)
        put(blob, Path(folder) / "node_modules" / name, 0)
        done.append(f"{place} sha256 {hashlib.sha256(blob).hexdigest()}")
    return done


# Native parts that a bundler took out of their package, by the name of the file; the version then comes from the app's own list of dependencies.
FILES = {"node_sqlite3": "sqlite3", "better_sqlite3": "better-sqlite3", "keytar": "keytar", "pty": "node-pty", "watcher": "@parcel/watcher", "uiohook-napi": "uiohook-napi", "fsevents": "fsevents",
         "permissions": "node-mac-permissions", "spellchecker": "spellchecker", "kerberos": "kerberos", "koffi": "koffi", "node_libcurl": "@getinsomnia/node-libcurl", "bindings": "@serialport/bindings-cpp",
         "bufferutil": "bufferutil", "usb_bindings": "usb", "detection": "usb-detection", "sharp": "sharp", "onnxruntime_binding": "onnxruntime-node"}


RECIPES = json.loads((TABLE.parent / "versions.json").read_text()) if (TABLE.parent / "versions.json").exists() else {}  # versions that an app doesn't tell, from its published source


def parts(facts):
    """The native modules of an app, one entry each: {"name", "version", "stable", "path", "program", "guess"}; name None if nothing tells what it is."""
    out, wanted = {}, {**RECIPES.get(str(facts.get("id")), {}).get(str(facts.get("version")), {}), **facts.get("package", {}).get("optionalDependencies", {}), **facts.get("package", {}).get("dependencies", {})}
    for n in facts.get("native", []) + facts.get("beside", []):
        file = n["path"].split("/")[-1]
        name, version, guess = n.get("package"), n.get("version"), False
        if not file.endswith(".node") and not (name and MAC.search(name)):
            continue
        if n["node"] is None and file.endswith(".node") and n.get("size", 1 << 20) < 120000:
            continue  # an empty shell: a module for Windows, compiled on a Mac
        if not name:
            stem = re.sub(r"[-.](darwin|mac|arm64|x64|universal).*$|-[A-Z0-9]{8}$", "", file[:-5])
            name = FILES.get(file[:-5]) or FILES.get(stem)
            guess = bool(name)
            if name and (m := re.search(r"\d+\.\d+\.\d+[\w.-]*", str(wanted.get(name, "")))):
                version = m[0]
        e = out.setdefault(name or file, {"name": name, "version": version, "stable": n["node"] != "v8", "path": n["path"], "guess": guess, "files": []})
        e["files"].append(file)
        e["stable"] &= n["node"] != "v8"
        e["version"] = e["version"] or version
    return list(out.values())


def table():
    return json.loads(TABLE.read_text()) if TABLE.exists() else {}


def key(name, version, electron, stable):
    """A module with the stable interface serves every Electron; another one only its own."""
    return f"{name}@{version}" + ("" if stable or not electron else f" electron {electron.split('.')[0]}")


if __name__ == "__main__":
    if sys.argv[1] == "--facts":
        known, todo = table(), {}
        for f in sys.argv[2:]:
            d = json.loads(Path(f).read_text())
            for n in parts(d) if d.get("engine") == "electron" else []:
                if n["name"]:
                    todo[key(n["name"], n["version"], d["engine_version"], n["stable"])] = n["name"], n["version"], d["engine_version"]

        def one(item):
            try:
                return item[0], linux(*item[1])
            except Exception as e:
                return item[0], {"verdict": "?", "why": f"{type(e).__name__}: {e}"[:120]}
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            for k, answer in pool.map(one, [(k, v) for k, v in todo.items() if known.get(k, {}).get("verdict", "?") == "?"]):
                known[k] = answer
        TABLE.write_text(json.dumps(dict(sorted(known.items())), indent=0, ensure_ascii=False) + "\n")
        count = {}
        for k in todo:
            v = known[k]
            count[v["verdict"] + (" x64 only" if v["verdict"] == "ready" and "arm64" not in v else "")] = count.get(v["verdict"] + (" x64 only" if v["verdict"] == "ready" and "arm64" not in v else ""), 0) + 1
        print(len(todo), "modules:", count)
    elif sys.argv[1] == "--fetch":
        print("\n".join(fetch(*sys.argv[2:6])))
    else:
        print(json.dumps(linux(*sys.argv[1:4]), indent=1))
