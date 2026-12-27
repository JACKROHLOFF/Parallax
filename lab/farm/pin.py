#!/usr/bin/env python3
"""pin.py: makes a run test the very versions of the apps that macOS recorded, not whatever Homebrew serves today.

    pin.py CASKS [LIST...]     CASKS: a clone of Homebrew/homebrew-cask with its history (git clone --bare --filter=blob:none). LIST: unseen-N (default: all that are recorded)

Writes farm/pins.json (for each recorded app: the recorded version, and for each kind of processor the address and checksum of exactly that version) and prints how far
Homebrew has moved on. "farm.py run" with FARM_LIST=FILE takes such a list in place of its own: "pin.py list x86_64 FILE" (or arm64) writes it from pins.json.
Of a recording only the app's version is read, never what was seen in it, so the blind lists stay blind."""
import json, lzma, re, subprocess, sys, tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
sys.dont_write_bytecode = True
import farm

PINS, ARCHS = HERE / "pins.json", ("x86_64", "arm64")
OLDEST, SINCE = 80, "2024-01-01"  # how many revisions of one cask are looked through, and how far back


def recorded(lists):
    """token -> the version and the lists it was recorded in; the newest recording counts"""
    out = {}
    packs = sorted((HERE / "reference").glob("unseen-*.tar.xz"), key=lambda p: int(re.search(r"\d+", p.name)[0]))
    for pack in packs:
        name = pack.name.removesuffix(".tar.xz")
        if lists and name not in lists:
            continue
        with tarfile.open(pack) as t:
            for m in t.getmembers():
                if m.name.endswith(".json") and not m.name.endswith(".seam.json"):
                    text = t.extractfile(m).read().decode(errors="replace")
                    if (v := re.search(r'"version":\s*"((?:[^"\\]|\\.)*)"', text)) and '"trouble"' not in text[:200]:
                        token = Path(m.name).stem
                        out[token] = {"recorded": v[1], "lists": sorted({*out.get(token, {}).get("lists", []), name})}
    return out


def git(casks, *args, feed=None):
    return subprocess.run(["git", "-C", str(casks), *args], input=feed, capture_output=True, check=True).stdout


def history(casks, tokens):
    """token -> [(commit, date, blob)], newest first: what stands in the newest tree, then what was there in the last years"""
    paths = {f"Casks/{t[0]}/{t}.rb": t for t in tokens}
    found, commit = {t: [] for t in tokens}, None
    def add(token, one):
        if token and one[2].strip("0") and len(found[token]) < OLDEST and all(one[2] != old[2] for old in found[token]):
            found[token].append(one)
    head = git(casks, "log", "-1", "--format=%H %cs", "HEAD").decode().split()
    for line in git(casks, "ls-tree", "-r", "HEAD", "Casks").decode().splitlines():
        meta, path = line.split("\t")
        add(paths.get(path), (*head, meta.split()[2]))
    # all of Casks in one walk: a filter of hundreds of paths takes git more than ten minutes, this a few seconds
    for line in git(casks, "log", f"--since={SINCE}", "--format=C %H %cs", "--raw", "--no-abbrev", "--no-renames", "HEAD", "--", "Casks").decode().splitlines():
        if line.startswith("C "):
            commit = line.split()[1:]
        elif line.startswith(":"):
            meta, path = line.split("\t")
            add(paths.get(path), (*commit, meta.split()[3]))
    return found


def texts(casks, blobs):
    """blob -> text; those that the clone doesn't hold are fetched all at once"""
    have = git(casks, "cat-file", "--batch-check", "--batch-all-objects").decode().split("\n")
    missing = sorted(set(blobs) - {line.split()[0] for line in have if line})
    if missing:
        git(casks, "-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "origin", "--no-tags", "--no-write-fetch-head", "--recurse-submodules=no", "--filter=blob:none", "--stdin",
            feed="\n".join(missing).encode())
    out, data, at = {}, git(casks, "cat-file", "--batch", feed="\n".join(blobs).encode()), 0
    for blob in blobs:
        end = data.index(b"\n", at)
        head = data[at:end].split()
        at = end + 1
        if head[1] == b"missing":
            continue
        size = int(head[2])
        out[blob] = data[at:at + size].decode(errors="replace")
        at += size + 1
    return out


def read(text, arch):
    farm.ARCH, farm.MINE, farm.OTHER = arch, *(("arm", "intel") if arch == "arm64" else ("intel", "arm"))
    return farm.cask(text, anywhere=True)[0]


def norm(v):
    return re.sub(r"(\.0)+$", "", v.strip().lower().lstrip("v"))


def says(cask_version, app_version):
    """Does the cask's version name the version that the app said it has? "1.4.2,77" and "v1.4.2.0" do for 1.4.2"""
    want = norm(app_version)
    return any(norm(part) == want for part in (cask_version, *cask_version.split(","), cask_version.split(",")[0].split("-")[0]))


def pin(casks, lists):
    apps = recorded(lists)
    past = history(casks, list(apps))
    text = texts(casks, sorted({b for h in past.values() for _, _, b in h}))
    for token, app in apps.items():
        for arch in ARCHS:
            for i, (commit, date, blob) in enumerate(past[token]):
                spec = read(text.get(blob, ""), arch)
                if not spec:
                    continue
                if i == 0:
                    app["current"] = spec["version"]
                if says(spec["version"], app["recorded"]):
                    app[arch] = {**spec, "commit": commit, "date": date}
                    break
    old = json.loads(PINS.read_text()) if PINS.exists() else {}
    PINS.write_text(json.dumps(old | apps, indent=0, sort_keys=True) + "\n")
    pinned = [a for a in apps.values() if "x86_64" in a]
    moved = [a for a in pinned if a.get("current") and not says(a["current"], a["recorded"])]
    split = [a for a in pinned if "arm64" in a and a["arm64"]["url"] != a["x86_64"]["url"]]
    print(f"{len(apps)} recorded apps: {len(pinned)} pinned to the recorded version for Intel, {sum('arm64' in a for a in apps.values())} for Apple Silicon.")
    print(f"Homebrew has moved on for {len(moved)} of the pinned apps: a run by today's list would test another version than macOS recorded.")
    print(f"{len(split)} apps are another download for Apple Silicon than for Intel: a run on an Intel machine doesn't test the very program that was recorded.")
    print("not pinned:", " ".join(t for t, a in apps.items() if "x86_64" not in a) or "none")


def main():
    args = sys.argv[1:]
    if len(args) == 3 and args[0] == "list" and args[1] in ARCHS:
        pins = json.loads(PINS.read_text())
        out = {t: {k: a[args[1]][k] for k in ("url", "sha256", "app", "version")} for t, a in pins.items() if args[1] in a}
        Path(args[2]).write_text(json.dumps(out, indent=0))
        return print(len(out), "apps in", args[2])
    if not args:
        sys.exit(__doc__)
    pin(Path(args[0]).resolve(), args[1:])


if __name__ == "__main__":
    main()
