"""cc.py [TARGET...]: compiles these targets of Darling's own build description with its own flags into WORK/obj/TARGET, x86_64, only what changed (also in a header); without TARGET: all that world.py links. Says what doesn't compile.
TREE and WORK as for run.sh. The two flags that are added: frames in the old format, which Linux's C++ library reads, and folders behind all others for headers of the host (FreeType)."""
import hashlib, json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

TREE, WORK, T0 = os.environ["TREE"], os.environ["WORK"], time.time()
INDEX = f"{WORK}/index.json"
BEHIND = [os.path.dirname(os.path.abspath(__file__)) + "/headers", "/usr/include/freetype2", "/usr/include/dbus-1.0", "/usr/lib/x86_64-linux-gnu/dbus-1.0/include", f"{TREE}/src/external/tinyusdz/src/external/libjpeg-turbo", f"{WORK}/xinc"]
BEHIND += [d for d in [f"{TREE}/src/libdarlingservices/include"] if os.path.isdir(d)]  # (once ../services is in the tree)


def index():
    listed = f"{WORK}/cfg/compile_commands.json"
    if os.path.exists(listed) and (not os.path.exists(INDEX) or os.path.getmtime(INDEX) < os.path.getmtime(listed)):
        out = {}
        for c in json.load(open(listed)):
            if m := re.search(r"-o (\S*?)CMakeFiles/([^/]+)\.dir/(\S+)", c["command"]): out.setdefault(m[2], []).append([c["file"], c["command"], c["directory"]])
        json.dump(out, open(INDEX + ".new", "w")); os.replace(INDEX + ".new", INDEX)
    return json.load(open(INDEX))


seen = {}


def changed(path):
    if path not in seen: seen[path] = os.path.getmtime(path)
    return seen[path]


def one(job):
    target, source, command, folder = job
    out = f"{WORK}/obj/{target}/" + re.sub(r"\W", "_", os.path.relpath(source, TREE + "/src")).strip("_") + ".o"; os.makedirs(os.path.dirname(out), exist_ok=True)
    behind = " ".join(f"-idirafter {d}" for d in BEHIND)
    command = re.sub(r" -g(?= )", " -g0", re.sub(r" -o \S+ -c ", f" {behind} -femit-dwarf-unwind=always -MMD -MF {out}.d -w -o {out} -c ", command)); key = hashlib.md5(command.replace(os.path.dirname(os.path.abspath(__file__)), "@BARE@").encode()).hexdigest()  # (wherever this script lies: ready.sh takes objects to another machine)
    if os.path.exists(out) and os.path.exists(out + ".k") and open(out + ".k").read() == key:
        made = os.path.getmtime(out)
        try:
            if all(changed(x) <= made for x in open(out + ".d").read().replace("\\\n", " ").split()[1:] if x.startswith((TREE, WORK))): return None
        except OSError: pass
    os.makedirs(folder, exist_ok=True); r = subprocess.run(command, shell=True, cwd=folder, capture_output=True, text=True, errors="replace")
    if r.returncode: return source, [l for l in r.stderr.splitlines() if "error" in l][:3]
    open(out + ".k", "w").write(key); return True


if __name__ == "__main__":
    known, targets = index(), sys.argv[1:]
    if not targets:
        sys.argv = [sys.argv[0]]; import world; targets = world.targets()
    import world
    if "darling_services" in known and "darling_services" not in targets and {x.removesuffix("_obj") for x in targets} & set(world.SERVICES): targets = [*targets, "darling_services"]  # (../services: the core that these are linked with)
    files = {t: known.get(t) or known.get(t + "_obj") or known.get(t.removesuffix("_obj")) for t in targets}  # Darling renames one now and then; the folder keeps our name
    if gone := [t for t in targets if not files[t]]: print("not in this source:", *gone, file=sys.stderr)
    jobs = [(t, *x) for t in targets for x in files[t] or () if "libclosure/data.c" not in x[0]]
    with ThreadPoolExecutor(int(os.environ.get("JOBS", os.cpu_count()))) as pool: results = list(pool.map(one, jobs))
    bad = [r for r in results if isinstance(r, tuple)]
    print(f"{len(jobs)} files, {sum(r is True for r in results)} compiled, {len(bad)} failed, {time.time() - T0:.1f} s", file=sys.stderr)
    for source, errors in bad[:int(os.environ.get("SHOW", 40))]: print("  ", source.replace(TREE + "/src/", ""), " | ".join(x.replace(TREE + "/", "")[:200] for x in errors[:2]), file=sys.stderr)
