"""Replay the eight separate installations and check startup warnings independently."""
from copy import deepcopy
from pathlib import Path
import unittest

from accept_single_parts import PARTS
from compare_configs import check_nominal, outcomes
from layout import digest, load, sha
import standalone

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT/'Docs/ResearchPortal'


class SingleComponents(unittest.TestCase):
    def test_receipts(self):
        proof = load(DOCS/'SingleComponents.json')
        media = load(DOCS/'ModularEvidence.json')['media']
        self.assertEqual(list(PARTS), ['designer', 'console', 'examples', 'course',
                                      'publications', 'control', 'compute', 'developer'])
        self.assertEqual(proof['parts'], {n: v.split() for n, v in PARTS.items()})
        self.assertEqual(set(proof['platforms']), {'linux', 'windows'})
        self.assertFalse(any(proof[k] for k in ('productionHttps', 'releaseAuthorized', 'cleanSystem')))
        for path, stamp in proof['sourceLf'].items():
            self.assertEqual(digest((ROOT/path).read_bytes().replace(b'\r\n', b'\n')), stamp)
        for os, row in proof['platforms'].items():
            expected = media[os]['0.0.0.18']
            for field in ('rawSha256', 'responsesSha256'):
                self.assertTrue(sha(row[field]))
            self.assertTrue(sha(row['pins']['loopbackClient']))
            self.assertNotEqual(row['pins']['loopbackClient'], row['pins']['setup'])
            self.assertEqual(row['pins']['layout'], expected['layout'])
            for k in ('setup', 'lite'):
                self.assertEqual(row['pins'][k], expected[k]['sha256'])
            self.assertEqual(row['requests'], 31)
            self.assertEqual(row['requests'], sum(len(v) for v in proof['parts'].values()))
            self.assertEqual(row['downloads'], {n: sum(row['payloadBytes'][k] for k in v)
                                                for n, v in proof['parts'].items()})
            self.assertEqual(sum(row['downloads'].values()), row['size'])
            self.assertEqual(row['size'], 758720366 if os == 'windows' else 1086366566)
            counts = ((435, 26, 1975, 57, 60, 85, 49, 525) if os == 'windows'
                      else (479, 39, 1975, 64, 67, 105, 69, 614))
            self.assertEqual(row['files'], dict(zip(PARTS, counts)))


class InstalledProjects(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = load(DOCS/'ProjectChecks.json')
        cls.warnings = cls.proof['initWarnings']

    def test_same_set_on_both_platforms(self):
        p = self.proof
        packages = load(DOCS/'ExampleSetEvidence.json')['media']
        self.assertEqual((p['projectCount'], p['components']), (340, 740))
        self.assertEqual((p['windowsFull'], p['linuxFull']), ('0.0.0.17', '0.0.0.18'))
        self.assertEqual(sum(p['countsBySize'].values()), 340)
        self.assertEqual(sum(int(k)*v for k, v in p['countsBySize'].items()), 740)
        self.assertTrue(sha(p['componentCountsSha256']))
        for key in ('calculation', 'gui', 'releaseAuthorized', 'numericalAcceptance'):
            self.assertIs(p[key], False)
        for key in ('errors', 'validatorWarnings', 'changedInputs'):
            self.assertEqual(p[key], 0)
        for os in ('windows', 'linux'):
            self.assertEqual(len(p['sources'][os]), 3)
            self.assertTrue(all(sha(x) for x in p['sources'][os].values()))
            self.assertTrue(sha(p['parts'][os]['console']))
            for part in ('examples', 'profiles'):
                self.assertEqual(p['parts'][os][part], packages[os]['Full']['parts'][part])

    def test_normalization(self):
        self.assertEqual(check_nominal(self.warnings), self.proof['nominalSha256'])
        expected = {f'Bin/Configs/StructTrainAutoPreset/Comparison/{i}/{v}/project.ini'
                    for i in ('22', '37', '45', '60', '61', '84', '90', 'mean') for v in ('B', 'C')}
        self.assertEqual(set(self.warnings), expected)
        records = [r for group in self.warnings.values() for r in group]
        self.assertEqual((len(records), sum(r['repeats'] for r in records)), (30, 60))
        self.assertTrue(all(r['maximum'] < r['reference'] for r in records))
        departures = [r['percent'] for r in records]
        self.assertEqual((min(departures), max(departures)), (-19.5889, -5.14337))

    def test_missed_or_changed_warning(self):
        for mutate in ('missing', 'changed', 'repeated', 'wrong-count'):
            warnings = deepcopy(self.warnings)
            group = next(iter(warnings.values()))
            if mutate == 'missing':
                group.pop()
            elif mutate == 'changed':
                group[0]['percent'] = -5.0
            elif mutate == 'wrong-count':
                group[0]['repeats'] = 1
            else:
                group.append(group[0])
            with self.subTest(mutate), self.assertRaises(ValueError):
                check_nominal(warnings)

    def test_reject_duplicate_and_unmatched_counts(self):
        names = [name for _, name, _, _ in load(ROOT/'Packaging/Inputs.json')['files']
                 if name.lower().endswith('/project.ini') and name.startswith('Bin/Configs/')]
        names.extend(standalone.MUSCLE_ROOT + p + '/Project.ini' for p in standalone.MUSCLE_NAMES)
        common = dict(exitCode=0, errors=0, warnings=0, modelExists='Yes', modelEmpty='No',
                      unchanged=True, changed=[], channels='1/1')
        a = [dict(common, project=n, timeout=False, exeUnchanged=True, valid=True, invalid=False,
                  added=[], components={'0': 1}) for n in names]
        b = [dict(common, project=n, newProjectFiles=[], diagnosticsConsistent=True, cliClean=True,
                  verdict='VALID', componentsCount=1, components='[0]=1') for n in reversed(names)]
        self.assertEqual(len(outcomes(a, b)), 340)
        with self.assertRaises(ValueError):
            outcomes(a + [a[0]], b)
        for diff in (dict(componentsCount=2), dict(exitCode=1), dict(newProjectFiles=['History.xml']),
                     dict(warnings=1), dict(modelEmpty='Yes')):
            with self.subTest(diff), self.assertRaises(ValueError):
                outcomes(a, [dict(b[0], **diff), *b[1:]])


if __name__ == '__main__':
    unittest.main()
