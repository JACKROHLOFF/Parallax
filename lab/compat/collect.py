"""Collect two observations per case. No cross-platform judgments here."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import urllib.request

from probes import CASES, decode, source
from triage import ARCHES

ROOT = Path(__file__).resolve().parent
REVS = {"foundation":"a3a4c390fb1176530f99451ecc749112d3408860","cocotron":"1600562f1da84218069342f010fcd710177ee540"}
REVIEWED = {
    'nsstring-transforms-date-now': ('foundation',
        '68a91d00f43099e107fc88c33471226df9b440e502bcde6105651ffc251113c5'),
    'nsundomanager-registration': ('foundation',
        '30ffb50517a9409119840c80c1a5f03588b09a4ffe1d745b8bdb65d622ca0cb5'),
    'nscalendar-date-with-era': ('foundation',
        'a22e57e6790a785491cb6ddd968ef9f451f318b1974020c044da43e38575b504'),
    'calendar-add-unit': ('foundation',
        '727f99ed9c9254be3f706cdc2582923d8afe6e649ef26c55daa18ad08ef77881'),
    'nstimezone-coding': ('foundation',
        'c9dd2834ea669996185e8ddd9db339ee704424c7ed1e9868698cbbadb0f26cc3'),
    'nsimage-capinsets-drawing': ('cocotron',
        'd49b3b754ad3b5463822adee81fe4d6889c1d99e4d61a0223dc990d113566810'),
    'runloop-perform-block': ('foundation',
        'f4c181441eac420c6b80e7580825e38330dc13e07bb032d5065421e5c6406647'),
}
ARC = 'nsstring-transforms-date-now'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prepare(directory, external=None):
    programs, errors = {}, {}
    for family in CASES:
        p = directory / (family + '.m')
        p.write_bytes(source(family).encode())
        programs[family] = p
    for name, (module, expected) in REVIEWED.items():
        file = name + '.m'
        rel = f'{module}/tests/{file}'
        url = f'https://raw.githubusercontent.com/darlinghq/darling-{module}/{REVS[module]}/tests/{file}'
        key = module + '--' + name
        try:
            if external is not None:
                data = (external / rel).read_bytes()
            else:
                with urllib.request.urlopen(url, timeout=12) as result:
                    data = result.read(100000)
            if digest(data) != expected:
                raise ValueError('source differs from reviewed test')
            p = directory / file
            p.write_bytes(data)
            programs[key] = p
        except (OSError, ValueError) as e:
            errors[key] = str(e)
    return programs, errors


def observation(name, arch, code, output, seconds):
    result = dict(code=str(code), seconds=seconds)
    if code == 'no end':
        result['status'] = 'timeout'
    elif code != 0:
        result.update(status='failed', detail=output[-1200:])
    elif name in CASES:
        try:
            result.update(status='ok', values=decode(output.splitlines()[-1], arch, name))
        except (ValueError, IndexError) as e:
            result.update(status='invalid', detail=str(e))
    else:
        result.update(status='ok', detail=output[-500:])
    return result


def run_mac(arch, programs, folder):
    import time
    records = {}
    for name, p in programs.items():
        binary = folder / (p.stem + '-' + arch)
        flags = ['-fobjc-arc'] if p.stem == ARC else []
        cmd = ['xcrun', 'clang', '-arch', arch, '-mmacosx-version-min=11.0', '-O1',
               '-fblocks', *flags, str(p), '-framework', 'Foundation', '-framework',
               'CoreFoundation', '-framework', 'CoreGraphics']
        if b'<AppKit/' in p.read_bytes():
            cmd.extend(['-framework', 'AppKit'])
        try:
            built = subprocess.run([*cmd, '-o', binary], capture_output=True, text=True,
                                   errors='replace', timeout=45)
        except subprocess.TimeoutExpired:
            records[name] = dict(error='compile timeout')
            continue
        if built.returncode:
            records[name] = dict(error='compile failed', detail=built.stderr[-1400:])
            continue
        runs = []
        for _ in range(2):
            start = time.monotonic()
            try:
                r = subprocess.run([binary], capture_output=True, timeout=22, text=True, errors='replace')
                code, output = r.returncode, r.stderr + '\n' + r.stdout
            except subprocess.TimeoutExpired:
                code, output = 'no end', ''
            except OSError as e:
                records[name] = dict(error='launch failed', detail=str(e))
                break
            runs.append(observation(name, arch, code, output.strip(), round(time.monotonic() - start, 4)))
        else:
            records[name] = dict(runs=runs)
    return records


def parse_guest(text, programs, arch):
    keys = {p.stem + '-' + arch: n for n, p in programs.items()}
    results = {}
    last = None
    for line in text.splitlines():
        m = re.fullmatch(r'(ok  |FAIL) (\S+) \((no end|-?\d+), ([0-9.]+) s\)(.*)', line)
        if m:
            last = keys.get(m[2])
            if last is None:
                continue
            code = m[3] if m[3] == 'no end' else int(m[3])
            if last in results or (code == 0) != (m[1] == 'ok  '):
                results[last] = dict(status='invalid', detail='duplicate or inconsistent result')
            else:
                results[last] = observation(last, arch, code, m[5].strip(), float(m[4]))
        elif last and line.startswith('     ') and results[last]['status'] == 'failed':
            results[last]['detail'] = (results[last]['detail'] + '\n' + line.strip())[-1200:]
    return results


def run_guest(arch, programs, lab):
    # Build once in a capped user scope. Only debug.sh can start a guest.
    suite = lab / 'suite'
    if (suite / 'guest_build.sh').read_bytes() != (ROOT.parent / 'mac-suite/suite/guest_build.sh').read_bytes():
        raise ValueError('sync the lab guest_build.sh with this checkout first')
    records, ready = {}, {}
    with tempfile.TemporaryDirectory(dir=lab / 'probes', prefix='compat-') as tmp:
        for name, src in programs.items():
            out = Path(tmp) / (src.stem + '-' + arch)
            cmd = ['systemd-run', '--user', '--quiet', '--scope', '-p', 'MemoryMax=3G',
                   '-p', 'MemorySwapMax=256M', 'timeout', '90', suite / 'guest_build.sh',
                   arch, out, '11.0', src]
            built = subprocess.run(cmd, capture_output=True, text=True, errors='replace')
            if built.returncode or not out.is_file():
                out.unlink(missing_ok=True)
                out.with_name(out.name + '.o').unlink(missing_ok=True)
                records[name] = dict(error='compile failed', detail=built.stderr[-1400:])
            else:
                ready[name] = src
                records[name] = dict(runs=[])
        if ready:
            for _ in range(2):
                env = os.environ.copy()
                env.pop('MACLAB_RUN', None)
                env.update(MACLAB_MEMORY='3G', MACLAB_PASS='TEST_LIMIT TEST_LINES SCREEN_SCALE',
                           SCREEN_SCALE='2', TEST_LIMIT='22', TEST_LINES='10',
                           LINES_SHOWN='2000', WIDTH_SHOWN='200000', LIMIT='360')
                r = subprocess.run([suite / 'debug.sh', 'mactest_run.sh', '/probes/' + Path(tmp).name],
                                   cwd=lab, env=env, capture_output=True, text=True, errors='replace')
                observed = parse_guest(r.stdout, ready, arch) if r.returncode == 0 else {}
                for name in ready:
                    records[name]['runs'].append(observed.get(name, dict(status='absent')))
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('side', choices=['macos', 'darling'])
    parser.add_argument('output', type=Path)
    parser.add_argument('--external', type=Path, help='offline Mac input directory containing module/tests files')
    parser.add_argument('--build-id', help='label for the exact package and parts tested')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('use a new output path')
    mac = args.side == 'macos'
    if mac and sys.platform != 'darwin':
        parser.error('macos collection requires a genuine Mac')
    if not mac:
        if (sys.platform != 'linux' or not args.build_id or args.build_id.startswith('replace-with-')
                or not os.environ.get('LAB') or not os.environ.get('BUILD')):
            parser.error('source env.sh in the Linux lab and supply --build-id')
        lab = Path(os.environ['LAB']).resolve()
        args.external = lab / 'src/darling-work/src/external'
    meta = dict(format=1, side=args.side, started=datetime.now(timezone.utc).isoformat(),
                host=platform.machine(), system=platform.release(), tests={}, revisions=REVS,
                commit=os.environ.get('GITHUB_SHA', ''), runs={})
    if mac:
        meta['system'] = subprocess.check_output(['sw_vers'], text=True).strip()
        meta['compiler'] = subprocess.check_output(['xcrun', 'clang', '--version'], text=True).splitlines()[0]
    else:
        meta.update(build=args.build_id, package=Path(os.environ['BUILD']).name,
                    parts=Path(os.environ.get('MACLAB_PARTS') or 'none').name,
                    recipe=digest((lab / 'suite/guest_build.sh').read_bytes()))
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        programs, errors = prepare(folder, args.external)
        meta['unavailable'] = errors
        meta['tests'] = {name: digest(p.read_bytes()) for name, p in programs.items()}
        for arch in ARCHES:
            print(f'{args.side} {arch}: {len(programs)} programs, two runs each', flush=True)
            records = run_mac(arch, programs, folder) if mac else run_guest(arch, programs, lab)
            meta['runs'][arch] = records
            temp_file = args.output.with_suffix(args.output.suffix + '.tmp')
            with temp_file.open('x') as f:
                json.dump(meta, f, sort_keys=True)
            temp_file.replace(args.output)
    if errors or any('error' in r or any(x['status'] != 'ok' for x in r.get('runs', []))
                     for group in meta['runs'].values() for r in group.values()):
        print('Incomplete or failing observations. Inspect the JSON before drawing conclusions.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
