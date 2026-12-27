#!/usr/bin/env python3
"""take.py DOWNLOADS TO [APP...]: from downloaded apps only what describes their windows: nibs, compiled storyboards, English texts and Info.plist.
take.py classes TO makes only the lists of classes again. Nothing of an app is run, and its programs are not kept. TO/APP/NAME.app has the shape of the app, so that a bundle finds its files."""
import concurrent.futures, os, re, shutil, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "corpus"), str(HERE.parents[1] / "compat/shape")]
sys.dont_write_bytecode = True
import macimage, nibkeys  # noqa: E402

nibkeys.LONG = 400

WANTED = (".nib", ".strings", ".stringsdict", ".plist")


def classes(folder):
    """classes.txt: which class of the app stands in place of which standard one, as the window files say it. nibs.m makes an empty class for each, on both systems."""
    found = {}
    for p in sorted(folder.rglob("*.nib")):
        if not p.is_file():
            continue
        out = []
        try:
            nibkeys.nested(p.read_bytes(), out)
        except Exception as e:
            print(p.name, type(e).__name__, e, file=sys.stderr)
        for chain, here in out:
            kind, name = chain[0], here.get("NSClassName") or here.get("NSWindowClass") or ""
            if kind == "NSClassSwapper": found[name] = here.get("NSOriginalClassName", "NSObject")
            elif kind == "NSCustomView": found.setdefault(name, "NSView")
            elif kind == "NSCustomObject": found.setdefault(name, "NSObject")
            elif kind == "NSWindowTemplate": found.setdefault(name, "NSPanel" if name.endswith("Panel") else "NSWindow")
    text = "".join(f"{n}\t{o}\n" for n, o in sorted(found.items()) if re.fullmatch(r"\w[\w.]*", n) and n != o)
    (folder / "classes.txt").write_text(text)


def take(file, to):
    app = file.name.split(".")[0]
    if (to / app / "done").exists():
        return app, "there"
    with tempfile.TemporaryDirectory(dir=to) as t:
        try:
            macimage.unpack(file, Path(t) / "x")
        except Exception as e:
            return app, f"not read: {type(e).__name__}: {e}"[:150]
        found = [p for p in (Path(t) / "x").rglob("*.app") if (p / "Contents/Info.plist").is_file() and not p.is_symlink() and p.relative_to(t).parts.count("Contents") == 0]
        if not found:
            return app, "no app in it"
        bundle = max(found, key=lambda p: sum(1 for _ in p.rglob("*.nib")))
        n = 0
        for at, folders, names in os.walk(bundle):
            for name in names:
                p = Path(at, name); r = p.relative_to(bundle)
                lproj = next((x for x in r.parts if x.endswith(".lproj")), "Base.lproj")
                if p.is_symlink() or not name.endswith(WANTED) or lproj not in ("Base.lproj", "en.lproj", "English.lproj", "en-US.lproj", "en_US.lproj") or p.stat().st_size > 20 << 20:
                    continue
                q = to / app / bundle.name / r; q.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(p, q); n += name.endswith(".nib") or "nib" in str(r)
        (to / app).mkdir(exist_ok=True); classes(to / app); (to / app / "done").write_text(f"{n}\n")
        return app, f"{n} files of nibs"


def main():
    files, to, only = sorted(p for p in Path(sys.argv[1]).iterdir() if p.suffix != ".part"), Path(sys.argv[2]), sys.argv[3:]
    to.mkdir(parents=True, exist_ok=True); macimage.apple("adc", b"\x80a", 1)
    with concurrent.futures.ProcessPoolExecutor(int(os.environ.get("JOBS", "2"))) as pool:
        for app, said in pool.map(take, *zip(*((f, to) for f in files if not only or f.name.split(".")[0] in only))):
            print(app, said, flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["classes"]:
        [classes(p) for p in Path(sys.argv[2]).iterdir() if p.is_dir()]
    else:
        main() if len(sys.argv) > 2 else sys.exit(__doc__)
