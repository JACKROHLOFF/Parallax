"""Exercise the packaging script on disposable trees. No Darling or Mac required."""
from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from zoneinfo import ZoneInfo

SCRIPT = Path(__file__).resolve().parents[2] / 'nixos/darling/install-zoneinfo.sh'
DATABASE = Path(os.environ.get('TZDIR', '/usr/share/zoneinfo'))
OLD_TARGET = '/Volumes/SystemRoot/usr/share/zoneinfo'


class ZoneLayout(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.guest = Path(folder.name) / 'guest'
        self.dest = self.guest / 'usr/share/zoneinfo'
        self.dest.parent.mkdir(parents=True)

    def install(self, source=DATABASE):
        return subprocess.run(['bash', SCRIPT, self.guest, source], capture_output=True, text=True)

    def test_replace_only_known_link(self):
        self.dest.symlink_to('/unexpected')
        self.assertNotEqual(self.install().returncode, 0)
        self.assertEqual(os.readlink(self.dest), '/unexpected')
        self.dest.unlink()
        self.dest.symlink_to(OLD_TARGET)
        self.assertNotEqual(self.install(self.guest / 'empty').returncode, 0)
        self.assertEqual(os.readlink(self.dest), OLD_TARGET)

    @unittest.skipUnless((DATABASE / 'Europe/Prague').is_file(), 'set TZDIR to a zoneinfo tree')
    def test_materialized_zones(self):
        self.dest.symlink_to(OLD_TARGET)
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(self.dest.is_symlink())
        # Prague epochs and expected offsets from Darling tests/src/zoneinfo_link.c.
        for name, epoch, seconds in [('Europe/Prague', 1625140800, 7200),
                                     ('Europe/Prague', 1610712000, 3600),
                                     ('Europe/Berlin', 1626350400, 7200),
                                     ('America/New_York', 1699163999, -14400),
                                     ('America/New_York', 1699164000, -18000)]:
            path = self.dest / name
            self.assertIn(self.dest, path.resolve().parents)
            with path.open('rb') as f:
                zone = ZoneInfo.from_file(f)
            dt = datetime.fromtimestamp(epoch, timezone.utc).astimezone(zone)
            self.assertEqual(dt.utcoffset().total_seconds(), seconds)
        # A complete existing directory is left alone.
        self.assertEqual(self.install(self.guest / 'missing').returncode, 0)
