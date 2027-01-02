"""Making macOS machines and using copies of them, with a stand-in for Apple's framework and for macOS's own commands (standin_mac.py).
What is real here: every step and its order, the agent, what is written onto the disk, and what inside/prepare.sh decides."""

import json
import os
import plistlib
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from parallax import build, machines, macs, proving, recording
from parallax.macs import NoAnswer

from . import standin_mac as standin

quiet = lambda *_: None


class Images(unittest.TestCase):
    def test_which_one(self):
        self.assertEqual(machines.find("24G90").version, "15.6.1")
        self.assertEqual(machines.find("15.6").version, "15.6.1")
        self.assertEqual(machines.find("14.6.1").build, "23G93")
        for wanted in ("15.", "1", "12", "99"):
            with self.assertRaises(ValueError):
                machines.find(wanted)

    def test_the_list(self):
        for one in machines.images():
            self.assertRegex(one.sha256, r"^[0-9a-f]{64}$")
            self.assertTrue(one.url.startswith(machines.APPLE) and one.build in one.url, one)
            self.assertGreater(one.size, 10 << 30)
        self.assertGreater(machines.order("26.10"), machines.order("26.9.3"))

    def test_only_what_apple_offered(self):
        with tempfile.TemporaryDirectory() as folder:
            at = Path(folder, "file")
            at.write_bytes(b"an image")
            import hashlib
            good = machines.Image("27", "26A1", 8, hashlib.sha256(b"an image").hexdigest(), machines.APPLE + "x/a.ipsw")
            with mock.patch.object(machines.shutil, "disk_usage", return_value=mock.Mock(free=1 << 40)):
                Path(folder, "a.part").write_bytes(b"an image")  # came in full before, and wasn't checked yet
                self.assertEqual(machines.fetch(good, Path(folder), quiet).name, "a.ipsw")
                Path(folder, "b.part").write_bytes(b"an imago")
                with self.assertRaisesRegex(ValueError, "isn't what Apple offered"):
                    machines.fetch(machines.Image("27", "26A1", 8, good.sha256, machines.APPLE + "x/b.ipsw"), Path(folder), quiet)
                self.assertFalse(Path(folder, "b.part").exists())
            with self.assertRaisesRegex(ValueError, "only from Apple"):
                machines.fetch(machines.Image("27", "26A1", 8, good.sha256, "https://example.org/a.ipsw"), Path(folder), quiet)
            with mock.patch.object(machines.shutil, "disk_usage", return_value=mock.Mock(free=1 << 30)), self.assertRaisesRegex(ValueError, "are free"):
                machines.fetch(machines.Image("27", "26A1", 8, good.sha256, machines.APPLE + "x/c.ipsw"), Path(folder), quiet)


class Making(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="p-")
        self.addCleanup(folder.cleanup)
        self.shop = self.enterContext(standin.Workshop(Path(folder.name)))

    def make(self, name="macos", **settings):
        return machines.make(name, None, self.shop.image(), say=quiet, **settings)

    def test_from_nothing_to_an_answer(self):
        mac = self.make()
        self.assertEqual((mac.kind, mac.how, mac.spare, mac.about["version"], mac.about["build"], mac.about["intel"]), ("virtual", "made", True, "27.3.1", "26C91", False))
        gold = mac.folder / "gold"
        self.assertEqual(sorted(path.name for path in mac.folder.iterdir()), ["gold", "mac.json"])
        self.assertEqual(sorted(path.name for path in gold.iterdir()), sorted(machines.PARTS))
        self.assertFalse((gold / "disk.img").stat().st_mode & 0o222)
        self.assertEqual((self.shop.state / "disk/usr/local/parallax/prepared").read_text().strip(), machines.recipe())
        # four starts: the first one, one that sets up, the one that is ready; and then a copy, for a question
        self.assertEqual((self.shop.state / "boots").read_text(), "3")
        with macs.get("macos").session() as session:
            self.assertEqual((session.who.kind, session.who.version), ("virtual", "27.3.1"))
            copy = mac.folder / "run/disk.img"
            self.assertTrue(copy.stat().st_mode & 0o200)
            copy.write_text("changed")
            self.assertEqual(machines.running(), 1)
        self.assertEqual(machines.running(), 0)
        self.assertFalse((mac.folder / "run").exists())
        self.assertEqual((gold / "disk.img").read_text(), "disk.img")
        self.assertIn("throwaway=yes", self.shop.calls[-1])
        self.assertNotIn("network", "".join(self.shop.calls))

    def test_the_agent_on_the_disk(self):
        self.make()
        disk = self.shop.state / "disk"
        job = disk / "Library/LaunchDaemons/parallax.root.plist"
        self.assertEqual(plistlib.loads(job.read_bytes()), machines.JOB)
        self.assertEqual(job.stat().st_mode & 0o777, 0o644)
        self.assertFalse((disk / "private/etc/rtadvd.conf").exists())
        self.assertTrue((disk / "private/var/db/.AppleSetupDone").exists())
        self.assertEqual((disk / "usr/local/parallax/agent").read_bytes(), standin.agent().read_bytes())
        # Mounted the data volume of this disk and not the one of the Mac around it, and let go of the whole disk before it started again
        calls = self.shop.calls
        self.assertIn("disk9s5", next(call for call in calls if call.startswith("diskutil mount")))
        detached = calls.index("hdiutil detach /dev/disk8")
        self.assertTrue(any(call.startswith("run ") for call in calls[detached:]))
        self.assertFalse(any(call.startswith("run ") for call in calls[next(n for n, call in enumerate(calls) if call.startswith("hdiutil attach")):detached]))

    def test_the_same_file_keeps_its_owner(self):
        """macOS starts only what belongs to root. So the file is renamed and written into, and never a new one"""
        with tempfile.TemporaryDirectory() as folder:
            spare = Path(folder, "private/etc/afpovertcp.cfg")
            spare.parent.mkdir(parents=True)
            spare.write_text("x" * 5000)
            number = spare.stat().st_ino
            for _ in range(2):
                machines.plant(Path(folder), b"agent")
                job = Path(folder, "Library/LaunchDaemons/parallax.root.plist")
                self.assertEqual(job.stat().st_ino, number)
                self.assertEqual(plistlib.loads(job.read_bytes()), machines.JOB)
        with tempfile.TemporaryDirectory() as folder, self.assertRaisesRegex(ValueError, "lend its owner"):
            machines.plant(Path(folder), b"agent")

    def test_goes_on_where_it_stopped(self):
        with mock.patch.object(machines, "plant", side_effect=ValueError("the power failed")), self.assertRaisesRegex(ValueError, "power failed"):
            self.make()
        self.assertEqual(json.loads((macs.HOME / "macos/making/stage.json").read_text())["stage"], "started")
        self.assertEqual(macs.known(), {})
        self.assertEqual(machines.running(), 0)
        self.assertIn("hdiutil detach /dev/disk8", self.shop.calls)
        before = len(self.shop.calls)
        self.make()
        self.assertFalse(any(call.startswith("install") for call in self.shop.calls[before:]))
        self.assertEqual(list(macs.known()), ["macos"])

    def test_another_macos_was_begun_under_this_name(self):
        with mock.patch.object(machines, "plant", side_effect=ValueError("x")), self.assertRaises(ValueError):
            self.make()
        with self.assertRaisesRegex(ValueError, "beginning of another macOS"):
            machines.make("macos", machines.find("15"), say=quiet)

    def test_apple_says_no(self):
        self.shop.set(**{"install fails": "This device isn't eligible for the requested build"})
        with self.assertRaisesRegex(ValueError, "isn't eligible"):
            self.make()
        self.assertEqual(macs.known(), {})

    def test_the_image_isnt_what_it_was_called(self):
        wanted = machines.find("15")
        with self.assertRaisesRegex(ValueError, "the image holds 26C91, not 24G90"):
            machines.make("x", wanted, self.shop.image(), say=quiet)

    def test_sets_up_its_user_by_itself_only_where_both_can(self):
        self.make("a")
        self.shop.set(provisioning="yes")
        self.make("b")
        self.assertFalse(any("first=" in call for call in self.shop.calls if "/a/" in call))
        self.assertEqual(sum("first=parallax" in call for call in self.shop.calls if "/b/" in call), 1)
        self.assertNotIn("WORD", "".join(self.shop.calls))

    def test_rosetta_needs_a_network_once(self):
        mac = self.make(rosetta=True)
        self.assertTrue(mac.about["intel"])
        self.assertEqual(self.shop.calls.count("rosetta"), 1)
        with mac.session():
            pass
        self.assertNotIn("network=yes", self.shop.calls[-1])

    def test_two_at_a_time(self):
        some = [self.make(name) for name in "abc"]
        machines.up(some[0])
        machines.up(some[1])
        with self.assertRaisesRegex(ValueError, "Apple allows 2"):
            machines.up(some[2])
        with self.assertRaisesRegex(ValueError, "runs already"):
            machines.up(some[0])
        machines.down(some[0])
        machines.up(some[2])
        for one in some:
            machines.down(one)
        self.assertEqual(machines.running(), 0)

    def test_nobody_answers(self):
        mac = self.make()
        self.shop.set(silent=True)
        with self.assertRaisesRegex(NoAnswer, "nobody signed in answers"):
            machines.up(mac, seconds=1)
        self.assertEqual(machines.running(), 0)
        self.shop.set(silent=False, **{"run fails": "there is no such processor"})
        with self.assertRaisesRegex(ValueError, "no such processor"):
            machines.up(mac)

    def test_a_number_that_belongs_to_somebody_else_by_now(self):
        """After a restart of the computer, the number in the file is some other program's. That one is never ended"""
        other = subprocess.Popen(["sleep", "60"])
        self.addCleanup(lambda: (other.kill(), other.wait()))
        folder = macs.HOME / "old/run"
        folder.mkdir(parents=True)
        (folder / "pid").write_text(str(other.pid))
        machines.Running(folder).stop()
        self.assertIsNone(other.poll())

    def test_remove(self):
        mac = self.make()
        machines.up(mac)
        machines.remove("macos")
        self.assertFalse(mac.folder.exists())
        with self.assertRaisesRegex(ValueError, "no Mac is called"):
            machines.remove("macos")


    def prove(self, mac, window="a screen, a window", leaks=False):
        """What parallax mac prove says of it, with the programs played"""
        said = {"version": 'echo "$version $processor"', "window": f"echo '{window}'", "walled": "echo \"it couldn't write\""}

        def one(source, out, processor, extra):
            return standin.compiles(source, out, processor, []) or out.write_text(out.read_text() + said[source.stem] + "\n") and ""

        inside = self.shop.state / "commands"
        standin.program(inside / "route", "#!/bin/sh\nexit 1\n")
        standin.program(inside / "defaults", '#!/bin/sh\ncase "$3" in AppleLanguages) echo "(\\"en-US\\")";; *) echo en_US;; esac\n')
        standin.program(inside / "readlink", "#!/bin/sh\necho /var/db/timezone/zoneinfo/GMT\n")
        home = self.shop.folder / "home"
        walls = standin.program(self.shop.folder / "walls/sandbox-exec", '#!/bin/sh\nshift 2\nexec "$@"\n')
        real = machines.up

        def up(mac, *settings):  # each start has a home as the original had it
            if not leaks:
                shutil.rmtree(home, ignore_errors=True)
            home.mkdir(exist_ok=True)
            return real(mac, *settings)

        with mock.patch.dict(os.environ, {"HOME": str(home)}), mock.patch.object(machines, "up", up), \
                mock.patch.object(recording, "SURROUNDINGS", "env -i PATH=" + f"{walls.parent}:" + recording.SURROUNDINGS.split("PATH=", 1)[1]):
            return {what: (good, instead) for good, what, instead in proving.prove(mac, one, standin.how)}

    def test_prove(self):
        mac = self.make(rosetta=True)
        said = self.prove(mac)
        self.assertEqual([what for what, (good, _) in said.items() if not good], [], said)
        self.assertEqual(len(said), 13)
        said = self.prove(mac, window="a screen, no window", leaks=True)
        self.assertEqual([what for what, (good, _) in said.items() if not good], ["a program can open a window", "what one use leaves behind, the next one doesn't meet"])


class Settling(unittest.TestCase):
    def test_waits_while_the_disk_grows(self):
        sizes = iter([0, 1 << 18, 1 << 19, 1 << 19, 1 << 19, 1 << 19, 1 << 19, 1 << 19])
        now = [0.0]
        disk = mock.Mock()
        disk.stat.side_effect = lambda: mock.Mock(st_blocks=next(sizes, 1 << 19))
        with mock.patch.object(machines.time, "monotonic", lambda: now[0]), mock.patch.object(machines.time, "sleep", lambda s: now.__setitem__(0, now[0] + 10)):
            machines.settled(disk, 20, 1000)
            self.assertGreater(now[0], 55)
            with self.assertRaisesRegex(ValueError, "ended during"):
                machines.settled(disk, 20, 1000, alive=lambda: False)
            grows = iter(range(0, 1 << 40, 1 << 20))
            disk.stat.side_effect = lambda: mock.Mock(st_blocks=next(grows))
            with self.assertRaisesRegex(ValueError, "still busy"):
                machines.settled(disk, 20, 300)


@unittest.skipUnless(shutil.which("perl"), "needs perl")
class Preparing(unittest.TestCase):
    """inside/prepare.sh itself, with another root and with commands that write down what they were asked"""

    COMMANDS = {
        "sw_vers": 'case "$1" in -productVersion) echo 15.6.1;; *) echo 24G90;; esac',
        "id": '[ "$1" = -u ] && { echo 501; exit; }; [ -e $R/user ]',
        "sysadminctl": '[ -e $R/refuse ] || touch $R/user; mkdir -p $R/Users/parallax/Library/Preferences',
        "dscl": "echo NFSHomeDirectory: $R/Users/parallax",
        "defaults": 'echo "$*" >> $R/defaults; case "$1 $3" in "read autoLoginUser") [ -e $R/auto ] && echo parallax;; "write autoLoginUser") touch $R/auto;; esac; exit 0',
        "stat": "cat $R/console",
        "sudo": 'shift 2; exec env "$@"', "launchctl": 'shift 2; exec "$@"',
        "plutil": "exit 0", "chown": "exit 0", "softwareupdate": "exit 0", "mdutil": "exit 0", "tmutil": "exit 0", "pmset": "exit 0", "createhomedir": "exit 0", "sync": "exit 0",
    }

    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="p-")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for name, body in self.COMMANDS.items():
            standin.program(self.root / "bin" / name, f"#!/bin/sh\nR={self.root}\n{body}\n")
        for name in ("etc", "Library/Preferences", "Library/LaunchAgents", "var/db", "usr/local/parallax"):
            (self.root / name).mkdir(parents=True)
        (self.root / "usr/local/parallax/agent").touch()
        (self.root / "console").write_text("root\n")
        text = (build.INSIDE / "prepare.sh").read_text()
        # Every place that it writes to. One that is new has to be added here, or this would write to the computer that runs the test
        self.script, n = re.subn(r"(?<![\w.}$\"/])/(etc|Library|var/db|usr/local)(?=/)", lambda found: f"{self.root}/{found[1]}", text)
        self.assertGreater(n, 15)
        self.assertEqual(re.findall(r"(?:>>? ?|touch |ln -sf \S+ )(/(?!dev/null)\S*)", self.script.replace(str(self.root), "ROOT")), [])

    def run_it(self, word="lume"):
        done = subprocess.run(["sh", "-c", self.script, "prepare", "parallax"], input=word, capture_output=True, text=True, env={"PATH": f"{self.root}/bin:{os.environ['PATH']}"})
        return done

    def test_again_and_then_ready(self):
        first = self.run_it()
        self.assertEqual((first.returncode, first.stdout), (0, "again\n"), first.stderr)
        self.assertEqual(self.run_it().stdout, "again\n")  # nobody is signed in at the screen yet
        (self.root / "console").write_text("parallax\n")
        self.assertEqual(self.run_it().stdout, "ready\n")
        job = plistlib.loads((self.root / "Library/LaunchAgents/parallax.user.plist").read_bytes())
        self.assertEqual(job["ProgramArguments"][1:], ["vsock", "7312"])
        self.assertTrue(job["RunAtLoad"] and job["KeepAlive"])
        self.assertEqual(job["LimitLoadToSessionType"], "Aqua")
        self.assertIn("DidSeeSiriSetup -bool true", (self.root / "defaults").read_text())
        self.assertNotIn("lume", (self.root / "defaults").read_text())

    def test_the_form_of_the_password(self):
        self.run_it()
        at = self.root / "etc/kcpassword"
        self.assertEqual(at.read_bytes().hex(" "), "11 fc 3f 46 d2 bc dd ea a3 b9 1f 7d")
        self.assertEqual(at.stat().st_mode & 0o777, 0o600)
        row = bytes([125, 137, 82, 35, 210, 188, 221, 234, 163, 185, 31])
        for word in ("x" * 11, "x" * 12, "0123456789abcdef" * 3):
            at.unlink()
            self.run_it(word)
            plain = bytes(byte ^ row[n % 11] for n, byte in enumerate(at.read_bytes()))
            self.assertEqual(plain.rstrip(b"\0").decode(), word)
            self.assertEqual(len(plain) % 12, 0)
            self.assertGreater(len(plain), len(word))

    def test_says_what_went_wrong(self):
        (self.root / "refuse").touch()
        done = self.run_it()
        self.assertEqual((done.returncode, done.stdout), (1, ""))
        self.assertIn("no user could be made", done.stderr)
        self.assertEqual(self.run_it("").returncode, 2)


if __name__ == "__main__":
    unittest.main()
