"""Picture and sound of the numbered film together."""
import threading, time
import numpy as np
import checks as c


def measure(desk, area, seconds=6, fps=30):
    """In the flashing part of the film: film speed, dropped beats, and sound minus picture (positive: the sound is late).
    The recorder starts up to a few hundredths of a second late, so compare with the native control, not with zero."""
    box = {}

    def listen():
        try:
            box["sound"] = desk.record(seconds)
        except Exception as e:  # noqa: BLE001 - told below
            box["error"] = e
    job = threading.Thread(target=listen); job.start()
    seen, bad = [], []
    while job.is_alive():
        a, at = desk.picture(area)
        try:
            seen.append((at, find(a)["number"]))
        except c.Wrong as e:
            bad.append(str(e))
    job.join()
    if "error" in box:
        raise box["error"]
    if not seen:
        raise c.Wrong(f"no readable frame: {bad[0] if bad else 'none captured'}")
    play = c.playing(seen, fps)
    a, began = box["sound"]
    wave = np.exp(-2j * np.pi * 1000 * np.arange(len(a)) / 48000)
    envelope = np.abs(np.convolve(a * wave, np.ones(480) / 480, "same"))
    if envelope.max() < 0.005:
        raise c.Wrong(f"pictures play but the 1000 Hz pulses are silent (peak {envelope.max():.4f})")
    on = envelope > envelope.max() / 2
    starts = np.flatnonzero(on[1:] & ~on[:-1]) / 48000
    beats = [s for i, s in enumerate(starts) if i == 0 or s - starts[i - 1] > 0.4]
    if len(beats) < 3:
        raise c.Invalid(f"only {len(beats)} pulses recorded")
    zero = float(np.median([at - n / fps for at, n in seen]))  # when frame 0 would have been on screen
    offs = [((began + b - zero + 0.5) % 1) - 0.5 for b in beats]
    return {**play, "unreadable": len(bad), "pulses": len(beats), "sound minus picture ms": round(1000 * float(np.median(offs))),
            "range ms": [round(1000 * min(offs)), round(1000 * max(offs))], "beat s": round(float(np.median(np.diff(beats))), 3)}


def find(a):
    return c.read(a)
