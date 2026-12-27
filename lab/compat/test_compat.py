from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

import collect
import compare
import probes


def line(key, arch):
    rows = '|'.join(f'v{i};{i}' for i in range(len(probes.CASES[key])))
    return f'MACLAB1/{arch}/{rows}|END'


def fixture(side):
    hashes = {k: collect.digest(probes.source(k).encode()) for k in probes.CASES}
    hashes.update({m + '--' + n: sha for n, (m, sha) in collect.REVIEWED.items()})
    runs = {}
    for arch in collect.ARCHES:
        runs[arch] = {}
        for k in hashes:
            value = line(k, arch) if k in probes.CASES else 'PASS'
            runs[arch][k] = dict(runs=[collect.observation(k, arch, 0, value, 0.1) for _ in range(2)])
    return dict(format=1, system='synthetic only', build='fixture', side=side, tests=hashes, runs=runs)


class Tests(unittest.TestCase):
    def setUp(self):
        self.a = fixture('macos')
        self.b = fixture('darling')

    def test_identical(self):
        self.assertEqual(compare.compare(self.a, self.b)['counts'],
                         {'matching case': 6656, 'test passed on both': 14})
        for key, cases in probes.CASES.items():
            self.assertEqual(len(set(cases)), len(cases))
            with self.assertRaises(ValueError):
                probes.source(key, -1)

    def test_difference_and_noise(self):
        for arch in collect.ARCHES:
            runs = self.b['runs'][arch]['zones']['runs']
            for r in runs:
                r['values'][7] = 'missing'
            runs[1]['values'][8] = 'unreliable'
        report = compare.compare(self.a, self.b)
        self.assertEqual(report['counts']['different case'], 2)
        self.assertEqual(report['counts']['unstable case'], 2)
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d) / 'cases'
            compare.save_examples(report, folder)
            self.assertEqual([p.name for p in folder.iterdir()], ['zones-7.m'])
            self.assertEqual((folder / 'zones-7.m').read_text(), probes.source('zones', 7))

    def test_bad_evidence(self):
        with self.assertRaises(ValueError):
            compare.compare(self.b, self.a)
        self.a['tests']['ranges'] = 'different'
        del self.a['tests']['pixels']
        del self.b['runs']['x86_64']
        self.b['runs']['arm64']['data']['runs'][0]['values'].pop()
        self.b['runs']['arm64']['zones']['runs'][1]['status'] = 'timeout'
        got = compare.compare(self.a, self.b)['counts']
        self.assertEqual(got['incomplete'], 12)
        self.assertEqual(got['missing source'], 2)
        self.assertEqual(got['source mismatch'], 2)

    def test_failures(self):
        key = 'foundation--calendar-add-unit'
        for side in [self.a, self.b]:
            side['runs']['arm64'][key]['runs'] = [
                collect.observation(key, 'arm64', 1, 'FAIL', 0.1) for _ in range(2)]
        self.assertEqual(compare.compare(self.a, self.b)['counts']['both failed'], 1)
        self.a['runs']['arm64'][key]['runs'][0]['status'] = 'ok'
        self.assertEqual(compare.compare(self.a, self.b)['counts']['unstable'], 1)

    def test_log_parser(self):
        output = ('noise\nok   data-arm64 (0, 0.1 s) ' + line('data', 'arm64') +
                  '\nFAIL example-arm64 (1, 0.5 s) FAIL\n     line 4\n')
        programs = {'data': Path('data.m'), 'a': Path('example.m')}
        parsed = collect.parse_guest(output, programs, 'arm64')
        self.assertEqual(parsed['data']['values'][-1], 'v511')
        self.assertEqual(parsed['a']['detail'], 'FAIL\nline 4')
        for broken in (output.replace('|END', ''), output.replace('MACLAB1/arm64', 'MACLAB1/x86_64'),
                       output + output, output.replace(';3|', ';1|')):
            self.assertEqual(collect.parse_guest(broken, programs, 'arm64')['data']['status'], 'invalid')

    def test_no_unknown_source(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            f = directory / 'foundation/tests/calendar-add-unit.m'
            f.parent.mkdir(parents=True)
            f.write_text('unreviewed')
            programs, errors = collect.prepare(directory, directory)
            self.assertEqual(set(programs), set(probes.CASES))
            self.assertEqual(len(errors), len(collect.REVIEWED))

    def test_mac_commands(self):
        cmds = []
        def call(cmd, **kwargs):
            cmds.append(cmd)
            return SimpleNamespace(returncode=0, stdout='PASS', stderr='')
        with patch('collect.subprocess.run', side_effect=call):
            programs = {'one': Path(collect.ARC + '.m'), 'two': Path('other.m')}
            with patch.object(Path, 'read_bytes', return_value=b''):
                results = collect.run_mac('arm64', programs, Path('fake'))
        self.assertEqual(len(cmds), 6)
        self.assertIn('-fobjc-arc', cmds[0])
        self.assertNotIn('-fobjc-arc', cmds[3])
        self.assertEqual(len(results['one']['runs']), 2)
