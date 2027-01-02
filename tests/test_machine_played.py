"""inside/machine.m itself, running: on Darling's Foundation in an ordinary Linux process (the fast lab), with a played Virtualization framework and the real agent.
It shows that the program does what it should with a framework that behaves as documented. It doesn't show that Apple's does. Needs: parallax fast setup"""

import os
import signal
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from parallax import build, fast, machines, macs

from . import standin_mac as standin

HERE = Path(__file__).resolve().parent
try:
    LAB = fast.Lab()
except ValueError:
    LAB = None


@unittest.skipUnless(LAB and LAB.ready, "the fast lab isn't set up here")
class Machine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory(prefix="p-")
        cls.addClassCleanup(folder.cleanup)
        cls.top = Path(folder.name)
        source = cls.top / "machine.m"
        source.write_bytes((build.INSIDE / "machine.m").read_bytes())
        real = (build.INSIDE / "virtualization.h").read_text()
        text = (HERE / "virtualization_played.h").read_text().replace("@DECLARATIONS@", real[real.index("// ---- Virtualization ----"):])
        (cls.top / "virtualization.h").write_text(text)
        cls.program = cls.top / "program"
        standin.program(cls.program, f'#!/bin/sh\nexec bash {fast.HERE}/run.sh {source} "$@"\n')
        cls.env = {**LAB.env, "LIMIT": "60", "LIBS": "base"}

    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="p-")
        self.addCleanup(folder.cleanup)
        self.played = Path(folder.name)
        self.folder = self.played / "m/x/run"
        self.folder.mkdir(parents=True)
        self.env = {**self.env, "PLAYED": str(self.played)}

    def ask(self, *words, plan=""):
        done = subprocess.run([str(self.program), *map(str, words)], capture_output=True, text=True, env={**os.environ, **self.env, "PLAN": plan}, timeout=60)
        return machines.answers(done.stdout), done

    def asked(self):
        at = self.played / "calls"
        return at.read_text().splitlines() if at.exists() else []

    def test_check_and_image(self):
        said, done = self.ask("check")
        self.assertEqual(said, {"supported": "yes", "cpus": "14", "memory": "24576", "provisioning": "yes", "done": ""}, done.stderr)
        (self.played / "i.ipsw").touch()
        self.assertEqual(self.ask("image", self.played / "i.ipsw")[0], {"version": "15.6.1", "build": "24G90", "cpus": "2", "memory": "4096", "done": ""})
        said, done = self.ask("image", self.played / "none")
        self.assertEqual(done.returncode, 1)
        self.assertIn("failed to load", said["failed"])
        self.assertIn("can't run this macOS", self.ask("image", self.played / "i.ipsw", plan="old mac")[0]["failed"])
        self.assertEqual(self.ask("nonsense")[1].returncode, 1)

    def test_install(self):
        (self.played / "i.ipsw").touch()
        said, done = self.ask("install", self.folder, self.played / "i.ipsw", "disk=60", "cpus=6", "memory=8", plan="slowly")
        self.assertEqual((said["build"], said["progress"], "done" in said, done.returncode), ("24G90", "42", True, 0), done.stdout + done.stderr)
        self.assertEqual(sorted(path.name for path in self.folder.iterdir()), sorted(machines.PARTS))
        self.assertEqual((self.folder / "disk.img").stat().st_size, 60 << 30)
        self.assertLess((self.folder / "disk.img").stat().st_blocks, 100)
        self.assertEqual([(self.folder / name).read_text() for name in ("model", "identity", "auxiliary")], ["a model", "its identity", "auxiliary"])
        self.assertIn("cpus 6", self.asked())
        self.assertIn("memory 8", self.asked())
        said, done = self.ask("install", self.folder, self.played / "i.ipsw", plan="unsigned")
        self.assertIn("isn't signed", said["failed"])
        said, done = self.ask("install", self.folder, self.played / "i.ipsw", plan="invalid")
        self.assertIn("Invalid virtual machine configuration. | Really.", said["failed"])

    def machine(self):
        for name, text in (("model", "a model"), ("identity", "its identity"), ("auxiliary", ""), ("disk.img", "")):
            (self.folder / name).write_text(text)
        return machines.Running(self.folder)

    def agents(self):
        for port in (7311, 7312):
            job = subprocess.Popen([str(standin.agent()), "unix", str(self.played / f"agent-{port}")])
            self.addCleanup(lambda job=job: (job.kill(), job.wait()))

    def start(self, *settings, word="", plan=""):
        """With machines.py's own way of starting and stopping it. The process that is held is the one of the lab's script, which hands signals on"""
        here = self.machine()
        runner = standin.program(self.top / "held", f'#!/usr/bin/env python3\nimport os, signal, subprocess, sys\njob = subprocess.Popen([{str(self.program)!r}, *sys.argv[1:]])\nsignal.signal(signal.SIGTERM, lambda *_: job.send_signal(signal.SIGTERM))\nsys.exit(job.wait())\n')
        self.enterContext(mock.patch.object(machines, "tool", lambda: runner))
        self.enterContext(mock.patch.object(macs, "HOME", self.played / "m"))
        self.enterContext(mock.patch.dict(os.environ, {**self.env, "PLAN": plan}))
        self.addCleanup(here.stop)
        here.start(*settings, word=word)
        return here

    def test_running_and_questions(self):
        here = self.start("cpus=4", "memory=6", "throwaway=yes")
        with self.assertRaises(macs.NoAnswer):  # running, but macOS isn't there yet
            here.root.run("true", seconds=5)
        self.agents()
        macs.wait(here.root, 10)
        macs.wait(here.user, 10)
        self.assertEqual(here.root.run("echo out; echo err >&2; exit 7").__dict__, {"code": 7, "out": b"out\n", "err": b"err\n", "late": False})
        given = os.urandom(3_000_000)
        self.assertEqual(here.user.run("cat", given).out, given)
        self.assertEqual(here.user.run("echo done", given).out, b"done\n")
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(12) as pool:
            self.assertEqual(list(pool.map(lambda n: here.user.run(f"echo {n}").out, range(60))), [b"%d\n" % n for n in range(60)])
        end = time.monotonic() + 10  # none is kept: a machine answers tens of thousands of questions
        while (made := self.asked().count("connection made")) != self.asked().count("connection gone") and time.monotonic() < end:
            time.sleep(0.05)
        self.assertEqual((made >= 63, self.asked().count("connection gone")), (True, made))
        self.assertEqual((self.folder / "root.sock").stat().st_mode & 0o777, 0o600)
        self.assertIn("disk disk.img readOnly=0 caching=2 sync=3", self.asked())
        self.assertFalse(any(call.startswith(("network", "first")) for call in self.asked()))
        here.stop()
        self.assertIn("stop", self.asked())
        self.assertIn("done", machines.answers(here.log))
        self.assertIsNone(here.pid)

    def test_it_shuts_down_by_itself(self):
        here = self.start("network=yes", "first=parallax", word="a word")
        self.assertIn("first parallax a word 1", self.asked())
        self.assertIn("network VZNATNetworkDeviceAttachment", self.asked())
        self.assertIn("disk disk.img readOnly=0 caching=2 sync=2", self.asked())
        self.assertNotIn("a word", here.log)
        (self.played / "power").write_text("off")
        self.assertTrue(here.gone(10))
        self.assertIn("done", machines.answers(here.log))

    def test_it_breaks(self):
        here = self.start()
        (self.played / "power").write_text("broken")
        self.assertTrue(here.gone(10))
        self.assertIn("stopped unexpectedly", machines.answers(here.log)["failed"])

    def test_it_doesnt_start(self):
        with self.assertRaisesRegex(ValueError, "Internal Virtualization error"):
            self.start(plan="won't start")
        (self.folder / "model").write_text("something else")
        self.assertIn("no machine in this folder", self.ask("run", self.folder)[0]["failed"])


if __name__ == "__main__":
    unittest.main()
