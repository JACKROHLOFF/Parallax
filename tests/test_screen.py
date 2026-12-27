import struct
import unittest
import zlib

from parallax.screen import Display, Picture


def plain(width, height, colour=(9, 9, 9)):
    return bytes(colour) * (width * height)


class PictureTest(unittest.TestCase):
    def test_png(self):
        picture = Picture(2, 1, b"\x01\x02\x03\x04\x05\x06")
        png = picture.png()
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", png[16:24]), (2, 1))
        at = png.index(b"IDAT")
        size = struct.unpack(">I", png[at - 4 : at])[0]
        self.assertEqual(zlib.decompress(png[at + 4 : at + 4 + size]), b"\0" + picture.rgb)

    def test_an_empty_window_draws_nothing(self):
        self.assertEqual(Picture(20, 10, plain(20, 10)).drawn(), 0)

    def test_two_empty_windows_of_different_colours_are_still_empty(self):
        rows = (plain(10, 1) + plain(10, 1, (200, 0, 0))) * 10
        self.assertEqual(Picture(20, 10, rows).drawn(), 0.5)
        self.assertEqual(Picture(20, 10, rows, ((0, 0, 10, 10), (10, 0, 10, 10))).drawn(), 0)

    def test_cut_beyond_the_edge(self):
        cut = Picture(4, 4, plain(4, 4)).cut(-2, 3, 4, 9)
        self.assertEqual((cut.width, cut.height, len(cut.rgb)), (2, 1, 6))


@unittest.skipIf(Display().missing, "needs Xvfb and libX11")
class DisplayTest(unittest.TestCase):
    def test_nothing_on_it(self):
        with Display() as display:
            self.assertEqual(display.places(), [])
            self.assertIsNone(display.picture())

    def test_a_window_and_what_is_in_it(self):
        """A window of our own, straight from libX11: red on the left half, blue on the right."""
        import ctypes

        with Display() as display, display._open() as (x, at):
            x.XCreateSimpleWindow.restype = x.XDefaultGC.restype = ctypes.c_ulong
            x.XDefaultGC.restype = ctypes.c_void_p
            window = ctypes.c_ulong(x.XCreateSimpleWindow(at, ctypes.c_ulong(x.XDefaultRootWindow(at)), 30, 40, 200, 100, 0, ctypes.c_ulong(0), ctypes.c_ulong(0xFF0000)))
            x.XMapWindow(at, window)
            x.XSync(at, 0)
            self.assertEqual(display.places(), [(30, 40, 200, 100)])
            self.assertEqual(display.picture().drawn(), 0)
            pen = ctypes.c_void_p(x.XDefaultGC(at, 0))
            x.XSetForeground(at, pen, ctypes.c_ulong(0x0000FF))
            x.XFillRectangle(at, window, pen, 100, 0, 100, 100)
            x.XSync(at, 0)
            picture = display.picture()
        self.assertEqual((picture.width, picture.height), (200, 100))
        self.assertEqual((picture.rgb[:3], picture.rgb[-3:]), (b"\xff\0\0", b"\0\0\xff"))
        self.assertEqual(picture.drawn(), 0.5)


if __name__ == "__main__":
    unittest.main()
