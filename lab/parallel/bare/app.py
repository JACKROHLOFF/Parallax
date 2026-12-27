#!/usr/bin/env python3
"""app.py APP.app [ARGUMENT...]: runs a finished Mac app's program (its x86_64 part, with the frameworks and libraries that it brings) on Darling's own libraries in a plain Linux process, without a Darling. In env.sh's setting.
  SECONDS=10     ends it after so long (0: never)          BARE_PICTURES=folder   every window it draws, as a picture
  RIDE=a.o,b.o   objects that ride along as DYLD_INSERT_LIBRARIES would, for example mac-suite/suite/witness.m compiled with guest.sh       SWIFT=folder   where libswiftCore.dylib and the like lie, built for macOS on x86_64
  DRY=1          only says which libraries it would get and which names nobody has
  LAY=1          runs nothing: compiles the libraries, writes the list and says the command as JSON, for a caller that builds the sandbox itself (factory-next/reconstruction/pen)
**It runs the app's own code with your rights and no wall around it: only for programs that you may run, strangers' apps only inside the lab's sandbox.** What it can't do is in README.md: no answering services, no graphics card, no web engine."""
import json, os, plistlib, re, struct, subprocess, sys
from pathlib import Path
import world

HERE, TREE, WORK = Path(__file__).resolve().parent, os.environ["TREE"], os.environ["WORK"]


def commands(path):
    """The x86_64 part of a Mach-O file: its load commands."""
    d = Path(path).read_bytes(); at = 0
    if d[:4] == b"\xca\xfe\xba\xbe": at = next((struct.unpack_from(">5I", d, 8 + 20 * i)[2] for i in range(struct.unpack_from(">I", d, 4)[0]) if struct.unpack_from(">I", d, 8 + 20 * i)[0] == 0x1000007), None)
    if at is None or struct.unpack_from("<2I", d, at) != (0xfeedfacf, 0x1000007): sys.exit(f"{path} has no part for x86_64")
    c = at + 32
    for _ in range(struct.unpack_from("<I", d, at + 16)[0]): cmd, size = struct.unpack_from("<2I", d, c); yield cmd & 0x7fffffff, d[c:c + size]; c += size


def text(c, at=8): return c[struct.unpack_from("<I", c, at)[0]:].split(b"\0")[0].decode()


app = Path(sys.argv[1]).resolve(); plist = plistlib.loads((app / "Contents/Info.plist").read_bytes()); main = app / "Contents/MacOS" / plist.get("CFBundleExecutable", app.stem)
guest = f"/Applications/{app.name}"; order, system, seen, lost = [], [], set(), []


def follow(path, paths):
    if path in seen: return
    seen.add(path); cs = list(commands(path)); paths = paths + [text(c).replace("@loader_path", str(path.parent)).replace("@executable_path", str(main.parent)) for cmd, c in cs if cmd == 0x1c]
    for cmd, c in cs:
        if cmd not in (0xc, 0x18, 0x1f, 0x20, 0x23): continue
        n = text(c); own = [Path(n.replace("@loader_path", str(path.parent)).replace("@executable_path", str(main.parent)))] if n.startswith(("@loader_path", "@executable_path")) else [Path(p + n[6:]) for p in paths] if n.startswith("@rpath/") else []
        swift = os.environ.get("SWIFT"); own += [Path(swift) / Path(n).name] if swift and Path(n).name.startswith("libswift") else []
        if found := next((p.resolve() for p in own if p.exists()), None): follow(found, paths)
        elif n.startswith(("/System/", "/usr/lib/")) and not Path(n).name.startswith("libswift"): system.append(n)
        else: lost.append(n + ("" if cmd != 0x18 else " (may be missing)"))
    order.append(path)


follow(main.resolve(), []); index = json.load(open(f"{WORK}/index.json")); wanted = []
for n in dict.fromkeys(system):
    name = Path(n).stem if ".framework" in n else {"libc++.1": "cxx_obj", "libc++abi": "cxxabi_obj"}.get(Path(n).stem)
    if name and name not in world.WORLD and (t := next((t for t in (name, name + "_obj") if t in index), None)): world.LATER[name] = (n, [t]); wanted.append(name)
    elif name and name not in world.WORLD: lost.append(n)
if later := [t for n in wanted for t in world.LATER[n][1]]: subprocess.run([sys.executable, HERE / "cc.py", *later], stdout=None if os.environ.get("DRY") else subprocess.DEVNULL, env={**os.environ, "SHOW": "3"})
lay = Path(WORK, "root/Applications"); lay.mkdir(parents=True, exist_ok=True); link = lay / app.name
if link.is_symlink() or not link.exists(): link.unlink(missing_ok=True); link.symlink_to(app)
inside = lambda p: guest + "/" + str(p.relative_to(app)) if p.is_relative_to(app) else "/usr/lib/swift/" + p.name
listed = Path(WORK, "apps", app.stem + ".list"); listed.parent.mkdir(exist_ok=True); world.write(str(listed), [], wanted); lines = listed.read_text().rstrip().split("\n")[:-1]
if ride := os.environ.get("RIDE"): lines += ["= /private/var/tmp/ride.dylib", *(os.path.abspath(x) for x in ride.split(","))]
for p in order: lines += [f"= {inside(p)}", f"file {p}"]
listed.write_text("\n".join(lines) + "\n")
if lost: print("not here:", ", ".join(dict.fromkeys(lost)), file=sys.stderr)
env = {**os.environ, "HOME": "/Users/bare", "CFFIXED_USER_HOME": "/Users/bare"}; command = [f"{WORK}/bare", f"@{listed}", inside(main.resolve()), *sys.argv[2:]]
if os.environ.get("LAY"): print(json.dumps({"command": command, "guest": guest, "app": str(app), "id": plist.get("CFBundleIdentifier"), "not here": list(dict.fromkeys(lost))})); sys.exit()
if os.environ.get("DRY"):
    print(len(order), "of its own,", len(wanted), "further libraries of Darling's:", " ".join(wanted)); r = subprocess.run(command, capture_output=True, text=True, errors="replace", env={**env, "BARE_VERBOSE": "2", "BARE_ONLY_BIND": "1"})
    print("\n".join(sorted({l[17:] for l in r.stderr.splitlines() if l.startswith("bare: nobody has ")}))); sys.exit()
seconds = float(os.environ.get("SECONDS", "10"))
try: sys.exit(subprocess.run(command, env=env, timeout=seconds or None).returncode)
except subprocess.TimeoutExpired: print(f"ran for {seconds:g} seconds", file=sys.stderr)
