#!/usr/bin/env python3
"""metal.py [APP...]: takes the compiled Metal libraries out of the farm's fetched apps (all, or those named) and lets cloud/air2spv.sh judge what Darling's
translator makes of each. No app runs for this, so all of them together take about a minute. The libraries stay in LAB/farm/metal/libraries: after a change to
the translator only `cloud/air2spv.sh --apps LAB/farm/metal/checked LAB/farm/metal/libraries` is needed. They belong to the apps: never into the repository."""
import concurrent.futures
import hashlib
import json
import pathlib
import shutil
import struct
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import farm  # noqa: E402

OUT = farm.FARM / "metal"


def libraries(data):
    at = 0
    while (at := data.find(b"MTLB", at)) >= 0:
        if at + 88 <= len(data):
            size, table = struct.unpack("<QQ", data[at + 16:at + 32])
            if 88 <= size <= len(data) - at and 88 <= table < size:
                yield data[at:at + size]
        at += 4


def take(token, spec):
    base, count = OUT / "unpacked", 0
    try:
        farm.fetch(token, spec, base)
    except Exception as e:  # an app for the other processor is unpacked all the same
        if not (base / token / "app").exists():
            return f"{token}: {e}"
    for p in (base / token / "app").rglob("*"):
        if p.is_file() and not p.is_symlink() and p.stat().st_size > 256:
            for blob in libraries(p.read_bytes()):
                (OUT / "libraries" / f"{token}-{hashlib.sha256(blob).hexdigest()[:8]}.metallib").write_bytes(blob)
                count += 1
    subprocess.run(["chmod", "-R", "u+w", str(base / token)], capture_output=True)
    shutil.rmtree(base / token, ignore_errors=True)
    (OUT / "done" / token).write_text(str(count))


def main():
    specs = json.loads((farm.FARM / "list.json").read_text())
    have = {p.name.split(".")[0] for p in (farm.FARM / "downloads").iterdir()}
    for name in ("libraries", "done", "unpacked"):
        (OUT / name).mkdir(parents=True, exist_ok=True)
    tokens = sys.argv[1:] or sorted(t for t in have if t in specs and not (OUT / "done" / t).exists())
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for problem in pool.map(lambda t: take(t, specs[t]), tokens):
            if problem:
                print(problem)
    print(len(tokens), "apps looked through;", len(list((OUT / "libraries").iterdir())), "libraries")
    subprocess.run(["bash", str(HERE.parent / "cloud/air2spv.sh"), "--apps", str(OUT / "checked"), str(OUT / "libraries")], check=True)


if __name__ == "__main__":
    main()
