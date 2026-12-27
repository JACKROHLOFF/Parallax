"""python3 -m unittest tests/test_engines.py: apps of our own making (real Mach-O and ELF files, made here with clang and gcc), a registry and a "release" of our own on
localhost, and Node in the place of Electron. What this can't show: that Electron itself opens a window. No app of anybody's and no downloaded program is started."""
import base64, functools, hashlib, http.server, io, json, os, plistlib, shutil, struct, subprocess, sys, tarfile, tempfile, threading, unittest, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import bundle, engine_swap, launch, natives, trees

T = Path(tempfile.mkdtemp(prefix="engines-"))
CLANG, GCC = shutil.which("clang"), shutil.which("gcc")
LLD = shutil.which("ld64.lld") or shutil.which("ld64.lld-18")
NODE = Path(shutil.which("node")).resolve().parents[1] / "include/node"
MACHINE = launch.ARCH
OTHER = {"arm64": "x64", "x64": "arm64"}[MACHINE]


@functools.lru_cache(None)
def macho(kind, node=True):
    c, o, out = T / f"{kind}.c", T / f"{kind}.o", T / f"{kind}{node}.macho"
    c.write_text("int napi_create_int32(void*,int,void**); int use(void*e,void**r){return napi_create_int32(e,1,r);} int main(void){return 0;}" if node else "int main(void){return 0;} char big[200000]={1};")
    subprocess.run([CLANG, "-target", "arm64-apple-macos11", "-c", c, "-o", o], check=True)
    subprocess.run([LLD, "-arch", "arm64", "-platform_version", "macos", "11.0", "11.0", "-undefined", "dynamic_lookup", *(["-dylib"] if kind == "library" else ["-e", "_main"]), "-o", out, o], check=True)
    return out.read_bytes()


@functools.lru_cache(None)
def elf(number, name="value"):
    c, out = T / f"e{number}.c", T / f"e{number}.node"
    c.write_text('#include <node_api.h>\nstatic napi_value init(napi_env e, napi_value x){napi_value v;napi_create_int32(e,%d,&v);napi_set_named_property(e,x,"%s",v);return x;}\nNAPI_MODULE(t,init)\n' % (number, name))
    subprocess.run([GCC, "-shared", "-fPIC", "-DNODE_GYP_MODULE_NAME=t", f"-I{NODE}", c, "-o", out], check=True)
    return out.read_bytes()


def for_other(data):
    """The same file, but its header says it is for the other processor."""
    return data[:18] + struct.pack("<H", {"arm64": 183, "x64": 62}[OTHER]) + data[20:]


def asar(files, unpacked=()):
    tree, data = {"files": {}}, b""
    for path, content in files.items():
        node = tree
        for part in path.split("/")[:-1]:
            node = node["files"].setdefault(part, {"files": {}})
        h = hashlib.sha256(content).hexdigest()
        e = node["files"][path.split("/")[-1]] = {"size": len(content), "integrity": {"algorithm": "SHA256", "hash": h, "blockSize": 4 << 20, "blocks": [h]}}
        if path in unpacked:
            e["unpacked"] = True
        else:
            e["offset"], data = str(len(data)), data + content
    text = json.dumps(tree).encode()
    pad = -len(text) % 4
    return struct.pack("<IIII", 4, 8 + len(text) + pad, 4 + len(text) + pad, len(text)) + text + bytes(pad) + data, hashlib.sha256(text).hexdigest()


def app(name, code, version="39.2.7", chrome="142.0.7444.235", fuse="0", packed=False, extra=None, identifier=None, unpacked=()):
    """An Electron app as electron-builder lays it out."""
    root = T / "apps" / f"{name}.app"
    shutil.rmtree(root, ignore_errors=True)
    code = {k: v.encode() if isinstance(v, str) else v for k, v in code.items()}
    info = {"CFBundleIdentifier": identifier or f"org.example.{name.lower()}", "CFBundleName": name, "CFBundleExecutable": name, "CFBundleShortVersionString": "1.2.3"}
    files = {f"Contents/{k}": v for k, v in (extra or {}).items()}
    if packed:
        blob, h = asar(code, unpacked)
        files["Contents/Resources/app.asar"] = blob
        files.update({f"Contents/Resources/app.asar.unpacked/{k}": code[k] for k in unpacked})
        info["ElectronAsarIntegrity"] = {"Resources/app.asar": {"algorithm": "SHA256", "hash": h}}
    else:
        files.update({f"Contents/Resources/app/{k}": v for k, v in code.items()})
    frame = "Contents/Frameworks/Electron Framework.framework/Versions/A/"
    files["Contents/Info.plist"] = plistlib.dumps(info)
    files[frame + "Resources/Info.plist"] = plistlib.dumps({"CFBundleVersion": version})
    files[frame + "Electron Framework"] = b"\0" * 64 + bundle.SENTINEL + bytes([1, 8]) + ("1011" + fuse + "001").encode() + f"\0Chrome/{chrome} Electron/{version}\0".encode()
    files["Contents/MacOS/" + name] = macho("program", False)
    for p, d in files.items():
        (root / p).parent.mkdir(parents=True, exist_ok=True)
        (root / p).write_bytes(d)
    return root


def pack(**more):
    return json.dumps({"name": "example", "productName": "Example", "version": "1.2.3", "main": "main.js", **more})


class Registry:
    """npm's registry and a page of releases, on this machine only."""
    files, packages = {}, {}

    @classmethod
    def start(cls):
        class Answer(http.server.BaseHTTPRequestHandler):
            def do_GET(self, head=False):
                data = cls.files.get(self.path)
                self.send_response(200 if data is not None else 404)
                self.send_header("Content-Length", str(len(data or b"")))
                self.end_headers()
                if data and not head:
                    self.wfile.write(data)

            def do_HEAD(self):
                self.do_GET(True)

            def log_message(self, *a):
                pass
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Answer)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"
        natives.REGISTRY = os.environ["NPM_REGISTRY"] = cls.url
        for k in ("http_proxy", "HTTP_PROXY"):
            os.environ.pop(k, None)
        cls.add("node-abi", "1.0.0", {"abi_registry.json": json.dumps([{"runtime": "electron", "target": "39.0.0", "abi": "140"}, {"target": "x"}]).encode()})
        cls.files["/node-abi/latest"] = cls.files["/node-abi/1.0.0"]

    @classmethod
    def add(cls, name, version, files, wrong=False, **meta):
        b = io.BytesIO()
        with tarfile.open(fileobj=b, mode="w:gz") as t:
            for n, d in {"package.json": json.dumps({"name": name, "version": version, "main": "index.js"}).encode(), **files}.items():
                i = tarfile.TarInfo("package/" + n)
                i.size = len(d)
                t.addfile(i, io.BytesIO(d))
        blob, at = b.getvalue(), f"/tar/{name.replace('/', '-')}-{version}.tgz"
        cls.files[at] = blob
        digest = base64.b64encode(hashlib.sha512(blob + (b"x" if wrong else b"")).digest()).decode()
        cls.files[f"/{name.replace('/', '%2f')}/{version}"] = json.dumps({"name": name, "version": version, "dist": {"tarball": cls.url + at, "integrity": "sha512-" + digest}, **meta}).encode()


def setUpModule():
    Registry.start()
    Registry.add("@x/twin-linux-" + MACHINE, "2.0.0", {"twin.node": elf(7), "index.js": b"module.exports=require('./twin.node')"})
    Registry.add("split", "1.0.0", {}, optionalDependencies={f"@y/split-linux-{MACHINE}": "1.0.0", "@y/split-win32-x64": "1.0.0"})
    Registry.add(f"@y/split-linux-{MACHINE}", "1.0.0", {"s.node": elf(5)}, optionalDependencies={f"@y/lib-linux-{MACHINE}": "3.0.0"})
    Registry.add(f"@y/lib-linux-{MACHINE}", "3.0.0", {"lib.so": elf(6)})
    Registry.add("inside", "1.0.0", {f"prebuilds/linux-{MACHINE}/inside.node": elf(8), "index.js": f"module.exports=require('./prebuilds/linux-{MACHINE}/inside.node')".encode()}, optionalDependencies={})
    Registry.add("mislabelled", "1.0.0", {f"prebuilds/linux-{MACHINE}/m.node": for_other(elf(8))})
    Registry.add("tobuild", "1.0.0", {"binding.gyp": b"{}"})
    Registry.add("macthing", "1.0.0", {"binding.gyp": b"{}"}, os=["darwin"])
    Registry.add("forged", "1.0.0", {f"prebuilds/linux-{MACHINE}/f.node": elf(8)}, wrong=True)
    launch.HOME = T / "home"
    os.environ["MAC_APP_ENGINES"] = str(launch.HOME)
    natives.TABLE = T / "natives.json"


def tearDownModule():
    Registry.server.shutdown()
    shutil.rmtree(T)


def judge(root, **more):
    return engine_swap.judge(trees.open_tree(root), **{"arch": MACHINE, "page": 16384, "known": {}, **more})


def native(name, version, os_=None, js="module.exports=require('./n.node')"):
    return {f"node_modules/{name}/package.json": json.dumps({"name": name, "version": version, "main": "index.js", **({"os": os_} if os_ else {})}), f"node_modules/{name}/index.js": js, f"node_modules/{name}/n.node": macho("library")}


class Bundles(unittest.TestCase):
    def test_archive_and_its_hash(self):
        r = app("Packed", {"package.json": pack(), "main.js": "1", "deep/er/file.js": "2"}, packed=True)
        f = bundle.facts(trees.open_tree(r))
        self.assertEqual((f["engine"], f["engine_version"], f["chrome"], f["asar_hash"], f["fuses"]["AsarIntegrity"]), ("electron", "39.2.7", "142.0.7444.235", "agrees", "0"))
        box = bundle.Asar(trees.open_tree(r), "Contents/Resources/app.asar")
        self.assertEqual((box.read("deep/er/file.js"), box.broken()), (b"2", []))
        p = r / "Contents/Resources/app.asar"
        p.write_bytes(p.read_bytes()[:-1] + b"3")
        self.assertEqual(bundle.Asar(trees.open_tree(r), "Contents/Resources/app.asar").broken(), ["deep/er/file.js"])

    def test_signing_after_packing_is_no_damage(self):
        r = app("Signed", {"package.json": pack(), "main.js": "1", "n.node": macho("library")}, packed=True, unpacked=("n.node",))
        with open(r / "Contents/Resources/app.asar.unpacked/n.node", "ab") as f:
            f.write(b"signature")
        self.assertEqual(bundle.Asar(trees.open_tree(r), "Contents/Resources/app.asar").broken(), [])

    def test_zip_is_read_like_a_folder(self):
        r = app("Zipped", {"package.json": pack(), "main.js": "1", **native("inside", "1.0.0")}, packed=True, unpacked=("node_modules/inside/n.node",))
        z = T / "a.zip"
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as out:
            for p in r.rglob("*"):
                if p.is_file():
                    out.write(p, "Zipped.app/" + str(p.relative_to(r)))
        a, b = bundle.facts(trees.open_tree(r)), bundle.facts(trees.open_tree(z))
        self.assertEqual({**a, "app": ""}, {**b, "app": ""})
        self.assertEqual([(n["package"], n["node"]) for n in a["native"]], [("inside", "napi")])

    def test_other_engines(self):
        def tree(name, files):
            root = T / "apps" / f"{name}.app"
            for p, d in {"Contents/Info.plist": plistlib.dumps({"CFBundleIdentifier": "a.b"}), **files}.items():
                (root / p).parent.mkdir(parents=True, exist_ok=True)
                (root / p).write_bytes(d)
            return judge(root, arch="arm64")
        g = tree("G4", {"Contents/Resources/G.pck": struct.pack("<4sIIII", b"GDPC", 2, 4, 3, 1)})
        self.assertEqual((g["engine"], g["engine_version"], g["verdict"]), ("godot", "4.3.1", "moves"))
        self.assertEqual(tree("G3", {"Contents/Resources/G.pck": struct.pack("<4sIIII", b"GDPC", 1, 3, 5, 0)})["verdict"], "stays")
        self.assertEqual(tree("GX", {"Contents/Resources/G.pck": struct.pack("<4sIIII", b"GDPC", 2, 4, 3, 1), "Contents/Frameworks/x.dylib": b"1"})["verdict"], "stays")
        love = tree("L", {"Contents/Frameworks/love.framework/Versions/A/Resources/Info.plist": plistlib.dumps({"CFBundleShortVersionString": "11.5"}), "Contents/Resources/game.love": b"PK"})
        self.assertEqual((love["engine"], love["engine_version"], love["verdict"]), ("love", "11.5", "moves"))

        def jar(*names):
            b = io.BytesIO()
            with zipfile.ZipFile(b, "w") as z:
                for n in names:
                    z.writestr(n, "x")
            return b.getvalue()
        good = tree("J", {"Contents/Java/a.jar": jar("a.class", "mac/x.dylib", "linux-aarch64/x.so"), "Contents/PlugIns/jre/Contents/Home/release": b'JAVA_VERSION="21.0.5"\n'})
        self.assertEqual((good["engine"], good["engine_version"], good["verdict"]), ("java", "21.0.5", "moves"))
        self.assertEqual(tree("J2", {"Contents/Java/a.jar": jar("mac/x.dylib", "linux-x86_64/x.so")})["loss"], ["a.jar (no Linux library)"])
        self.assertEqual(tree("N", {"Contents/MacOS/N": macho("program", False)})["verdict"], "stays")


class Asks(unittest.TestCase):
    def ask(self, code, **more):
        d = Path(tempfile.mkdtemp(dir=T))
        for n, t in {"package.json": pack(), "main.js": code, **more}.items():
            (d / n).parent.mkdir(parents=True, exist_ok=True)
            (d / n).write_text(t)
        r = subprocess.run(["node", "--expose-internals", str(HERE.parent / "asks.mjs"), str(d)], capture_output=True, text=True, check=True)
        return json.loads(r.stdout)

    def how(self, code, package="x", **more):
        a = self.ask(code, **more)
        return tuple(a[P]["packages"].get(package, {}).get("how") for P in ("darwin", "linux"))

    def test_the_platform_decides(self):
        for code, want in {
            "if (process.platform === 'darwin') require('x')": ("start", None),
            "const mac = process.platform === 'darwin'; const v = mac ? require('x') : 1": ("start", None),
            "const o = require('os'); if (o.platform() !== 'darwin') { require('x') }": (None, "start"),
            "function f() { if (process.platform !== 'darwin') return; require('x') } f()": ("start", None),
            "switch (process.platform) { case 'darwin': require('x'); break; default: 1 }": ("start", None),
            "({ darwin: () => require('x'), linux: () => 1 })[process.platform]()": ("called", None),
            "['darwin', 'linux'].includes(process.platform) && require('x')": ("start", "start"),
            "var m = process.platform; m === 'linux' || require('x')": ("start", None),
        }.items():
            with self.subTest(code):
                self.assertEqual(self.how(code), want)

    def test_how_surely_it_runs(self):
        for code, want in {
            "require('x')": "start", "try { require('x') } catch {}": "guarded", "exports.f = () => require('x')": "called",
            "app.whenReady().then(() => { require('x') })": "start", "app.on('ready', () => require('x'))": "start", "app.on('activate', () => require('x'))": "called",
            "function a() { b() } function b() { require('x') } a()": "start",
            "var r = wrap((e, m) => { m.exports = require('x') }); var y = r()": "start", "var r = wrap((e, m) => { m.exports = require('x') }); exports.f = () => r()": "called",
            "var mods = { 12: (e) => { e.exports = require('x') }, 13: (e, t, n) => { n(12) } }; function n(i) { mods[i]() } n(13)": "start",
            "var mods = { 12: (e) => { e.exports = require('x') }, 13: (e, t, n) => { try { n(12) } catch {} } }; function n(i) { mods[i]() } n(13)": "guarded",
        }.items():
            with self.subTest(code):
                self.assertEqual(self.how(code), (want, want))
        self.assertEqual(self.how("require('./lib/a')", **{"lib/a.js": "require('x')"}), ("start", "start"))
        self.assertEqual(self.how("exports.f = () => require('./lib/a')", **{"lib/a.js": "require('x')"}), ("called", "called"))

    def test_what_it_asks_of_a_mac(self):
        a = self.ask("""const { app, systemPreferences: s } = require('electron'), { execFile } = require('child_process');
            app.dock.hide(); if (app.dock) app.dock.show(); app.dock?.bounce();
            exports.a = (w) => { w.setVibrancy('x'); execFile('/usr/bin/osascript'); s.getUserDefault('x', 'string') };
            if (process.platform === 'darwin') app.setActivationPolicy('accessory')""")
        self.assertEqual(a["linux"]["asks"]["electron"], {"app.dock": {"start": 1, "guarded": 3}, "win.setVibrancy": {"called": 1}, "systemPreferences.getUserDefault": {"called": 1}})
        self.assertIn("app.setActivationPolicy", a["darwin"]["asks"]["electron"])
        self.assertIn("osascript", a["linux"]["asks"]["command"])


class Natives(unittest.TestCase):
    def test_answers(self):
        for name, version, want in (("@x/twin-darwin-arm64" if MACHINE == "arm64" else "@x/twin-darwin-x64", "2.0.0", "ready"), ("inside", "1.0.0", "ready"), ("tobuild", "1.0.0", "build"), ("macthing", "1.0.0", "mac"), ("nobody", "1.0.0", "private")):
            self.assertEqual(natives.linux(name, version, "39.2.7")["verdict"], want, name)
        self.assertNotIn(MACHINE, natives.linux("mislabelled", "1.0.0"), "the file's own header counts, not its folder")

    def test_a_build_in_several_packages(self):
        self.assertEqual(natives.fetch("split", "1.0.0", T / "split", MACHINE), ["split", f"@y/split-linux-{MACHINE}", f"@y/lib-linux-{MACHINE}"])

    def test_a_forged_package_is_refused(self):
        with self.assertRaises(SystemExit):
            natives.fetch("forged", "1.0.0", T / "forged", MACHINE)
        self.assertFalse((T / "forged").exists())


class Verdicts(unittest.TestCase):
    def test_reasons_to_stay(self):
        code = {"package.json": pack(), "main.js": "1"}
        self.assertEqual(judge(app("A", code))["verdict"], "moves")
        self.assertEqual(judge(app("B", code, fuse="1", packed=True))["verdict"], "stays")
        self.assertEqual(judge(app("C", code, extra={"_MASReceipt/receipt": b"x"}))["verdict"], "stays")
        old = app("D", code, version="17.1.0", chrome="98.0.4758.102")
        self.assertEqual((judge(old)["verdict"], judge(old, page=4096)["verdict"]), ("stays", "moves"))
        self.assertEqual(judge(app("E", code, version="34.3.0", chrome="132.0.6834.196"))["work"]["flags"], ["--js-flags=--nodecommit_pooled_pages"])
        r = app("F", code, packed=True)
        p = r / "Contents/Resources/app.asar"
        p.write_bytes(p.read_bytes().replace(b"main.js", b"mein.js", 1))
        self.assertEqual(judge(r)["why"], ["its code isn't what its own Info.plist says it is"])

    def test_native_modules(self):
        def j(main, *mods):
            return judge(app("N", {"package.json": pack(), "main.js": main, **{k: v for m in mods for k, v in m.items()}}))
        mac = native("macthing", "1.0.0", ["darwin"])
        self.assertEqual(j("require('macthing')", mac)["verdict"], "stays")
        self.assertEqual(j("if (process.platform === 'darwin') require('macthing')", mac)["verdict"], "moves")
        self.assertEqual(j("try { require('macthing') } catch {}", mac)["loss"], ["macthing (macOS only, the app copes without it)"])
        ready = j("require('inside')", native("inside", "1.0.0"))
        self.assertEqual((ready["verdict"], ready["work"]["modules"]), ("moves", {"inside": {"version": "1.0.0", "from": "npm:inside"}}))
        self.assertEqual(j("require('tobuild')", native("tobuild", "1.0.0"))["work"]["build"], ["tobuild@1.0.0"])

    def test_programs(self):
        f = judge(app("P", {"package.json": pack(), "main.js": "1"}, extra={"Resources/bin/rg": macho("program", False), "Resources/bin/own-helper": macho("program", False), "PlugIns/Look.appex/Contents/MacOS/Look": macho("program", False)}))
        self.assertEqual((f["work"]["programs"], f["work"]["darling"], f["loss"]), ({"Resources/bin/rg": "rg"}, ["Resources/bin/own-helper"], ["appex: Look"]))


MAIN = r"""
const { app, systemPreferences, BrowserWindow, autoUpdater, utilityProcess } = require('electron');
const cp = require('child_process'), path = require('path'), fs = require('fs'), { Worker } = require('worker_threads');
const out = { platform: process.platform, packaged: app.isPackaged, resources: process.resourcesPath, at: app.getAppPath(), name: app.getName(), version: app.getVersion(), user: app.getPath('userData'), desktop: app.desktop,
  main: require.main === module, args: process.argv.slice(1), inside: require('inside').value, twin: require('@x/twin').value, ownFile: [require('./native/node_sqlite3.node').value, require('./native/keytar.node').value] };
try { require('macthing'); } catch (e) { out.mac = e.code; }
const w = new BrowserWindow(); w.setVibrancy('sidebar'); w.setSimpleFullScreen(true); w.setRepresentedFilename('/a');
out.window = [w.isSimpleFullScreen(), w.getRepresentedFilename(), w.isMovable(), w.isClosable()];
app.dock.setBadge('4'); out.badge = app.badge;
systemPreferences.setUserDefault('k', 'string', 'v'); out.defaults = [systemPreferences.getUserDefault('k', 'string'), systemPreferences.getUserDefault('none', 'array'), systemPreferences.getUserDefault('AppleInterfaceStyle', 'string')];
out.media = systemPreferences.getMediaAccessStatus('camera');
const bin = path.join(process.resourcesPath, 'bin');
out.open = cp.execFileSync('/usr/bin/open', ['https://example.org/']).toString().trim();
out.shell = cp.execSync('/usr/bin/sw_vers -productName').toString().trim();
out.helper = cp.spawnSync(path.join(bin, 'own-helper'), ['--x', bin]).stdout.toString().trim().split('\n');
out.known = cp.execFileSync(path.join(bin, 'rg'), ['a']).toString().trim();
const say = (c) => new Promise((ok) => { let t = ''; c.stdout.on('data', (d) => t += d); c.on('close', () => ok(t.trim())); });
(async () => {
  out.missing = cp.execFileSync(path.join(bin, 'restic'), ['a']).toString().trim().split('\n').at(-2);
  out.osascript = await new Promise((ok) => cp.exec('/usr/bin/osascript -e 1', (e) => ok(e.code)));
  out.async = await say(cp.spawn(path.join(bin, 'own-helper'), ['y']));
  out.fork = await say(cp.fork(path.join(__dirname, 'child.js'), ['a'], { silent: true }));
  out.utility = await say(utilityProcess.fork(path.join(__dirname, 'child.js'), ['b']));
  out.worker = await new Promise((ok) => new Worker("require('worker_threads').parentPort.postMessage(require(process.env.CHILD_DIR + '/node_modules/inside').value)", { eval: true, env: { ...process.env, CHILD_DIR: __dirname } }).on('message', ok).on('error', (e) => ok(String(e))));
  out.update = await new Promise((ok) => { autoUpdater.on('update-not-available', () => ok('none')); autoUpdater.checkForUpdates(); });
  fs.writeFileSync(process.env.TEST_OUT, JSON.stringify(out));
})();
"""


class Running(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        dist = T / "dist"
        (dist / "resources").mkdir(parents=True)
        shutil.copy(HERE / "fake-electron.sh", dist / "electron")
        shutil.copy(HERE / "fake-electron.js", dist)
        (dist / "electron").chmod(0o755)
        cls.dist = dist
        for v in ("26.6.10", "39.2.7"):
            launch.engine(v, dist)
        bin_ = T / "bin"
        bin_.mkdir()
        for name, text in {"darling": 'for a; do echo "$a"; done', "rg": "echo system rg $1", "opener": 'echo "opened $1"'}.items():
            (bin_ / name).write_text("#!/bin/sh\n" + text + "\n")
            (bin_ / name).chmod(0o755)
        os.environ["PATH"] = f"{bin_}:{os.environ['PATH']}"
        os.environ["MAC_APP_XDG_OPEN"] = "opener"

    def start(self, root, *args):
        out = T / "out.json"
        out.unlink(missing_ok=True)
        r = subprocess.run([sys.executable, str(HERE.parent / "launch.py"), "run", str(root), *args], capture_output=True, text=True, timeout=20, env={**os.environ, "TEST_OUT": str(out)})
        self.assertTrue(out.exists(), r.stdout + r.stderr)
        return json.loads(out.read_text())

    def everything(self, name, version):
        twin = f"@x/twin-darwin-{MACHINE}"
        code = {"package.json": pack(dependencies={"sqlite3": "^1.0.0", "keytar": "1.0.0"}), "main.js": MAIN, "child.js": "console.log(process.argv[2], require('inside').value)", **native("inside", "1.0.0"), **native(twin, "2.0.0", ["darwin"]), **native("macthing", "1.0.0", ["darwin"]),
                "node_modules/@x/twin/package.json": json.dumps({"name": "@x/twin", "version": "2.0.0"}), "node_modules/@x/twin/index.js": "module.exports = require(`@x/twin-${process.platform}-${process.arch}`)", "native/node_sqlite3.node": macho("library"), "native/keytar.node": macho("library")}
        code["main.js"] = MAIN
        root = app(name, code, version=version, extra={"Resources/bin/rg": macho("program", False), "Resources/bin/restic": macho("program", False), "Resources/bin/own-helper": macho("program", False)})
        before = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob("*") if p.is_file()}
        record = launch.add(root)
        got = self.start(root, "some file.txt")
        self.assertEqual(before, {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob("*") if p.is_file()}, "the app's own files stay as they are")
        return root, record, got

    def test_a_whole_app(self):
        Registry.add("sqlite3", "1.0.0", {f"prebuilds/linux-{MACHINE}/s.node": elf(9)})
        Registry.add("keytar", "1.0.0", {f"prebuilds/linux-{MACHINE}/k.node": elf(4)})
        for name, version in (("Whole", "39.2.7"), ("Older", "26.6.10")):
            with self.subTest(version):
                root, record, got = self.everything(name, version)
                res, data = f"{root}/Contents/Resources", record["data"]
                guest = "/Volumes/SystemRoot"
                self.assertEqual({k: got[k] for k in ("platform", "packaged", "resources", "at", "name", "version", "user", "desktop", "main", "args")},
                                 {"platform": "linux", "packaged": True, "resources": res, "at": res + "/app", "name": "Example", "version": "1.2.3", "user": data + "/Example", "desktop": f"mac.{record['id']}.desktop", "main": True,
                                  "args": [f"--class=mac.{record['id']}", "some file.txt"]})
                self.assertEqual((got["inside"], got["twin"], got["ownFile"], got["mac"]), (8, 7, [9, 4], "ERR_DLOPEN_FAILED"))
                self.assertEqual(got["window"], [True, "/a", "Linux's own", True])
                self.assertEqual((got["badge"], got["defaults"], got["media"], got["update"]), (4, ["v", [], "Dark"], "granted", "none"))
                self.assertEqual((got["open"], got["shell"], got["osascript"], got["known"]), ("opened https://example.org/", "macOS", 1, "system rg a"))
                self.assertEqual(got["helper"][:3], ["shell", "/bin/bash", "-c"])
                self.assertEqual(got["helper"][-3:], [guest + res + "/bin/own-helper", "--x", guest + res + "/bin"])
                self.assertIn(guest + res + "/bin/own-helper", got["async"])
                self.assertEqual(got["missing"], guest + res + "/bin/restic" if not shutil.which("restic") else got["missing"], "a known program that isn't installed goes to Darling too")
                self.assertEqual((got["fork"], got["utility"], got["worker"]), ("a 8", "b 8", 8))

    def test_an_app_of_modules(self):
        root = app("Esm", {"package.json": pack(type="module"), "main.js": "import fs from 'fs'; import n from 'inside'; import { app } from 'electron'; import { spawnSync } from 'child_process'; fs.writeFileSync(process.env.TEST_OUT, JSON.stringify([n.value, app.getName(), spawnSync('/usr/bin/sw_vers', ['-productName']).stdout.toString().trim()]))".replace("import { app } from 'electron'", "import { createRequire } from 'module'; const { app } = createRequire(import.meta.url)('electron')"), **native("inside", "1.0.0")})
        launch.add(root)
        self.assertEqual(self.start(root), [8, "Example", "macOS"])

    def test_changes_and_ways_back(self):
        def which(x):
            return subprocess.run([sys.executable, str(HERE.parent / "launch.py"), "which", str(x)], capture_output=True, text=True).stdout.strip()
        root = app("Way", {"package.json": pack(name="way", productName="Way"), "main.js": "1"})
        self.assertEqual(which(root), "darling")
        record = launch.add(root)
        self.assertEqual((which(root), which(record["id"])), ("engine", "engine"))
        (root / "Contents/Resources/app/package.json").write_text(pack(version="9"))
        self.assertEqual(which(root), "darling", "a changed app isn't started before it has been looked at")
        os.environ["DPREFIX"] = str(T / "darling")
        saved = T / "darling/Users/me/Library/Application Support/Example"
        saved.mkdir(parents=True)
        (saved / "notes").write_text("mine")
        record = launch.add(root)
        launch.bring_data(record)
        self.assertEqual((Path(record["data"]) / "Example/notes").read_text(), "mine")
        with self.assertRaises(SystemExit):
            launch.bring_data(record)

    def test_an_engine_that_was_tampered_with(self):
        z, name = io.BytesIO(), f"electron-v40.0.0-linux-{MACHINE}.zip"
        with zipfile.ZipFile(z, "w") as out:
            out.writestr("electron", "#!/bin/sh\n")
            out.writestr("resources/default_app.asar", "")
        launch.RELEASES = Registry.url
        Registry.files[f"/v40.0.0/{name}"] = z.getvalue()
        Registry.files["/v40.0.0/SHASUMS256.txt"] = f"{'0' * 64} *{name}\n".encode()
        with self.assertRaises(SystemExit):
            launch.engine("40.0.0")
        self.assertFalse((launch.HOME / "engines/40.0.0").exists())
        Registry.files["/v40.0.0/SHASUMS256.txt"] = f"{hashlib.sha256(z.getvalue()).hexdigest()} *{name}\n".encode()
        self.assertTrue((launch.engine("40.0.0") / "resources/app/boot.mjs").exists())


if __name__ == "__main__":
    unittest.main()
