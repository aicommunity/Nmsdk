"""The active project set is distinct from the original release inventory."""
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import unittest

import check_examples as check
import component_media
import layout
import standalone
from example_trial_inputs import TRIAL_EXAMPLES

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT/'Docs/ResearchPortal'
# Independent pin for the current inventory, including the two muscle projects.
CURRENT_CONTENT = '4ca71e7805aaf14cea59342046fd347c0908c047ea2010017bd1d398794be3a7'


class ExampleSet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = layout.load(ROOT/'Packaging/Inputs.json')
        assets = cls.inputs['files']
        cls.base = {n: dict(size=s, sha256=h, executable=False, part='examples')
                    for _, n, s, h in assets if n.startswith('Bin/Configs/')}
        cls.current = deepcopy(cls.base)
        standalone.attach_muscles({}, cls.current, ROOT)
        # Only the historical fixtures use the old byte identities. Missing paths
        # must fail here rather than being added from the archived inventory.
        cls.files = deepcopy(cls.current)
        for name, (size, stamp, _) in TRIAL_EXAMPLES.items():
            cls.files[name].update(size=size, sha256=stamp)
        cls.shared = deepcopy(cls.files)
        for name in component_media.PROFILE_NAMES:
            cls.shared[name]['part'] = 'profiles'

    def test_current_examples(self):
        entries = {name: [row['size'], row['sha256']] for name, row in self.current.items()}
        self.assertEqual(len(entries), 1974)
        self.assertEqual(layout.digest(layout.document(entries)), CURRENT_CONTENT)
        policy = ROOT/'Scripts/Distribution/public_inputs.json'
        public = layout.load(policy)['assets']
        self.assertEqual(layout.digest(policy.read_bytes().replace(b'\r\n', b'\n')), self.inputs['profileSha256'])
        self.assertEqual(len(TRIAL_EXAMPLES), 6)
        for name in TRIAL_EXAMPLES:
            with self.subTest(path=name):
                lf = layout.safe_file(ROOT, name).read_bytes().replace(b'\r\n', b'\n')
                self.assertEqual(layout.digest(lf), self.inputs['pins'][name])
                self.assertEqual(layout.digest(lf), public[name])
                # The checkout may use different line endings than the approved media.
                self.assertIn(entries[name], [[len(raw), layout.digest(raw)]
                                              for raw in (lf, lf.replace(b'\n', b'\r\n'))])

    def test_six_media(self):
        result = layout.load(DOCS/'ExampleSetEvidence.json')
        desktop = layout.load(DOCS/'StandaloneEvidence.json')['packages']
        sets = layout.load(DOCS/'ModularEvidence.json')['media']
        self.assertEqual(set(result['media']), {'windows', 'linux'})
        for key in ('calculation', 'externalDownload', 'releaseAuthorized'):
            self.assertIs(result[key], False)
        for platform, bundles in result['media'].items():
            single, parts = desktop[platform], sets[platform]['0.0.0.18']
            self.assertEqual(set(bundles), {'standalone', 'Lite', 'Full'})
            for mode, record in bundles.items():
                direct = mode == 'standalone'
                pin = single['Standalone'] if direct else parts[mode.lower()]
                self.assertEqual(record['archiveSha256'], pin['sha256'])
                self.assertEqual(record['target'], single['target'])
                self.assertEqual(record['layoutSha256'], single['layoutSha256'] if direct else parts['layout'])
                report = check.check_layout(dict(files=self.files if direct else self.shared,
                                                 schema=2 if direct else 3))
                self.assertEqual({k: record[k] for k in report}, report)
                self.assertEqual(record['included'], 340)
                self.assertEqual(record['files'], 1974)
                self.assertEqual(record['missing'], [])
                self.assertEqual(record['repositoryOnly'], ['MC0-RCN'])
            self.assertEqual(bundles['Lite']['parts'], bundles['Full']['parts'])
            self.assertEqual(bundles['standalone']['parts']['examples'], single['parts']['examples']['sha256'])
            self.assertEqual(result['rebuild'][platform]['output'], single['Standalone'])
            self.assertEqual(result['rebuild'][platform]['input'], single['fullSha256'])
            self.assertEqual(result['rebuild'][platform]['defaultExamples'], standalone.check_examples(self.files))
        self.assertEqual(result['media']['windows']['Lite']['parts'], result['media']['linux']['Lite']['parts'])

    def test_names_and_locations(self):
        with self.assertRaisesRegex(ValueError, 'project set'):
            standalone.check_examples(self.base)
        name = next(n for n in self.files if n.endswith('/Project.ini'))
        for new in (name.lower(), name.replace('/Project.ini', '/Renamed/Project.ini'),
                    'Bin/Configs/SpikeSamples/mc0-RcN/A/Project.ini'):
            files = self.files.copy()
            files[new] = files.pop(name)
            with self.subTest(path=new), self.assertRaises(ValueError):
                standalone.check_examples(files)
        for extra in ('Developer/MC0-RCN/README.md', 'Bin/Configs/mc0-rcn/model.xml'):
            files = dict(self.files)
            files[extra] = dict(self.files[name], part='developer' if extra.startswith('Developer') else 'examples')
            with self.assertRaisesRegex(ValueError, 'repository only'):
                standalone.check_examples(files)
        for change in (dict(executable=True), dict(part='designer'), dict(part='profiles'), dict(size=1)):
            files = self.files.copy()
            files[name] = dict(files[name], **change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                check.check_layout(dict(files=files, schema=2))

    def test_do_not_count_the_developer_exercise(self):
        extra = {'Developer/PulseExample/Example01/project.ini': dict(part='developer', executable=False)}
        self.assertEqual(standalone.check_examples(self.shared | extra)['included'], 340)
        files = self.shared.copy()
        del files[component_media.IRIS + 'input_data.txt']
        with self.assertRaisesRegex(ValueError, 'profiles'):
            check.check_layout(dict(files=files, schema=3))

    def test_altered_archive_or_file(self):
        stream = BytesIO()
        meta = layout.zip_stream({'Project.ini': layout.record(b'abc')}, stream)
        index = dict(parts={'examples': meta}, files={
            'Project.ini': dict(part='examples', size=3, sha256=layout.digest(b'abc'), executable=False)})
        data = stream.getvalue()
        self.assertEqual(check.verify_payload(index, 'examples', data), meta['sha256'])
        with self.assertRaisesRegex(ValueError, 'payload'):
            check.verify_payload(index, 'examples', data + b'x')
        index['files']['Project.ini']['sha256'] = layout.digest(b'def')
        with self.assertRaisesRegex(ValueError, 'file'):
            check.verify_payload(index, 'examples', data)


if __name__ == '__main__':
    unittest.main()
