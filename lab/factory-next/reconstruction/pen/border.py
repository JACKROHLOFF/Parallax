#!/usr/bin/env python3
"""border.py APP.app NAME [FUNCTION]: runs one function of an app in the fast lab with the border recorder (lab/seam) and says where it parts from macOS's recording of the same app: whom macOS called back and Darling didn't, and which answers differ. Open recordings only."""
import json, lzma, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parents[2] / "seam"), str(HERE.parents[2] / "farm")]
import pen


def way_to(full, function):
    """The functions that were tried before one in a full run (LAB/farm/results/TAG/APP.json), and that one: so the app is in the same state again"""
    names = [f["name"] for f in full["use"]["explored"]["functions"]]; plain = lambda n: n.split(" [")[0] if " / " not in n else n; return names[:names.index(function) + 1] if function in names else names


def record(app, name, full=None, function=None, most=20, env=None):
    laid = pen.lay(Path(app).resolve(), pen.rides("seam")); only = way_to(full, function) if function else None
    road = [f["name"] for f in (((pen.reference(name) or {}).get("use") or {}).get("explored") or {}).get("functions", [])]
    return pen.explore(laid, road=road or None, only=only, env={"SEAM": "/private/var/tmp/witness/seam.txt", "SEAM_MOST": str(most), **(env or {})}, keep=["seam.txt"])


if __name__ == "__main__":
    full = json.loads(Path(os.environ["LAB"], "farm/results", os.environ.get("TAG", "bare-1"), sys.argv[2] + ".json").read_text())
    said, tree, logs, code = record(sys.argv[1], sys.argv[2], full, *sys.argv[3:4]); print(code, len(said["functions"]), said.get("end")); Path(os.environ.get("OUT", "/tmp/seam.txt")).write_text(said.get("kept", {}).get("seam.txt", ""))
