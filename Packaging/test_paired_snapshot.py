"""Assemble the shared index in memory without testing installation combinations."""
import copy
from pathlib import Path
import tempfile
import unittest

import paired_snapshot as pair
from developer_payload import REVIEWED_BUILDS
from layout import digest, document, zip_stream


class PairedMedia(unittest.TestCase):
    def setUp(self):
        def row(part):
            return dict(size=1, sha256=digest(b'x'), part=part, executable=part == 'developer')

        def part(name):
            return dict(path='payload/' + name + '.zip', size=2, sha256=digest(b'zz'))

        base = dict(version=pair.VERSION, system='linux', scope='local-test', schema=1,
                    snapshot=pair.SNAPSHOT, releaseAuthorized=False)
        files = {k: row(k) for k in pair.common.PARTS}
        extra = {k: row('developer') for k in ['a', 'b', 'c']}
        self.p = dict(base, parts={k: part(k) for k in files}, files=files, missing=['developer'],
                      developerImages={k: r['sha256'] for k, r in extra.items()}, setup={'name': 'tool'})
        self.d = dict(base, prepared=digest(document(self.p)), files=extra, part=part('developer'),
                      sdk=dict(applicationLabel=pair.VERSION))
        self.desktop = dict(version=pair.VERSION, target='linux-x64-qt6', qt='6.2.4', distribution='standalone',
                            setup=self.p['setup'], schema=2, files={k: row('examples') for k in pair.common.DESKTOP})

    def test_shared_and_developer_must_use_the_same_reviewed_snapshot(self):
        for build, other in zip(REVIEWED_BUILDS, REVIEWED_BUILDS[1:] + REVIEWED_BUILDS[:1]):
            desktop = dict(self.desktop, version=build.version)
            prepared = dict(self.p, version=build.version, snapshot=build.snapshot)
            dev = dict(self.d, version=build.version, snapshot=build.snapshot,
                       prepared=digest(document(prepared)), sdk=dict(applicationLabel=build.version))
            self.assertEqual(pair.merge(prepared, dev, desktop)['version'], build.version)
            with self.assertRaisesRegex(ValueError, 'Different build'):
                pair.merge(prepared, dict(dev, snapshot=other.snapshot), desktop)
            # Even consistent local metadata cannot authorize an unknown version/hash pair.
            mixed = dict(prepared, snapshot=other.snapshot)
            with self.assertRaisesRegex(ValueError, 'Unreviewed version'):
                pair.merge(mixed, dict(dev, snapshot=other.snapshot, prepared=digest(document(mixed))), desktop)

    def test_three_desktop_groups_can_split(self):
        index = pair.merge(self.p, self.d, self.desktop)
        self.assertEqual(len(index['parts']), 12)
        self.assertEqual(index['files']['profiles']['part'], 'profiles')
        self.assertEqual(self.desktop['files']['profiles']['part'], 'examples')

    def test_mixed_versions_and_wrong_media(self):
        for key, wrong in [('snapshot', 'a' * 64), ('version', '0.0.0.20'), ('system', 'windows'),
                           ('prepared', 'b' * 64), ('releaseAuthorized', True)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                pair.merge(self.p, dict(self.d, **{key: wrong}), self.desktop)
        for key in ('designer', 'console', 'examples', 'profiles', 'common'):
            doc = copy.deepcopy(self.desktop)
            doc['files'][key]['sha256'] = digest(b'changed')
            with self.assertRaisesRegex(ValueError, 'Desktop mismatch'):
                pair.merge(self.p, self.d, doc)

    def test_mismatched_program_and_wrong_path(self):
        self.d['part']['path'] = 'payload/course.zip'
        with self.assertRaisesRegex(ValueError, 'Invalid package'):
            pair.merge(self.p, self.d, self.desktop)
        self.d['files']['a']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'Changed Developer program'):
            pair.merge(self.p, self.d, self.desktop)

    def test_check_packets_against_file_records(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t)/'developer.zip'
            files = self.d['files']
            with path.open('xb') as f:
                part = zip_stream({n: (b'x', r) for n, r in files.items()}, f)
            index = dict(parts={'developer': part}, files=files)
            pair.verify_part(path, index, 'developer')
            files['a']['sha256'] = 'a' * 64
            with self.assertRaisesRegex(ValueError, 'Wrong member'):
                pair.verify_part(path, index, 'developer')
