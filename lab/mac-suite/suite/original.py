"""The checkout's own checker, loaded without running it, so the self-test can show what it accepts."""
import importlib.util, os, sys, tempfile
from pathlib import Path
SOURCE = Path(os.environ.get("MACLAB_SOURCE", "/source")) / "desktop-config"
os.environ.setdefault("OURDESKTOP_DARLING_STATE", tempfile.mkdtemp(prefix="maclab-"))
sys.dont_write_bytecode = True


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, SOURCE / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lab = load("lab_run", "nixos/darling/lab/run.py")
tool = load("ourdesktop_darling", "nixos/darling/ourdesktop-darling.py")
