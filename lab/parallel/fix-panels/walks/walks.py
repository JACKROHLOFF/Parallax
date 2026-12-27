#!/usr/bin/env python3
"""walks.py [APP] [-w] [-v]: plays all 73 recorded walks through macOS's spelling, substitutions, colour and font panels and its 192 About panels on Darling's own AppKit in ../../bare, and counts the steps that came the
same as on macOS. 20 seconds. The counting is that of ../../panels/native/replay.py (what -w and -v show, what isn't compared and why: there); only the program that is asked is another, and it is Darling's.
In env.sh's setting of ../../bare, after cc.py AppKit_obj Foundation_obj."""
import os, re, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; BARE = HERE.parents[1] / "bare"; WORK = os.environ["WORK"]
sys.path[:0] = [str(HERE.parents[1] / "panels/native"), str(HERE.parents[1] / "panels")]
o = f"{WORK}/t/walks-player.o"; Path(o).parent.mkdir(exist_ok=True)
text = (HERE / "player.m").read_text().replace('"../../panels/player.h"', f'"{HERE.parents[1]}/panels/player.h"')
# (a segment is pressed as with the mouse: ../correct_tests.py says why)
player = (HERE.parents[1] / "panels/player.h").read_text(); old = "{ [v setSelectedSegment: index]; [NSApp sendAction: [v action] to: [v target] from: v]; }"; assert old in player
look = "for (NSWindow *w in visibleWindows()) [w update];"; assert look in player; player = player.replace(look, "for (NSWindow *w in visibleWindows()) { [w update]; [w displayIfNeeded]; }")  # what a table shows is there once it was drawn
Path(f"{WORK}/t/walks-player.h").write_text(player.replace(old, "{ for (int i = 0; i < index; i++) [[v cell] makeNextSegmentKey]; [v performClick: nil]; for (int i = 0; i < index; i++) [[v cell] makePreviousSegmentKey]; }"))
Path(f"{WORK}/t/walks-player.m").write_text(text.replace(f"{HERE.parents[1]}/panels/player.h", f"{WORK}/t/walks-player.h"))
subprocess.run(["bash", str(BARE / "guest.sh"), f"{WORK}/t/walks-player.m", o], check=True)
program = subprocess.run([sys.executable, str(BARE / "world.py"), "/Users/bare/bin/walks-player", o], check=True, capture_output=True, text=True).stdout.strip()
sys.argv = ["replay.py", program, str(HERE.parents[2] / "farm/reference"), *sys.argv[1:]]
import replay


class Ask:  # replay.py starts its program on a screen of its own; this one brings its screen
    DEVNULL = subprocess.DEVNULL

    @staticmethod
    def run(command, **k):
        k["env"] = {**k["env"], **({"BARE_SDK": "15.0"} if "AGE old" in k["input"] else {})}
        k["input"] = re.sub(r"FONT OpenSymbol", "FONT " + os.environ.get("ODD_FONT", "OpenSymbol"), re.sub("FONT Carlito-Regular", "FONT " + os.environ.get("FONT", "Carlito-Regular"), k["input"]))
        if "capture_output" in k: k.setdefault("stderr", None); k.pop("stderr")
        return subprocess.run(["timeout", "-k", "2", "20", program], **k)


replay.subprocess = Ask
replay.main()
