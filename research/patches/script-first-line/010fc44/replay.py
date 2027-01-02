"""Replay two known patches through Parallax on Linux. No model or Darling installation required."""

import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
from parallax import mend

EMU = "darling/src/libsystem_kernel/emulation"
SOURCE = f"{EMU}/src/xnu_syscall/bsd/impl/process/execve.c"
TEST = "darling/tests/execve-script-interpreter-host.c"
RUN = "darling/tests/run-execve-script-interpreter-host.sh"
FILES = [TEST, RUN, SOURCE, f"{EMU}/include/linux_premigration/vchroot_expand.h"] + [
    f"{EMU}/src/linux_premigration/{name}" for name in
    ("name_equivalence.c", "name_equivalence.h", "unicode_decomposition.h", "vchroot_userspace.c")
]


class Host:
    def __init__(self, source):
        self.source = source

    def compile(self, quiet=False):
        return []  # The upstream script compiles afresh at every measurement.

    def compiled(self):
        return {str(self.source / "src" / SOURCE)}


class Scripts(mend.Measure):
    def some(self, names):
        result = subprocess.run(["bash", "src/" + RUN], cwd=self.lab.source, capture_output=True, text=True, timeout=60)
        lines = result.stdout.splitlines()
        count = sum(line.startswith("PASS:") for line in lines)
        failures = [line for line in lines if line.startswith("FAIL:")]
        if count + len(failures) != 38 or result.returncode != int(bool(failures)):
            raise RuntimeError(f"Host checks did not finish as expected\n{result.stdout}\n{result.stderr}")
        print(f"{count}/38", flush=True)
        return {TEST: ("fails" if failures else "ok", " | ".join(failures))}

    def all_tests(self):
        return {TEST: self.some([TEST])[TEST][0]}


def replay(xnu, root):
    for relative in FILES:
        target = root / "src" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(xnu / relative, target)
    mend.git(root, "init", "-q")
    mend.git(root, "apply", "--directory=src", "--include=src/darling/tests/*", str(HERE / "change.patch"))
    mend.git(root, "add", "src")
    mend.git(root, "-c", "user.name=Parallax", "-c", "user.email=parallax@localhost", "commit", "-qm", "Fixed tests for both candidates")
    # Only the production hunk changes. Require the actual failed assertion from
    # the previous result before offering the second patch.
    apply = "git apply --directory=src --include=src/" + SOURCE
    agent = f"""task=$(cat)
if printf '%s' "$task" | grep -q '^# Previous attempt'; then
    printf '%s' "$task" | grep -Fq 'FAIL: exit 42' || exit 3
    {apply} {shlex.quote(str(HERE / "change.patch"))}
else
    {apply} {shlex.quote(str(HERE.parent / "change.patch"))}
fi"""
    before = mend.State({TEST: "fails"}, {})
    results = list(mend.series(TEST, Scripts(Host(root)), before, agent, minutes=1, attempts=2))
    for one in results:
        print(one.outcome, one.detail)
    if [one.outcome for one in results] != ["still fails", "repaired"] or mend.git(root, "status", "--porcelain"):
        raise SystemExit("Unexpected verdicts or unrestored source")
    print("Both verdicts reproduced. Temporary source restored.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 replay.py /path/to/darling-xnu")
    with TemporaryDirectory() as folder:
        replay(Path(sys.argv[1]), Path(folder).resolve())
