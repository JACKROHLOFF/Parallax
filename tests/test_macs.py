"""The lines to a Mac, and what it says about itself. The agent is the real one (inside/agent.c), on a socket file instead of a machine's vsock."""

import hashlib
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from parallax import mac as command_line
from parallax import macs
from parallax.macs import Command, Here, NoAnswer, Socket, read_who

from . import standin_mac as standin


def who(**says) -> str:
    return "".join(f"{key}\t{value}\n" for key, value in says.items())


class Lines(unittest.TestCase):
    """Both ways to a Mac have to answer alike"""

    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory(prefix="parallax-")
        cls.addClassCleanup(cls.folder.cleanup)
        path = Path(cls.folder.name, "sock")
        job = subprocess.Popen([str(standin.agent()), "unix", str(path)])
        cls.addClassCleanup(lambda: (job.kill(), job.wait()))
        cls.lines = {"agent": Socket(path), "command": Command(["/bin/sh", "-c", "{script}"]), "without a place": Command(["/bin/sh", "-c"]), "here": Here()}
        macs.wait(cls.lines["agent"], 10)

    def each(self):
        for name, line in self.lines.items():
            with self.subTest(line=name):
                yield line

    def test_both_outputs_and_the_end(self):
        for line in self.each():
            said = line.run("echo out; echo err >&2; exit 3")
            self.assertEqual((said.code, said.out, said.err, said.late), (3, b"out\n", b"err\n", False))

    def test_an_end_without_a_line_end(self):
        for line in self.each():
            self.assertEqual(line.run("printf 'a\\nb'").out, b"a\nb")
            self.assertEqual(line.run("printf 'a\\n\\n'").out, b"a\n\n")
            self.assertEqual(line.run("true").out, b"")

    def test_a_signal(self):
        for line in self.each():
            self.assertEqual(line.run("sh -c 'kill -SEGV $$'").code, 139)
        self.assertEqual(self.lines["agent"].run("kill -SEGV $$").code, 139)

    def test_megabytes_there_and_back(self):
        given = os.urandom(5_000_000)
        for line in self.each():
            said = line.run("cat", given)
            self.assertEqual(hashlib.sha256(said.out).digest(), hashlib.sha256(given).digest())

    def test_a_script_that_reads_nothing(self):
        for line in self.each():
            self.assertEqual(line.run("echo done", bytes(5_000_000)).out, b"done\n")

    def test_input_that_nobody_wants_doesnt_get_into_the_next_question(self):
        """The thread that gives it once went on with the number of a line that was closed, and by then it was another file's"""
        for _ in range(40):
            for line in self.lines.values():
                self.assertEqual(line.run("echo done", bytes(400_000)).out, b"done\n")

    def test_too_long(self):
        for line in self.each():
            start = time.monotonic()
            said = line.run("echo begun; sleep 30", seconds=0.5)
            self.assertTrue(said.late)
            self.assertIn(b"begun", said.out)
            self.assertLess(time.monotonic() - start, 10)

    def test_heard_while_it_runs(self):
        for line in self.each():
            parts = []
            said = line.run("i=0; while [ $i -lt 300 ]; do echo line $i; i=$((i+1)); done; exit 4", hear=parts.append)
            self.assertEqual((said.code, b"".join(parts)), (4, b"".join(b"line %d\n" % n for n in range(300))))

    def test_nothing_is_left_running(self):
        mark = Path(self.folder.name, "left")
        said = self.lines["agent"].run(f"(trap '' HUP; sleep 1; touch {mark}) >/dev/null 2>&1 & echo gone")
        self.assertEqual(said.out, b"gone\n")
        time.sleep(1.3)
        self.assertFalse(mark.exists())

    def test_many_at_once(self):
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(16) as pool:
            said = list(pool.map(lambda n: self.lines["agent"].run(f"sleep 0.0{n % 10}; echo {n}").out, range(64)))
        self.assertEqual(said, [b"%d\n" % n for n in range(64)])

    def test_nobody_there(self):
        with self.assertRaises(NoAnswer):
            Socket(Path(self.folder.name, "none")).run("true")

    def test_a_line_that_fails_by_itself_is_no_answer(self):
        """ssh ends with 255 if it can't connect, and a script may end with 255, too: the two are never mixed up"""
        with self.assertRaisesRegex(NoAnswer, "no route"):
            Command(["/bin/sh", "-c", "echo no route >&2; exit 255", "{script}"]).run("true")
        self.assertEqual(self.lines["command"].run("exit 255").code, 255)

    def test_an_agent_that_goes_away(self):
        path = Path(self.folder.name, "going")
        job = subprocess.Popen([str(standin.agent()), "unix", str(path)])
        macs.wait(Socket(path), 10)
        with self.assertRaises(NoAnswer):
            Socket(path).run("kill -9 $PPID; sleep 5")
        job.kill()
        job.wait()


class Identity(unittest.TestCase):
    def test_native_and_virtual(self):
        native = read_who(who(**standin.NATIVE, home="/Users/jo", language="en-US"))
        self.assertEqual((native.kind, native.version, native.build, native.machine, native.desktop), ("native", "27.3.1", "26C91", "arm64", True))
        self.assertEqual(read_who(who(**standin.VIRTUAL)).kind, "virtual")
        self.assertNotIn("jo", str(native.told()))
        self.assertNotIn("jo", repr(native))

    def test_what_contradicts_itself_is_refused(self):
        with self.assertRaisesRegex(ValueError, "is this a virtual machine"):
            read_who(who(**{**standin.NATIVE, "guest": "1"}))
        with self.assertRaisesRegex(ValueError, "is this a virtual machine"):
            read_who(who(**{**standin.VIRTUAL, "guest": "0"}))

    def test_what_is_no_macos(self):
        self.assertEqual(read_who(who(**{**standin.NATIVE, "system": "Linux"})).kind, "simulated")
        self.assertEqual(read_who(who(**{**standin.NATIVE, "darling": "yes"})).kind, "darling")
        with self.assertRaises(NoAnswer):
            read_who(who(system="Darwin", machine="arm64"))

    def test_an_intel_shell_on_an_apple_processor(self):
        its = read_who(who(**{**standin.NATIVE, "machine": "x86_64", "translated": "1", "intel": "yes"}))
        self.assertEqual((its.machine, its.intel), ("arm64", True))

    def test_this_computer_is_none(self):
        if not macs.on_a_mac():
            self.assertEqual(macs.ask_who(Here()).kind, "simulated")


class Register(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="parallax-")
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        patch = mock.patch.object(macs, "HOME", self.folder / "m")
        patch.start()
        self.addCleanup(patch.stop)

    def add(self, name, kind, **says):
        its = standin.mac(self.folder, name, kind, **says)
        return macs.add(name, kind, its.how, its.words)

    def test_a_kind_is_asked_and_not_believed(self):
        _, its = self.add("a", "native", **standin.NATIVE)
        self.assertEqual(its.kind, "native")
        self.assertEqual(macs.get("a").kind, "native")
        with self.assertRaisesRegex(ValueError, "registered as native, but says that it is virtual"):
            self.add("b", "native", **standin.VIRTUAL)
        with self.assertRaisesRegex(ValueError, "registered as virtual, but says that it is native"):
            self.add("c", "virtual", **standin.NATIVE)
        with self.assertRaisesRegex(ValueError, "no macOS: simulated"):
            self.add("d", "virtual", system="Linux")
        self.assertEqual(list(macs.known()), ["a"])

    def test_a_machine_that_updated_itself(self):
        its = standin.mac(self.folder, "a", build="26D1")
        its.about = {"build": "26C91"}
        with self.assertRaisesRegex(ValueError, "was made with 26C91 and now is 26D1"), its.session():
            pass

    def test_started_and_thrown_away_by_somebody_elses_tool(self):
        its = standin.mac(self.folder, "a")
        its.begin, its.end = f"echo begin >> {self.folder}/log", f"echo end >> {self.folder}/log"
        with its.session() as session:
            place = session.place
            session.put({"a file": b"contents", "deep/er": b"more"}, place + "/x")
            self.assertEqual(session.run(f"cat '{place}/x/a file' {place}/x/deep/er").out, b"contentsmore")
        self.assertFalse(Path(place).exists())
        self.assertEqual((self.folder / "log").read_text(), "begin\nend\n")
        its.begin = "echo it broke; exit 1"
        with self.assertRaisesRegex(NoAnswer, "it broke"), its.session():
            pass

    def test_nobodys_name_gets_into_an_answer(self):
        its = macs.Session("a", Here(), read_who(who(**standin.NATIVE, home="/Users/jo.smith").replace("\tjo\n", "\tjo.smith\n")), "/tmp/parallax.abc")
        self.assertEqual(its.clean("/Users/jo.smith/x /private/tmp/parallax.abc/y /tmp/parallax.abc by jo.smith, not ajo.smithy"), "~/x <here>/y <here> by <user>, not ajo.smithy")

    def test_exec(self):
        """As lab/compat/calls/drive.py uses it: output as it comes, the code of the command"""
        self.add("a", "virtual")
        run = lambda *words: subprocess.run(["python3", "-m", "parallax", "mac", "exec", *words], capture_output=True, text=True, cwd=Path(command_line.__file__).parents[1], env={**os.environ, "PARALLAX_MACS": str(macs.HOME)})
        done = run("--ready", "a", "--", "sh", "-c", "pwd; echo \"$1\"; echo err >&2; kill -ABRT $$", "x", "two  words")
        self.assertEqual((done.returncode, done.stdout, done.stderr.splitlines()[0]), (134, "/\ntwo  words\n", "err"))  # some shells add a word about the signal
        done = run("a", "--ready", "--", "ls")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("exec [--ready]", done.stderr)


if __name__ == "__main__":
    unittest.main()
