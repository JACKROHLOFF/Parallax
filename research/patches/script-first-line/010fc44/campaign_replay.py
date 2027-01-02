"""Run each host assertion as a campaign target. The two candidate edits are deterministic."""
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from replay import FILES, HERE, RUN, SOURCE, TEST, Host, mend
from parallax import campaign


class Checks(mend.Measure):
    def some(self, names):
        run = subprocess.run(["bash", "src/" + RUN], cwd=self.lab.source, text=True, capture_output=True, timeout=60)
        lines = [line for line in run.stdout.splitlines() if line.startswith(("PASS:", "FAIL:"))]
        if len(lines) != 38 or run.returncode != int(any(line.startswith("FAIL:") for line in lines)):
            raise RuntimeError(run.stderr + run.stdout)
        results = {name: ("ok" if line.startswith("PASS:") else "fails", line)
                   for name, line in zip(TARGETS, lines)}
        print(sum(status == "ok" for status, _ in results.values()), "/ 38", flush=True)
        return {name: results[name] for name in names}

    def all_tests(self):
        return {name: how for name, (how, _) in self.some(TARGETS).items()}

    def calls(self, group):
        return set()  # There is no macOS recording suite in the host runner.


TARGETS = [f"darling/tests/check-{i:02}.c" for i in range(1, 39)]


def run(xnu, folder):
    root, out = folder / "checkout", folder / "results"
    for name in FILES:
        dest = root / "src" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(xnu / name, dest)
    mend.git(root, "init", "-q")
    mend.git(root, "apply", "--directory=src", "--include=src/darling/tests/*", str(HERE / "change.patch"))
    for target in TARGETS:
        shutil.copyfile(root / "src" / TEST, root / "src" / target)
    mend.git(root, "add", "src")
    mend.git(root, "-c", "user.name=Parallax", "-c", "user.email=parallax@localhost", "commit", "-qm", "Host checks")
    # The second edit requires the first in the working tree. It replaces just
    # that production diff with the revised version. Tests never change.
    old, new = (shlex.quote(str(path / "change.patch")) for path in (HERE.parent, HERE))
    apply = "git apply --directory=src --include=src/" + SOURCE
    agent = f"""set -e
cat >/dev/null
if grep -Fq 'char shebang[512]' src/{SOURCE}; then
    {apply} -R {old}
    {apply} {new}
else
    {apply} {old}
fi"""
    measure = Checks(Host(root))
    for stage, expected in enumerate((34, 38)):
        log = campaign.run(measure, agent, out, budget=1, resume=bool(stage))
        passed = len(mend.State(**log["state"]).passing)
        if passed != expected or log["calls"] != stage + 1 or mend.git(root, "status", "--porcelain"):
            raise SystemExit(f"Unexpected stage {stage + 1}: {passed} passing, {log['history']}")
    if log["queue"] or log["initial_passes"] != 25:
        raise SystemExit("Unexpected queue or baseline")
    print("Two cumulative edits, 13 additional checks passing, source restored.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 campaign_replay.py /path/to/darling-xnu")
    with TemporaryDirectory() as folder:
        run(Path(sys.argv[1]), Path(folder).resolve())
