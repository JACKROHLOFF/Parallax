"""A hidden desktop inside the sandbox, with strict captures: sway on the real graphics chip, a private sound server and
lab-input, the checkout's own mouse and keyboard. Refuses to start outside the sandbox."""
import json, os, re, signal, subprocess, sys, threading, time
from pathlib import Path
import checks as c
OUT = Path("/run-folder")
W, H, RATE = 3456, 2234, 48000


def save(a, name):
    """An array as a PNG, for evidence."""
    h, w = a.shape[:2]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-i", "-", str(OUT / f"{name}.png")], input=a.tobytes(), capture_output=True)


def until(what, check, seconds, every=0.2):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if value := check():
            return value
        time.sleep(every)
    raise c.Invalid(what)


class Desktop:
    """MACLAB_DESKTOP=ourdesktop: the installed our Linux desktop's own desktop, with its own settings, fills the hidden one, and the programs run in that."""
    def __init__(self, scale=2, sound=True):
        if os.environ.get("MACLAB_SANDBOX") != "1" or os.environ.get("WAYLAND_DISPLAY"):
            raise c.Invalid("not in the sandbox")
        self.scale, self.jobs, self.sound, self.ourdesktop = scale, [], sound, os.environ.get("MACLAB_DESKTOP") == "ourdesktop"
        (OUT / "sway.conf").write_text(f"""output HEADLESS-1 resolution {W}x{H}@60Hz scale {1 if self.ourdesktop else scale}
output * bg #dfe8ef solid_color
default_border none
focus_on_window_activation focus
for_window [app_id=".*"] {"fullscreen" if self.ourdesktop else "floating"} enable
xwayland disable
exec echo "$WAYLAND_DISPLAY" > /run-folder/display
""")
        (OUT / "display").unlink(missing_ok=True)
        os.environ["SWAYSOCK"] = os.environ["XDG_RUNTIME_DIR"] + "/sway.sock"
        self.start(["sway", "-d", "-c", str(OUT / "sway.conf")], "sway.log", env={**os.environ, "WLR_BACKENDS": "headless", "WLR_LIBINPUT_NO_DEVICES": "1"})
        os.environ["WAYLAND_DISPLAY"] = until("the hidden desktop didn't start", lambda: (OUT / "display").exists() and (OUT / "display").read_text().strip(), 20)
        self.renderer = (re.findall(r"GL renderer: (.*)", (OUT / "sway.log").read_text()) or ["unknown"])[0]
        self.input = None
        if tool := os.environ.get("MACLAB_INPUT"):
            self.input = self.start([tool], "input.log", stdin=subprocess.PIPE, text=True)
            self.do(f"size {W // scale} {H // scale}")
        if self.ourdesktop:
            self.start_ourdesktop()
        if sound:
            self.start(["pulseaudio", "-n", "--daemonize=no", "--exit-idle-time=-1", "--use-pid-file=no", "-L", "module-native-protocol-unix",
                        "-L", f"module-null-sink sink_name=lab rate={RATE}"], "pulse.log")
            until("the private sound server didn't start", lambda: subprocess.run(["pactl", "info"], capture_output=True).returncode == 0, 10)

    def start_ourdesktop(self):
        config = Path("/etc/xdg/hypr/hyprland.lua").read_text()
        (OUT / "hyprland.lua").write_text("".join(l for l in config.splitlines(True) if 'desktop_desktop .. " session"' not in l))  # no user services in here
        (OUT / "ourdesktop.json").write_text(json.dumps({"motion": {"enabled": False}, "display": {"external": {"WAYLAND-1": {"scale": self.scale}}}}))
        runtime = Path(os.environ["XDG_RUNTIME_DIR"])
        os.environ |= {"DESKTOP_SETTINGS": str(OUT / "ourdesktop.json"), "PATH": os.environ["PATH"] + ":/run/current-system/sw/bin", "XDG_DATA_DIRS": "/run/current-system/sw/share",
                       "HYPRLAND_NO_SD_NOTIFY": "1", "HYPRLAND_NO_SD_VARS": "1", "HYPRLAND_NO_RT": "1"}
        before = set(runtime.glob("wayland-*"))
        self.start(["Hyprland", "-c", str(OUT / "hyprland.lua")], "hyprland.log")
        new = lambda: [p.name for p in set(runtime.glob("wayland-*")) - before if p.suffix != ".lock"]
        os.environ["WAYLAND_DISPLAY"] = until("our Linux desktop's desktop didn't start", lambda: new() and list(runtime.glob("hypr/*/.socket.sock")) and new()[0], 30)
        os.environ["HYPRLAND_INSTANCE_SIGNATURE"] = next(runtime.glob("hypr/*/.socket.sock")).parent.name
        until("our Linux desktop's desktop has no screen", lambda: json.loads(self.hypr("monitors") or "[]"), 20)

    def hypr(self, *words):
        return subprocess.run(["hyprctl", "-j", *words], capture_output=True, text=True).stdout

    def start(self, command, log, **options):
        with (OUT / log).open("w") as f:
            job = subprocess.Popen(command, stdout=f, stderr=f, start_new_session=True, **options)
        self.jobs.append(job)
        return job

    def do(self, *steps):
        for s in steps:
            self.input.stdin.write(s + "\n")
        self.input.stdin.flush()

    def msg(self, *words):
        return subprocess.run(["swaymsg", *words], capture_output=True, text=True).stdout

    def windows(self):
        if self.ourdesktop:
            return sorted(({"app": w["class"], "pid": w["pid"], "title": w["title"], "id": w["address"], "area": (*w["at"], *w["size"])} for w in json.loads(self.hypr("clients") or "[]") if w["mapped"]),
                          key=lambda w: -w["area"][2] * w["area"][3])
        found, todo = [], [json.loads(self.msg("-t", "get_tree") or "{}")]
        while todo:
            n = todo.pop()
            todo += n.get("nodes", []) + n.get("floating_nodes", [])
            if n.get("pid"):
                r = n["rect"]
                found.append({"app": n.get("app_id"), "pid": n["pid"], "title": n.get("name"), "id": n["id"], "area": (r["x"], r["y"], r["width"], r["height"])})
        return sorted(found, key=lambda w: -w["area"][2] * w["area"][3])

    def picture(self, area=None, scale=1):
        """A checked capture of an area, in desktop units, with the time it was taken."""
        x, y, w, h = area or (0, 0, W // self.scale, H // self.scale)
        x2, y2 = min(x + w, W // self.scale), min(y + h, H // self.scale)
        x, y = max(x, 0), max(y, 0)
        w, h = x2 - x, y2 - y
        if w < 1 or h < 1:
            raise c.Invalid("the window is off the screen")
        begin = time.monotonic()
        got = subprocess.run(["grim", "-t", "ppm", "-s", str(scale), "-g", f"{x},{y} {w}x{h}", "-"], capture_output=True, timeout=20)
        return c.frame(got.stdout, got.returncode, (w * scale, h * scale)), begin

    def photo(self, name, scale=1):
        subprocess.run(["grim", "-s", str(scale), str(OUT / f"{name}.png")], capture_output=True, timeout=20)

    def record(self, seconds):
        """What plays on the private speaker: (samples, when the first one was asked for)."""
        begin = time.monotonic()
        job = subprocess.Popen(["parec", "-d", "lab.monitor", "--format=s16le", f"--rate={RATE}", "--channels=1", "--latency-msec=20"], stdout=subprocess.PIPE)
        data, need = b"", int(RATE * 2 * seconds)
        end = begin + seconds + 5
        while len(data) < need and time.monotonic() < end:
            data += os.read(job.stdout.fileno(), 65536)
        job.terminate(); job.wait()
        return c.sound(data[:need], 0, RATE, seconds), begin

    def close(self):
        for job in reversed(self.jobs):
            job.terminate()


class Case:
    """Collects one case's steps. States: PASS, FAIL, BLOCKED, INVALID. A step that raises ends up with its reason."""
    def __init__(self, name, desktop=None):
        self.name, self.desktop, self.steps, self.facts, self.began = name, desktop, [], {}, time.time()

    def step(self, name, run, needs=()):
        for n in needs:
            if not any(s["step"] == n and s["state"] == "PASS" for s in self.steps):
                self.steps.append({"step": name, "state": "NOT RUN", "why": f"needs: {n}"}); self.save()
                print(f"  {'NOT RUN':8}{self.name}: {name} (needs: {n})", flush=True)
                return None
        begin, value, state, why = time.monotonic(), None, "PASS", ""
        try:
            value = run()
        except c.Wrong as e:
            state, why = "FAIL", str(e)
        except c.Invalid as e:
            state, why = "INVALID", str(e)
        except Exception as e:  # noqa: BLE001 - a broken harness step is never a pass
            state, why = "INVALID", f"{type(e).__name__}: {e}"
        self.steps.append({"step": name, "state": state, "why": why, "seconds": round(time.monotonic() - begin, 2), "evidence": value if state == "PASS" else None})
        print(f"  {state:8}{self.name}: {name}" + (f" ({why})" if why else f" {json.dumps(value, default=str)[:170]}" if value is not None else ""), flush=True)
        if self.desktop and state != "PASS":
            self.desktop.photo(f"{self.name}-{len(self.steps)}")
        self.save()
        return value

    @property
    def state(self):
        states = [s["state"] for s in self.steps]
        return next((s for s in ("INVALID", "FAIL", "BLOCKED", "NOT RUN") if s in states), "PASS") if states else "NOT RUN"

    def save(self):
        good = [s["step"] for s in self.steps if s["state"] == "PASS"]
        (OUT / f"case-{self.name}.json").write_text(json.dumps({"id": self.name, "state": self.state, "began": self.began, "seconds": round(time.time() - self.began, 1),
            "last good step": good[-1] if good else None, "facts": self.facts, "steps": self.steps}, indent=1, default=str))
