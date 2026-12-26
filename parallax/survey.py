"""Which symbols do applications need that an installed compatibility layer doesn't offer?

Nothing is run. That makes the answer cheap and complete for what the loader must find, and silent about
everything else: a symbol that is there may still do the wrong thing.
"""

from __future__ import annotations

import collections
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from . import macho

LIBRARY_FOLDERS = ("usr/lib", "System/Library/Frameworks", "System/Library/PrivateFrameworks")


@dataclass
class System:
    """The libraries of an installation, by the path under which programs load them."""

    roots: list[Path]
    images: dict[str, macho.Image] = field(default_factory=dict)
    unreadable: list[str] = field(default_factory=list)
    _anywhere: dict[str, str] | None = None

    @classmethod
    def read(cls, roots: list[Path], arch: str) -> "System":
        """Each root is a folder that programs see as ``/``. With several, the first one that has a file wins.

        Darling itself is laid out in such layers: a user's prefix (``~/.darling``) over ``PREFIX/libexec/darling``.
        """
        system = cls([Path(root).resolve() for root in roots])
        files: dict[str, Path] = {}
        for root in system.roots:
            for file in (f for folder in LIBRARY_FOLDERS for f in (root / folder).rglob("*")):
                if not file.is_symlink() and file.is_file() and macho.is_macho(file):
                    files.setdefault("/" + str(file.relative_to(root)), file)
        if not files:
            raise FileNotFoundError(f"no libraries below {', '.join(map(str, roots))}: expected {', '.join(LIBRARY_FOLDERS)}")

        def load(file):
            try:
                return macho.read(file).get(arch)
            except macho.NotMachO:
                return None

        with ThreadPoolExecutor() as pool:
            for path, image in zip(files, pool.map(load, files.values())):
                if image is None:
                    system.unreadable.append(path)
                    continue
                system.images[path] = image
                if image.install_name:
                    system.images.setdefault(image.install_name, image)
        return system

    def library(self, name: str) -> macho.Image | None:
        """The library that a program gets for this path, through links such as ``Foo.framework/Foo``."""
        if name in self.images:
            return self.images[name]
        for root in self.roots:
            try:
                real = "/" + str((root / name.lstrip("/")).resolve(strict=False).relative_to(root))
            except (OSError, ValueError, RuntimeError):
                continue
            if real in self.images:
                return self.images[real]
        return None

    def offers(self, library: str, symbol: str) -> bool:
        """Does the library offer the symbol, itself or through what it re-exports?"""
        todo, seen = [library], set()
        while todo:
            name = todo.pop()
            image = self.library(name)
            if image is None or id(image) in seen:
                continue
            seen.add(id(image))
            if symbol in image.exports:
                return True
            todo.extend(image.reexports)
        return False

    def elsewhere(self, symbol: str) -> str | None:
        """Another library that has the symbol. The loader wouldn't look there."""
        if self._anywhere is None:
            self._anywhere = {}
            for path, image in self.images.items():
                for name in image.exports:
                    self._anywhere.setdefault(name, path)
        return self._anywhere.get(symbol)


@dataclass(frozen=True)
class Gap:
    """One thing that is missing for an application."""

    kind: str  # "library", "symbol", or "elsewhere": there, but in a library where the loader doesn't look
    name: str
    library: str
    weak: bool = False
    hint: str = ""


def binaries(app: Path) -> list[Path]:
    """All Mach-O files of an application, or the file itself."""
    app = Path(app)
    if app.is_file():
        return [app] if macho.is_macho(app) else []
    return sorted(f for f in app.rglob("*") if f.is_file() and not f.is_symlink() and macho.is_macho(f))


def gaps(app: Path, system: System, arch: str) -> set[Gap]:
    """What the system lacks for the application. What the application brings along is its own affair."""
    found: set[Gap] = set()
    for file in binaries(app):
        try:
            image = macho.read(file).get(arch)
        except macho.NotMachO:
            continue
        if image is None:
            continue
        absent = set()
        for library in image.libraries:
            if library.startswith("/") and system.library(library) is None:
                absent.add(library)
                found.add(Gap("library", library, library, library in image.optional))
        for wanted in image.imports:
            library = wanted.library
            if library is None or not library.startswith("/") or library in absent or system.offers(library, wanted.name):
                continue
            other = system.elsewhere(wanted.name)
            found.add(Gap("elsewhere" if other else "symbol", wanted.name, library, wanted.weak, other or ""))
    return found


def rank(per_app: dict[str, set[Gap]]) -> list[tuple[Gap, list[str]]]:
    """All gaps with the applications that share them, the most shared first. Weak ones come after all others."""
    users: dict[Gap, list[str]] = collections.defaultdict(list)
    for app, some in sorted(per_app.items()):
        for gap in some:
            users[gap].append(app)
    return sorted(users.items(), key=lambda item: (item[0].weak, -len(item[1]), item[0].library, item[0].name))
