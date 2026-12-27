from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import triage


class Tests(unittest.TestCase):
    def test_union(self):
        a = {'one': ('FAIL', '2', 'usage: PROGRAM FILE'), 'two': ('ok', '0', '')}
        b = {'two': ('NONE', '', ''), 'three': ('FAIL', '2', 'assertion 2')}
        got = triage.report(a, b)
        self.assertEqual(got['pairs'], {'FAIL/absent': 1, 'ok/NONE': 1, 'absent/FAIL': 1})
        self.assertEqual(got['overlapping_hints']['arm64'], {'check arguments and fixtures': 1})
        self.assertFalse(got['overlapping_hints']['x86_64'])

    def test_reject_bad_input(self):
        with TemporaryDirectory() as d:
            p = Path(d) / 'data'
            line = 'abc-arm64\tok\t0\t1\tPASS\n'
            p.write_text(line)
            self.assertEqual(triage.read(p, 'arm64')['abc'][0], 'ok')
            with self.assertRaises(ValueError):
                triage.read(p, 'x86_64')
            for data in ['', line * 2, line.replace('ok', 'OK'), 'bad']:
                p.write_text(data)
                with self.assertRaises(ValueError):
                    triage.read(p, 'arm64')

    def test_ld1_baseline(self):
        folder = Path(__file__).resolve().parents[1] / 'unfinished/swiftui-with-authors/evidence'
        if not folder.exists():
            self.skipTest('historical evidence directory missing')
        result = triage.report(*(triage.read(folder / f'all-ld1{s}.tsv', arch)
                                 for s, arch in zip('ax', triage.ARCHES)))
        self.assertEqual(result['pairs'], {'ok/ok': 1767, 'FAIL/FAIL': 218, 'FAIL/ok': 8, 'ok/FAIL': 8})
        for counts in result['overlapping_hints'].values():
            self.assertEqual(counts['check arguments and fixtures'], 57)


class Comparison(unittest.TestCase):
    def test_lost_coverage_even_when_totals_match(self):
        from regressions import assess
        old = dict(a=('ok',), b=('ok',), c=('FAIL',), d=('FAIL',), e=('ok',))
        new = dict(a=('FAIL',), b=('NONE',), c=('ok',), e=('ok',), f=('ok',), g=('FAIL',))
        result = assess(old, new)
        self.assertTrue(result['needs_review'])
        self.assertEqual(result['counts'], {'held': 1, 'lost pass': 1, 'no result': 1,
                         'missing test': 1, 'recovered': 1, 'new pass': 1, 'new failure': 1})

    def test_two_recorded_builds(self):
        from regressions import assess
        root = Path(__file__).resolve().parents[1]
        a = root / 'mac-suite/evidence/guest-tests-2026-12-23/all-ca1all.tsv'
        b = root / 'unfinished/swiftui-with-authors/evidence/all-ld1a.tsv'
        if not a.exists() or not b.exists():
            self.skipTest('historical evidence missing')
        result = assess(triage.read(a, 'arm64'), triage.read(b, 'arm64'))
        self.assertFalse(result['needs_review'])
        self.assertEqual(result['counts'], {'held': 1773, 'still failing': 226, 'new pass': 2})
