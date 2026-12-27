"""trees.py: read a Mac app where it lies: a folder or a .zip without unpacking it, and everything else (disk images with HFS+ or APFS in every packing,
installer packages, archives) through ../corpus/macimage.py, laid out in a temporary folder that goes with the program.

    tree = trees.open_tree(path)     tree.files: {path: size}, tree.links: {path: target}, tree.read(path, start=0, size=None)

By hand: trees.py IMAGE [PATH]"""
import functools, os, sys, tempfile, zipfile
from pathlib import Path

sys.path.insert(1, str(Path(__file__).resolve().parent.parent / "corpus"))


class Unreadable(Exception):
    pass


class Folder:
    def __init__(self, path):
        self.root, self.files, self.links = Path(path), {}, {}
        for at, folders, names in os.walk(path):
            rel = os.path.relpath(at, path)
            for n in names + [f for f in folders if os.path.islink(os.path.join(at, f))]:
                p, key = os.path.join(at, n), n if rel == "." else f"{rel}/{n}"
                if os.path.islink(p):
                    self.links[key] = os.readlink(p)
                elif os.path.isfile(p):
                    self.files[key] = os.path.getsize(p)

    def read(self, path, start=0, size=None):
        with open(self.root / path, "rb") as f:
            f.seek(start)
            return f.read(-1 if size is None else size)


class Zip:
    def __init__(self, path):
        self.z, self.files, self.links = zipfile.ZipFile(path), {}, {}
        for i in self.z.infolist():
            if i.is_dir() or i.filename.startswith("__MACOSX/"):
                continue
            if i.external_attr >> 28 == 0xA:
                self.links[i.filename] = self.z.read(i).decode("utf-8", "replace")
            else:
                self.files[i.filename] = i.file_size

    @functools.lru_cache(2)
    def whole(self, path):
        return self.z.read(path)

    def read(self, path, start=0, size=None):
        if size is not None and start + size < 1 << 20:
            with self.z.open(path) as f:
                return f.read(start + size)[start:]
        return self.whole(path)[start:None if size is None else start + size]


def open_tree(path):
    if os.path.isdir(path):
        return Folder(path)
    with open(path, "rb") as f:
        if f.read(2) == b"PK":
            return Zip(path)
    import macimage
    at = tempfile.TemporaryDirectory(prefix="trees-")
    try:
        macimage.unpack(path, at.name)
    except Exception as e:  # damaged data comes out as many kinds of error
        at.cleanup()
        raise Unreadable(str(e) or type(e).__name__) from e
    tree = Folder(at.name)
    tree.laid = at  # the folder lives as long as the tree
    return tree


if __name__ == "__main__":
    tree = open_tree(sys.argv[1])
    if len(sys.argv) > 2:
        sys.stdout.buffer.write(tree.read(sys.argv[2]))
    else:
        for name in sorted(tree.files):
            print(tree.files[name], name)
