#!/usr/bin/env python3
"""record_pack.py TAG: the recordings LAB_MAC/reference/TAG (after "reference.py run") into the repository: addresses, keys and account names are taken out of them first
(in place), then farm/reference/TAG.tar.xz (reference.py pack) and, for the border recordings, farm/reference/seam-TAG/APP.txt.xz. Ends with 1 if something personal is left."""
import collections, getpass, glob, lzma, os, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "seam")]
sys.dont_write_bytecode = True
L = Path(os.environ.get("LAB_MAC", Path.home() / "Aurora/darling-lab"))

MAIL = re.compile(r"[\w.+-]+@(?!2x|3x|0)[\w-]+(?:\.[\w-]+)+")
KEY = re.compile(r"\b(?:sk|pk|phc|ghp|gho|AIza|xox[bp])[-_][\w-]{16,}|\bAIza[\w-]{30,}|\beyJ[\w-]{20,}\.[\w.-]+|(?<=//)[0-9a-f]{32}(?=@)")
HOME = re.compile(r"/Users/(?!tester\b|lab\b|Shared\b|someone\b)[A-Za-z0-9._-]+")


def clean(text, taken):
    for rule, word in ((KEY, "KEY"), (MAIL, "MAIL"), (HOME, "/Users/someone")):
        text, n = rule.subn(word, text)
        taken[word] += n
    return text


def main(tag):
    import seam
    source, out, taken = L / "reference" / tag, HERE / "reference" / f"seam-{tag}", collections.Counter()
    for path in glob.glob(f"{source}/*.xz"):
        with lzma.open(path, "rt", errors="replace") as f:
            text = f.read()
        if (new := clean(text, taken)) != text:
            with lzma.open(path, "wt", preset=9) as f:
                f.write(new)
    subprocess.run([sys.executable, "-B", str(HERE / "reference.py"), "pack", tag], check=True)
    out.mkdir(parents=True, exist_ok=True)
    left, apps = collections.defaultdict(set), 0
    # what must not be there under any circumstances: who works at this computer
    mine = re.compile("|".join(map(re.escape, {getpass.getuser(), str(Path.home())})), re.I)
    for path in sorted(glob.glob(f"{source}/*.seam.txt.xz")):
        app = os.path.basename(path)[:-len(".seam.txt.xz")]
        with lzma.open(path, "rt", errors="replace") as f:
            text = clean(seam.small(f.read()), taken)
        if mine.search(text):
            left["the account's name or home folder"].add(app)
            continue
        (out / f"{app}.txt.xz").write_bytes(lzma.compress(text.encode(), preset=9 | lzma.PRESET_EXTREME))
        apps += 1
    print(f"{tag}: {apps} border recordings; taken out: " + (", ".join(f"{n} {word}" for word, n in taken.items() if n) or "nothing"))
    for what, some in left.items():
        print(f"LEFT OUT, {what} is in it: {', '.join(sorted(some))}")
    return bool(left)


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]) if len(sys.argv) == 2 else __doc__)
