"""Small host-side controls. No executable, network access or real installation."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile

import check_detached
import check_lite_https
import detached_media as build
import layout


class InstalledLauncher(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.exe = self.root/'NeuroModelerLauncher'
        self.exe.write_bytes(b'local launcher')
        self.image = build.checked(self.exe, layout.digest(b'local launcher'))

    def test_choice(self):
        for desktop in (True, False):
            part = 'console' if desktop else 'common'
            index = dict(distribution='standalone' if desktop else 'components',
                         files={}, parts={k: {} for k in ('console', 'common', 'designer', 'developer')})
            extra = build.new_members(index, self.exe, self.image, build.HERE/'LinuxFull/fonts.conf')
            self.assertEqual(set(extra), {part, 'designer'} if desktop else {part, 'designer', 'developer'})
            row = index['files'][self.exe.name]
            self.assertEqual(row, dict(**self.image, part=part, executable=True))
            self.assertFalse(index['files']['Bin/Platform/Linux/fonts.conf']['executable'])
            with self.assertRaisesRegex(ValueError, 'Conflicting resource'):
                build.new_members(index, self.exe, self.image)

    def test_repack(self):
        src, dest = self.root/'input', self.root/'output'
        for folder in (src, dest):
            (folder/'payload').mkdir(parents=True)
        data = b'unchanged resource'
        info = dict(part='common', size=len(data), sha256=layout.digest(data), executable=False)
        key = 'payload/common.zip'
        with (src/key).open('xb') as f:
            spec = layout.zip_stream({'license.txt': (data, info)}, f)
        index = dict(distribution='components', files={'license.txt': info},
                     parts={'common': dict(path=key, **spec)})
        extra = build.new_members(index, self.exe, self.image)
        build.payload(src, dest, index, 'common', extra['common'])
        with zipfile.ZipFile(dest/key) as z:
            self.assertEqual(z.namelist(), sorted(index['files']))
            self.assertEqual(z.read('license.txt'), data)
            self.assertEqual(z.read(self.exe.name), self.exe.read_bytes())
            self.assertEqual(z.getinfo(self.exe.name).external_attr >> 16, 0o100755)
        self.assertEqual(layout.measure(src/key)[1], spec['sha256'])
        self.assertEqual(layout.measure(dest/key)[1], index['parts']['common']['sha256'])

    def test_changed_binary(self):
        self.exe.write_bytes(b'changed')
        for verify in (build.checked, check_detached.check):
            with self.assertRaises(ValueError):
                verify(self.exe, self.image['sha256'])

    def test_reject_incomplete_signals(self):
        data = self.root/'Fig5.dat'
        data.write_bytes(b'\0\0\0\x01'+check_detached.zlib.compress(b'x'))
        with self.assertRaisesRegex(ValueError, 'Different Fig5 archive'):
            check_detached.signals(self.root, data)

    def test_stock_lite(self):
        report = check_lite_https.read(check_lite_https.DOCS / 'LiteHttps.json')
        medium = check_lite_https.read(check_lite_https.DOCS / 'InstalledLauncher.json')
        check_lite_https.check_matrix(report, medium)
        mutations = [
            (report, 'externalSite', True),
            (report, 'setup', 'other client'),
            (report['matrix'][1]['codes'], '01b-unrelated-ca', 0),
            (report['matrix'][1], 'base', report['matrix'][0]['base']),
            (report['choices']['control']['tree'], 'files', 116),
            (report['choices']['publications']['resumed'][0], 'offset', 0),
        ]
        for item, key, value in mutations:
            with self.subTest(key=key):
                before, item[key] = item[key], value
                try:
                    with self.assertRaises(ValueError):
                        check_lite_https.check_matrix(report, medium)
                finally:
                    item[key] = before

    def test_installed_trial(self):
        doc = json.loads((build.HERE.parent/'Docs/ResearchPortal/InstalledLauncher.json').read_bytes())
        self.assertEqual(len(doc['binarySources']), 7)
        for group in ('binarySources', 'scripts'):
            for key, expected in doc[group].items():
                actual = (build.HERE.parent/key).read_bytes().replace(b'\r\n', b'\n')
                if key == 'Packaging/Installer/Payload.cpp':
                    # The relocation diagnostic was added after the recorded .20 and .21 builds.
                    ref = '4c602b8e7ba97b76294db88e7eb32c9dd2716fe1'
                    raw = subprocess.check_output(['git', 'cat-file', 'blob', ref+':'+key],
                                                  cwd=build.HERE.parent)
                    self.assertEqual(layout.digest(raw.replace(b'\r\n', b'\n')), expected, key)
                    trial = build.HERE.parent/'Docs/ResearchPortal/RegisteredUpgrade.json'
                    expected = json.loads(trial.read_bytes())['launcherSourceLf'][key]
                self.assertEqual(layout.digest(actual), expected, key)
        self.assertFalse(doc['releaseAuthorized'])
        self.assertTrue(doc['localTest'])
        self.assertEqual(doc['control'], check_detached.CONTROL)
        self.assertEqual(doc['samples'], 3200)
        self.assertEqual(doc['pages'], check_detached.PAGES)
        self.assertEqual(doc['upgrade']['codes'], [0, 0, 0, 0, 65, 0, 0, 0])
        self.assertFalse(doc['desktop']['medium'])
        self.assertEqual(doc['desktop']['humanObservations'], 0)
        self.assertEqual(set(doc['desktop']['runs']), {'22.04.5', '24.04.5', '26.04.1'})
        for row in doc['desktop']['runs'].values():
            self.assertEqual(row['view'], row['reopenedView'])
            self.assertEqual(row['codes'], [0, 0])
        for os, systems in [('windows', {'Windows'}), ('linux', {'22.04', '24.04', '26.04'})]:
            item = doc['os'][os]
            self.assertEqual(set(item['cases']), systems)
            self.assertTrue(item['integrity']['launcherCopies'])
            self.assertEqual(item['media']['Lite']['layout'], item['media']['Full']['layout'])
            for cases in item['cases'].values():
                self.assertEqual(set(cases), {'Full', 'Standalone'})
                for kind, trial in cases.items():
                    self.assertTrue(trial['resultPreserved'])
                    self.assertEqual(trial['trace'], doc['control'])
                    self.assertEqual(trial['retained'], int(kind=='Standalone'))
                    expected = dict(install=0, console=0, remove=0, Fig5=0)
                    expected['wrong-pin'] = 65
                    if kind == 'Standalone':
                        expected['no-portal'] = 65
                    else:
                        expected['developer-console'] = 0
                        if os=='linux':
                            expected.update(portal=0, dispatcher=0)
                    self.assertEqual(trial['steps'], expected)
                    self.assertEqual(item['media'][kind]['ui']['checks'], 33 if kind=='Full' else 5)
