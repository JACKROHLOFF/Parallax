"""film.py FOLDER: the numbered film, as H.264/AAC (with B-frames) and VP9/Opus. 120 s, 30 frames a second, 1280x720.
Frame N shows the number N. For 20 s the background flashes for 3 frames at every full second, with a 0.1 s 1000 Hz
pulse starting on the same frame. From 20 s on: a steady 440 Hz tone."""
import hashlib, json, subprocess, sys, wave
from pathlib import Path
import numpy as np
import checks as c
FPS, SECONDS, W, H, RATE, PULSES = 30, 120, 1280, 720, 48000, 20
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
t = np.arange(RATE * SECONDS) / RATE
a = np.where(t < PULSES, 0.3 * np.sin(2 * np.pi * 1000 * t) * (t % 1 < 0.1), 0.1 * np.sin(2 * np.pi * 440 * t))
with wave.open(str(out / "film.wav"), "wb") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(RATE); f.writeframes((a * 32767).astype("<i2").tobytes())
colour = ["-pix_fmt", "yuv420p", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
raw = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(out / "film.wav")]
jobs = [subprocess.Popen([*raw, *colour, *codec, "-shortest", str(out / name)], stdin=subprocess.PIPE) for name, codec in {
    "film.mp4": ["-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-bf", "2", "-g", "60", "-threads", "2", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart"],
    "film.webm": ["-c:v", "libvpx-vp9", "-deadline", "realtime", "-cpu-used", "8", "-b:v", "3M", "-g", "60", "-threads", "2", "-c:a", "libopus"]}.items()]
for n in range(FPS * SECONDS):
    flash = n < PULSES * FPS and n % FPS < 3
    data = c.draw(n, W, H, (230, 140, 40) if flash else (40, 60, 110)).tobytes()
    for j in jobs:
        j.stdin.write(data)
for j in jobs:
    j.stdin.close()
    if j.wait():
        sys.exit("ffmpeg failed")
(out / "film.json").write_text(json.dumps({f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.glob("film.[mw]*"))}, indent=1))
print((out / "film.json").read_text())
