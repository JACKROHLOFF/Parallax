"""desktop.py for the lab's genuine macOS machine: the same few things as ../desktop.py (which has a hidden Linux desktop), on the machine's own screen, through hand.m. So farm_use.py runs in both."""
import json, os, subprocess, threading, time
from pathlib import Path
import numpy as np
OUT = Path(os.environ.get("RUN_FOLDER", "/private/tmp/run")); (OUT / "results").mkdir(parents=True, exist_ok=True)
W, H, HERE = 3456, 2234, Path(__file__).resolve().parent


class Desktop:
    def __init__(self, scale=2):
        self.scale, self.jobs, self.lock = scale, [], threading.Lock()
        self.hand = subprocess.Popen([str(HERE / "hand")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=(OUT / "hand.log").open("w"), text=True)

    def ask(self, command):
        with self.lock:
            self.hand.stdin.write(command + "\n"); self.hand.stdin.flush()
            return json.loads(self.hand.stdout.readline() or "null")

    def do(self, *steps):
        for s in steps: self.ask(s)

    def start(self, command, log, **options):
        with (OUT / log).open("w") as f: job = subprocess.Popen(command, stdout=f, stderr=f, start_new_session=True, **options)
        self.jobs.append(job); return job

    def clear(self):
        """Away with what the system asks over the app's window (may it send notices, may it look for devices): the program that asks is ended, which macOS takes for a no"""
        ask = {w["app"] for w in self.ask("windows")} & {"UserNotificationCenter", "CoreServicesUIAgent"}
        for name in ask: subprocess.run(["killall", name], capture_output=True)
        if ask: time.sleep(0.5)
        return sorted(ask)

    def windows(self, pids=None):
        """Of the app under test, if it is known (self.pids), else of all apps; the largest first"""
        pids = pids or getattr(self, "pids", None)
        return sorted(({**w, "area": tuple(round(v) for v in w["area"])} for w in self.ask("windows") if not pids or w["pid"] in pids()), key=lambda w: -w["area"][2] * w["area"][3])

    def picture(self, area=None, scale=1):
        x, y, w, h = area or (0, 0, W // self.scale, H // self.scale)
        x2, y2 = min(x + w, W // self.scale), min(y + h, H // self.scale); x, y = max(x, 0), max(y, 0); w, h = x2 - x, y2 - y
        if w < 1 or h < 1: raise ValueError("the window is off the screen")
        begin = time.monotonic()
        if self.ask(f"shot {OUT}/shot.raw {x} {y} {w} {h} {scale}") is not True: raise ValueError("no picture")
        return np.fromfile(OUT / "shot.raw", np.uint8).reshape(round(h * scale), round(w * scale), 3), begin

    def photo(self, name, scale=1): self.ask(f"png {OUT}/{name}.png 0 0 {W // self.scale} {H // self.scale} {scale}")

    def close(self): self.hand.stdin.close(); self.hand.wait(5)
