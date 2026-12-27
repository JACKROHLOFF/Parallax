"""A private X server, so that only one application's windows are on it: which there are, and a picture of them.

Straight from libX11 and into a PNG by hand, because Parallax needs nothing but Python's standard library.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import os
import shutil
import struct
import subprocess
import zlib
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass

LEAST = 50  # pixels: smaller windows are helpers that nobody sees


@dataclass(frozen=True)
class Picture:
    """Red, green and blue of each pixel, row by row from the top."""

    width: int
    height: int
    rgb: bytes
    windows: tuple[tuple[int, int, int, int], ...] = ()  # left, top, width and height of each, in this picture

    def cut(self, left: int, top: int, width: int, height: int) -> "Picture":
        right, bottom = min(self.width, left + width), min(self.height, top + height)
        left, top = max(0, left), max(0, top)
        rows = (self.rgb[(y * self.width + left) * 3 : (y * self.width + right) * 3] for y in range(top, bottom))
        return Picture(max(0, right - left), max(0, bottom - top), b"".join(rows))

    def png(self) -> bytes:
        def chunk(kind: bytes, data: bytes) -> bytes:
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

        row = self.width * 3
        lines = b"".join(b"\0" + self.rgb[at : at + row] for at in range(0, row * self.height, row))
        return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", self.width, self.height, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(lines, 6)) + chunk(b"IEND", b"")

    def detail(self) -> int:
        """How much there is to see: a window full of text and buttons has more of it than an empty one."""
        return len(zlib.compress(self.rgb, 1))

    def drawn(self) -> float:
        """The share of the pixels that don't have the most common colour, in the window where it is largest: 0 for empty windows."""
        if self.windows:
            return max(self.cut(*window).drawn() for window in self.windows)
        some = Counter(zip(self.rgb[0::3], self.rgb[1::3], self.rgb[2::3]))
        return 1 - some.most_common(1)[0][1] / (self.width * self.height) if some else 0.0


class Display:
    """``missing`` says why windows can't be seen on this computer."""

    def __init__(self):
        self.process = self.name = None
        self.missing = " and ".join(name for name, there in (("Xvfb", shutil.which("Xvfb")), ("libX11", ctypes.util.find_library("X11"))) if not there)

    def __enter__(self) -> "Display":
        if not self.missing:
            reader, writer = os.pipe()
            command = ["Xvfb", "-displayfd", str(writer), "-screen", "0", "1280x800x24", "-nolisten", "tcp"]
            self.process = subprocess.Popen(command, pass_fds=[writer], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            os.close(writer)
            with os.fdopen(reader) as file:
                number = file.readline().strip()
            self.name = f":{number}" if number else None
        return self

    def __exit__(self, *_):
        if self.process:
            self.process.terminate()
            self.process.wait()

    @contextmanager
    def _open(self):
        """libX11 and a connection, or None twice."""
        display = None
        if self.name:
            x = ctypes.CDLL(ctypes.util.find_library("X11"))
            x.XOpenDisplay.restype = ctypes.c_void_p
            display = x.XOpenDisplay(self.name.encode())
        if not display:
            yield None, None
            return
        x.XSetErrorHandler(_IGNORE)
        x.XDefaultRootWindow.restype = ctypes.c_ulong
        try:
            yield x, ctypes.c_void_p(display)
        finally:
            x.XCloseDisplay(ctypes.c_void_p(display))

    def places(self) -> list[tuple[int, int, int, int]] | None:
        """Left, top, width and height of the visible windows, the lowest first, or None if they can't be seen."""
        with self._open() as (x, display):
            if not display:
                return None
            parent, children, count = ctypes.c_ulong(), ctypes.POINTER(ctypes.c_ulong)(), ctypes.c_uint()
            root = ctypes.c_ulong(x.XDefaultRootWindow(display))
            x.XQueryTree(display, root, ctypes.byref(parent), ctypes.byref(parent), ctypes.byref(children), ctypes.byref(count))
            out = []
            for i in range(count.value):
                about = _WindowAttributes()
                if x.XGetWindowAttributes(display, ctypes.c_ulong(children[i]), ctypes.byref(about)) and about.map_state == 2:
                    if about.width >= LEAST and about.height >= LEAST:
                        out.append((about.x, about.y, about.width, about.height))
            if children:
                x.XFree(children)
            return out

    def picture(self) -> Picture | None:
        """What the visible windows show, cut to the space that they take."""
        places = self.places()
        if not places:
            return None
        with self._open() as (x, display):
            if not display:
                return None
            screen = x.XDisplayWidth(display, 0), x.XDisplayHeight(display, 0)
            left, top = (max(0, min(place[i] for place in places)) for i in (0, 1))
            right, bottom = (min(screen[i], max(place[i] + place[i + 2] for place in places)) for i in (0, 1))
            if right <= left or bottom <= top:
                return None  # beside the screen
            x.XGetImage.restype = ctypes.POINTER(_Image)
            image = x.XGetImage(display, ctypes.c_ulong(x.XDefaultRootWindow(display)), left, top, right - left, bottom - top, ctypes.c_ulong(~0 & 0xFFFFFFFF), 2)
            if not image:
                return None
            try:
                about = image.contents
                if about.bits_per_pixel != 32 or about.byte_order != 0:
                    return None
                raw = ctypes.string_at(about.data, about.bytes_per_line * about.height)  # blue, green, red, nothing; 32 bits need no padding
                rgb = bytearray(about.width * about.height * 3)
                for channel in range(3):
                    rgb[channel::3] = raw[2 - channel :: 4]
                return Picture(about.width, about.height, bytes(rgb), tuple((x0 - left, y0 - top, *size) for x0, y0, *size in places))
            finally:
                x.XFree(ctypes.c_void_p(image.contents.data))
                x.XFree(image)


# A window may be gone before it is asked for its size.
_IGNORE = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)(lambda *_: 0)


class _Image(ctypes.Structure):
    """The first fields of XImage of Xlib.h"""

    _fields_ = [
        *((name, ctypes.c_int) for name in ("width", "height", "xoffset", "format")),
        ("data", ctypes.c_void_p),
        *((name, ctypes.c_int) for name in ("byte_order", "bitmap_unit", "bitmap_bit_order", "bitmap_pad", "depth", "bytes_per_line", "bits_per_pixel")),
    ]


class _WindowAttributes(ctypes.Structure):
    """XWindowAttributes of Xlib.h"""

    _fields_ = [
        *((name, ctypes.c_int) for name in ("x", "y", "width", "height", "border_width", "depth")),
        *((name, ctypes.c_void_p) for name in ("visual", "root")),
        *((name, ctypes.c_int) for name in ("class_", "bit_gravity", "win_gravity", "backing_store")),
        *((name, ctypes.c_ulong) for name in ("backing_planes", "backing_pixel")),
        ("save_under", ctypes.c_int),
        ("colormap", ctypes.c_ulong),
        *((name, ctypes.c_int) for name in ("map_installed", "map_state")),
        *((name, ctypes.c_long) for name in ("all_event_masks", "your_event_mask", "do_not_propagate_mask")),
        ("override_redirect", ctypes.c_int),
        ("screen", ctypes.c_void_p),
    ]
