#!/usr/bin/env python3
"""brings.py [APP...]: the picture catalogues (Assets.car) that downloaded apps bring, and what in them Darling's reader (NSAssetCatalog.m) can't read. No app is started. Sealed apps stay out
One line per kind of picture: how many pictures in how many apps, readable or not. What can't be read lies in LAB/scratch/brings/APP/ afterwards, for whoever writes the decoder"""
import collections, json, os, re, struct, subprocess, sys, shutil, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; LAB = Path(os.environ.get("LAB", "/srv/lab")); FROM = LAB / "farm/downloads"; TO = LAB / "scratch/brings"
READS = LAB / "src/darling-work/src/external/cocotron/AppKit/NSAssetCatalog.m"
NAMES = {0: "plain", 1: "run-length", 2: "gzip", 3: "lzvn", 4: "lzfse", 5: "jpeg-lzfse", 6: "blurred", 7: "astc", 8: "palette", 9: "hevc", 10: "deepmap", 11: "deepmap2", 12: "dxtc"}


def renditions(b):
    """(name, width, height, scale, format, layout, compression, data) of every picture in a catalogue. The numbers stand in the header that NSAssetCatalog.m describes"""
    i = -1
    while (i := b.find(b"ISTC", i + 1)) >= 0:
        if len(b) < i + 184: return
        _, _, w, h, scale = struct.unpack_from("<5I", b, i + 4); form = b[i + 24:i + 28][::-1]; layout, = struct.unpack_from("<H", b, i + 36); name = b[i + 40:i + 168].split(b"\0")[0].decode("utf8", "replace")
        extra, _, _, n = struct.unpack_from("<4I", b, i + 168); d = b[i + 184 + extra:i + 184 + extra + n]
        yield name, w, h, scale, form.decode("latin1").strip("\0 "), layout, struct.unpack_from("<I", d, 8)[0] if d[:4] == b"MLEC" and len(d) >= 16 else None, d


def known():
    s = READS.read_text(); return {int(n) for n in re.findall(r"^\s*Compression\w+ = (\d+)", s, re.M)}, {bytes.fromhex(x).decode("latin1").strip() for x in re.findall(r"PixelFormat\w+ = 0x([0-9a-f]{8})", s)} | {"RGBW", "GRAY"} & set(re.findall(r"RGBW|GRAY", s))


def one(f):
    app = f.name.rsplit(".", 1)[0]; to = TO / app; shutil.rmtree(to, ignore_errors=True); found = []
    with tempfile.TemporaryDirectory(dir=LAB / "scratch") as t:
        subprocess.run([os.environ["SEVENZIP"], "x", "-y", "-bd", f"-o{t}", str(f), "-r", "*.car"], capture_output=True, stdin=subprocess.DEVNULL); subprocess.run(["chmod", "-R", "u+rwX", t], capture_output=True)
        for n, c in enumerate(sorted(p for p in Path(t).rglob("*.car") if p.is_file() and not p.is_symlink())):
            b = c.read_bytes(); seen = [(form, comp) for *_, form, layout, comp, _ in renditions(b) if comp is not None]; found += seen
            if any(form not in FORMATS or comp not in KINDS for form, comp in seen): to.mkdir(parents=True, exist_ok=True); (to / f"{n}-{c.name}").write_bytes(b)
    return app, found


if __name__ == "__main__":
    sealed = set(json.loads((HERE / "unseen.json").read_text())["sealed"]); KINDS, FORMATS = known(); TO.mkdir(parents=True, exist_ok=True); many, apps = collections.Counter(), collections.defaultdict(set)
    files = [f for f in sorted(FROM.iterdir()) if (a := re.sub(r"\.(?:tar\.)?\w+$", "", f.name)) not in sealed and not f.name.endswith(".part") and (len(sys.argv) < 2 or a in sys.argv[1:])]
    with ThreadPoolExecutor(int(os.environ.get("AT_ONCE", "2"))) as pool:
        for app, found in pool.map(one, files):
            for k in found: many[k] += 1; apps[k].add(app)
    print(f"{len(files)} apps, {len(set().union(*apps.values()) if apps else [])} with pictures that lie in a catalogue as pixels")
    for k, n in many.most_common(): print(f"{'reads  ' if k[0] in FORMATS and k[1] in KINDS else "CAN'T  "} {n:6} in {len(apps[k]):3} apps  {k[0]:5} {NAMES.get(k[1], k[1])}   {', '.join(sorted(apps[k])[:5])}")
