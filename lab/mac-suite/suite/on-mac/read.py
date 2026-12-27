"""read.py for the lab's genuine macOS machine: the words come from macOS's own Vision (hand.m) in place of Tesseract; everything else is ../read.py's."""
import importlib.util, subprocess, json, os
from pathlib import Path
import numpy as np
here = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("read_there", here.parent / "read.py"); _m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m)
plain, near, see, share, within = _m.plain, _m.near, _m.see, _m.share, _m.within
_hand = None


def words(picture, sure=25):
    global _hand
    a = np.asarray(picture)[..., :3].astype(np.uint8)
    if a.shape[0] < 8 or a.shape[1] < 8: return []
    if not _hand or _hand.poll() is not None: _hand = subprocess.Popen([str(here / "hand")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    file = f"/private/tmp/words-{os.getpid()}.raw"; a.tofile(file); _hand.stdin.write(f"words {file} {a.shape[1]} {a.shape[0]}\n"); _hand.stdin.flush()
    return json.loads(_hand.stdout.readline())
