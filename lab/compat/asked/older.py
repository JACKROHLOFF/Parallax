#!/usr/bin/env python3
"""older.py [NAME...]: which of macOS's answers depend on how old the program is that asks.

macOS looks at the SDK a program was built with and keeps old programs' old behaviour. Every question here
is built with the newest SDK, most apps are not. This asks each question four times: twice as it is (what
differs between those two is chance and doesn't count), and stamped as built with the SDKs of macOS 15 and 13.
Prints how many lines differ; with SAVE=1 writes NAME-sdk15.macos where any do. Run on a Mac. Programs that
show a window are left out, as in run-all.sh."""
import concurrent.futures
import contextlib
import os
import pathlib
import re
import signal
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
WINDOW = re.compile(r'makeKeyAndOrderFront|orderFront|activateIgnoringOtherApps|runModal|WindowGroup')
OLD = {'15': '15.0', '13': '13.0'}


def run(program):
    # its own group and a file instead of a pipe: a helper that a program leaves behind must not hold this up
    with tempfile.TemporaryFile() as out:
        one = subprocess.Popen([str(program)], stdout=out, stderr=subprocess.DEVNULL, start_new_session=True)
        try:
            one.wait(60)
        except subprocess.TimeoutExpired:
            pass
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(one.pid, signal.SIGKILL)
        one.wait()
        out.seek(0)
        return out.read().decode('utf-8', 'replace').splitlines()


def ask(name, work):
    source = HERE / (name + '.m')
    if not source.exists():
        source = HERE / (name + '.c')
    text = source.read_text(errors='replace')
    if WINDOW.search(text):
        return name, 'shows a window', {}
    flags = re.search(r'clang (.*)', text.split('\n#', 1)[0] + '\n')
    flags = re.sub(r'\s-o\s.*|\S+\.[mc]\b', '', flags.group(1)).split() if flags else ['-framework', 'Cocoa']
    program = work / name
    built = subprocess.run(['clang', '-w', *flags, str(source), '-o', str(program)], capture_output=True, text=True)
    if built.returncode:
        return name, "doesn't compile", {}
    new, again, found = run(program), run(program), {}
    chance = {i for i, (a, b) in enumerate(zip(new, again)) if a != b}
    if len(new) != len(again):
        return name, 'says something else each time', {}
    for key, version in OLD.items():
        old = work / f'{name}-{key}'
        subprocess.run(['xcrun', 'vtool', '-set-build-version', 'macos', '11.0', version, '-replace', '-output', str(old),
                        str(program)], capture_output=True)
        subprocess.run(['codesign', '-f', '-s', '-', str(old)], capture_output=True)
        said = run(old)
        found[key] = (sum(a != b for i, (a, b) in enumerate(zip(new, said)) if i not in chance) + abs(len(new) - len(said)), said)
    return name, len(new), found


def main():
    names = sys.argv[1:] or sorted({p.stem for p in HERE.glob('*.[mc]')})
    system = subprocess.run(['sw_vers', '-productVersion'], capture_output=True, text=True).stdout.strip()
    with tempfile.TemporaryDirectory() as folder, concurrent.futures.ThreadPoolExecutor(4) as pool:
        for name, lines, found in pool.map(lambda one: ask(one, pathlib.Path(folder)), names):
            if not found:
                print(f'{name}: {lines}')
                continue
            print(f'{name}: {lines} lines, ' + ', '.join(f'{found[k][0]} other for SDK {k}' for k in OLD), flush=True)
            if os.environ.get('SAVE') and found['15'][0]:
                said = '\n'.join(found['15'][1]).replace(os.path.expanduser('~'), '~')
                said = re.sub(r'(/private)?/var/folders/[^/]*/[^/]*', 'TMP', said)
                (HERE / f'{name}-sdk15.macos').write_text(f'# macOS {system}, arm64, stamped as built with the SDK of macOS 15\n{said}\n')


if __name__ == '__main__':
    main()
