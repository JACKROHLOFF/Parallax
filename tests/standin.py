"""Takes the place of an application with the explorer in it: the same answers, no macOS. What it does is in the file beside it."""

import json
import os
import sys
import time
from pathlib import Path

script = json.loads(Path(sys.argv[1] + ".json").read_text())
done = Path(os.environ["PARALLAX_DONE"]).read_text().split("\n")
broken = os.environ.get("PARALLAX_BREAK")


def say(**words):
    with open(os.environ["PARALLAX_ANSWERS"], "a") as file:
        file.write(json.dumps(words) + "\n")


if script.get("protected"):
    print("dyld: warning: could not load inserted library 'x' into hardened process", flush=True)
    time.sleep(60)
say(loaded="explorer")
if broken == "-[No such]":
    say(**{"not broken": "there is no such method"})
if script.get("never starts"):  # as if dyld had ended it
    print("dyld: Symbol not found: _foo", flush=True)
    os.abort()
say(ready="Test")
say(**{"starts with": ["window 'Main'"]})
for name, effects in script["functions"].items():
    if name in done:
        continue
    say(begin=name)
    if effects == "dies":
        say(fault=11)
        for frame in ("libobjc.A.dylib objc_msgSend", "AppKit -[NSThing go]", "test main"):
            say(frame=frame)
        os._exit(139)
    if effects == "hangs":
        say(stuck=name)
        time.sleep(60)
    if effects == "slow":
        time.sleep(60)
    say(did=name, effects=[] if broken and broken in effects else [effect for effect in effects if not effect.startswith("-[")])
say(finished=1)
time.sleep(60)
