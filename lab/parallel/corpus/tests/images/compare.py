#!/usr/bin/env python3
"""compare.py LAYDOWN FACTS-FOLDER OUT.tsv [N]: Darling's reader of disk images (laydown.cpp, linked with darling-dmg's own sources) and the one in macimage.py, over the real images that Mac apps come in: every file by its content.
FACTS-FOLDER: facts/ of read_apps.py, which says which apps come in which kind of image. Two readers that share no code and agree are both right. N images (all), the rarest kinds first."""
import collections, concurrent.futures, hashlib, json, os, shutil, stat, subprocess, sys, unicodedata
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import macimage, read_apps  # noqa: E402

WORK = Path(os.environ.get("WORK", "/tmp/images"))
flat = lambda s: unicodedata.normalize("NFC", s)


def one(job):
    laydown, token, url, limit = job
    at = WORK / token
    shutil.rmtree(at, ignore_errors=True)
    at.mkdir(parents=True)
    try:
        read_apps.get(url, None, at / "image", limit)
        try:
            r = subprocess.run([laydown, str(at / "image")], capture_output=True, timeout=300)
            said, end = r.stdout.decode("utf-8", "replace").splitlines(), r.returncode
        except subprocess.TimeoutExpired:
            said, end = ["! hangs"], 1
        theirs, trouble = {}, [l for l in said if l.startswith("!")]
        if end < 0:
            trouble.append(f"! ended by signal {-end}")
        for l in said:
            if l[:2] in ("d ", "f ", "l "):
                kind, mode, size, digest, path = l.split(" ", 4)
                theirs[flat(path)] = (kind, "" if kind == "d" else digest, mode)
        about = macimage.unpack(at / "image", at / "x")
        if about["kind"] != "disk image":
            return token, "no image", "", 0, ""
        ours = {}
        for d, folders, files in os.walk(at / "x"):
            for f in folders + files:
                p = os.path.join(d, f)
                s = os.lstat(p)
                rel = flat(p[len(str(at / "x")):])
                if stat.S_ISLNK(s.st_mode):
                    ours[rel] = ("l", hashlib.sha256(os.readlink(os.fsencode(p))).hexdigest()[:32])
                elif stat.S_ISDIR(s.st_mode):
                    ours[rel] = ("d", "")
                else:
                    ours[rel] = ("f", hashlib.file_digest(open(p, "rb"), "sha256").hexdigest()[:32])
        hidden = lambda p: p.split("/")[1] in macimage.HFS.SKIP | macimage.APFS.SKIP or "Private Data" in p.split("/")[1] or "Private Directory" in p.split("/")[1]
        missing, wrong, more = sorted(set(ours) - set(theirs)), sorted(p for p in ours if p in theirs and ours[p] != theirs[p][:2]), sorted(p for p in set(theirs) - set(ours) if not hidden(p))
        verdict = "same" if not (missing or wrong or more or trouble) else f"{len(missing)} missing, {len(wrong)} different, {len(more)} more, {len(trouble)} complaints"
        return token, verdict, "+".join(about["system"]) + " " + ",".join(about["packing"]), len(ours), " | ".join([*trouble[:3], *["missing " + p for p in missing[:2]], *["different " + p for p in wrong[:2]], *["more " + p for p in more[:2]]])[:400]
    except Exception as e:
        return token, "not judged", "", 0, f"{type(e).__name__} {e}"[:200]
    finally:
        subprocess.run(["chmod", "-R", "u+rwX", str(at)], capture_output=True)
        shutil.rmtree(at, ignore_errors=True)


def main(laydown, facts, out, n=None):
    kinds = collections.defaultdict(list)
    for p in sorted(Path(facts).glob("*.json")):
        f = json.loads(p.read_text())
        c = f["came_in"][0]
        if c["kind"] == "disk image":
            kinds["+".join(c["system"]) + ",".join(c["packing"])].append((laydown, f["token"], f["url"], 400))
    jobs, lists = [], sorted(kinds.values(), key=len)
    while any(lists):
        jobs += [l.pop(0) for l in lists if l]
    done = {l.split("\t")[0] for l in Path(out).read_text().splitlines()} if Path(out).exists() else set()
    with concurrent.futures.ProcessPoolExecutor(int(os.environ.get("JOBS", "4"))) as pool, open(out, "a") as f:
        for future in concurrent.futures.as_completed([pool.submit(one, j) for j in jobs[:int(n) if n else None] if j[1] not in done]):
            f.write("\t".join(map(str, future.result())) + "\n")
            f.flush()
    rows = [l.split("\t") for l in Path(out).read_text().splitlines()]
    print(f"{len(rows)} images: {sum(r[1] == 'same' for r in rows)} the same in both readers, {sum(int(r[3]) for r in rows)} files")
    for r in rows:
        if r[1] != "same":
            print(*r, sep="  ")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    main(*sys.argv[1:5])
