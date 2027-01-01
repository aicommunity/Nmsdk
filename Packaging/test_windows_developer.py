"""Offline checks for the Windows Developer probe, selected media and C++ lesson."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import verify_windows_developer as audit
from Relink.Linux.verify_offline import DOCS, digest, read
from Relink.Windows09 import build_check


class WindowsDeveloper(unittest.TestCase):
    def setUp(self):
        self.report = read(audit.REPORT)

    def test_consumer_and_report(self):
        probe = self.report['check']
        recipe = read(build_check.HERE/'recipe.json')
        self.assertEqual(digest(build_check.render()), probe['script'])
        self.assertEqual(probe['probe']['recipe'], build_check.RECIPE)
        for key in ('msvc', 'sdk'):
            self.assertEqual(probe['probe'][key], recipe[key])
        self.assertFalse(probe['probe']['executed'])
        self.assertEqual(probe['refused']['08']['msvc'], recipe['producer']['msvc'])
        self.assertEqual(set(probe['refused']), {'08', '15'})
        for row in probe['refused'].values():
            self.assertEqual(row['codes'], [1, 1])
            self.assertFalse(row['outputCreated'])

    def test_damaged_recipe_and_driver(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            here = root/'Windows09'
            here.mkdir()
            (root/'SDK').mkdir()
            files = [Path('Windows09/recipe.json'), Path('SDK/Windows.cmake')]
            for name in files + [Path('Windows09/CheckDeveloper.in')]:
                body = (build_check.HERE.parent/name).read_text('utf-8')
                (root/name).write_bytes(body.replace('\n', '\r\n').encode())
            self.assertEqual(build_check.render(here), build_check.render())
            for name in files:
                with self.subTest(file=name):
                    clean = (root/name).read_bytes()
                    (root/name).write_bytes(clean + b' ')
                    with self.assertRaisesRegex(ValueError, 'Unexpected Developer source'):
                        build_check.render(here)
                    (root/name).write_bytes(clean)

    def test_modular_selection_and_limits(self):
        data = self.report
        platform = read(DOCS/'InstalledLauncher.json')['os']['windows']
        parts = data['parts']
        self.assertEqual(parts['selected'], audit.PARTS)
        self.assertEqual(parts['automatic'], ['designer', 'console'])
        self.assertEqual(parts['requested'], 'developer')
        self.assertEqual(parts['programFiles'], 526)
        self.assertEqual(parts['installFileCount'], 530)
        self.assertEqual(parts['launcher'], platform['launcher']['sha256'])
        for name in ('Full', 'Lite'):
            self.assertEqual(parts['layout'], platform['media'][name]['layout'])
        self.assertEqual([parts['liteStockHttpDenied'], parts['liteStockHttpsDenied']], [64, 69])
        self.assertTrue(parts['afterLaunchUnchanged'] and parts['liteStockCheck'])
        self.assertFalse(parts['stockHttpsPositive'] or data['cleanWindows'] or data['releaseAuthorized'])
        self.assertEqual(data['humanObservations'], 0)

    def test_saved_projects_and_traces(self):
        data = self.report
        linux = read(DOCS/'DeveloperTools.json')['linux']
        self.assertEqual(data['transfer']['systems'], [s['system'] for s in linux])
        self.assertEqual((data['runs'], data['rows'], data['ordinaryExit']), (11, 144, 1))
        self.assertEqual((data['transfer']['runs'], data['transfer']['rows']), (12, 288))
        a, b = data['linuxProject'], data['windowsProject']
        self.assertEqual(set(a), set(b))
        self.assertEqual({name for name in a if a[name] != b[name]}, {'Model_00.xml', 'Parameters_00.xml'})
        for mode in audit.MODES:
            row = data['variants'][mode]
            self.assertEqual({row['trace']}, {s['variants'][mode]['trace'] for s in linux})
            self.assertEqual(set(row['build']['builds']), set(audit.APPS.values()))
        self.assertEqual(data['variants']['control']['trace'], data['parts']['trace'])
        self.assertNotEqual(data['variants']['control']['trace'], data['variants']['half']['trace'])

    @unittest.skipUnless(os.name == 'nt' and shutil.which('cmake'), 'Requires Windows and CMake')
    def test_preflight_refuses_before_writing(self):
        # No real tools or libraries in this fixture. A wrong pin must stop before invocation.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            script = root/'CheckDeveloper.cmake'
            script.write_bytes(build_check.render())
            vc = root/'14.52.37025'
            sdk = root/'SDK'
            output = root/'Probe'
            for path in [vc/'bin/Hostx64/x64', vc/'include', vc/'lib/x64', sdk/'bin/10.0.26100.0/x64',
                         sdk/'Lib/10.0.26100.0/um/x64', sdk/'Lib/10.0.26100.0/ucrt/x64',
                         *(sdk/'Include/10.0.26100.0'/n for n in ('ucrt', 'um', 'shared', 'winrt', 'cppwinrt'))]:
                path.mkdir(parents=True)
            (vc/'bin/Hostx64/x64/cl.exe').write_bytes(b'invalid')
            for compiler, expected in [(root/'14.44.35207', b'Wrong MSVC directory'),
                                       (vc, b'SHA-256 mismatch'), (vc, b'Set -DOUTPUT')]:
                if expected == b'Set -DOUTPUT':
                    output.mkdir()
                    (output/'keep').write_bytes(b'original')
                cmd = ['cmake', f'-DVC={compiler}', f'-DSDK={sdk}', f'-DOUTPUT={output}', '-P', script]
                result = subprocess.run(cmd, cwd=root, capture_output=True, timeout=30)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(expected, result.stderr)
                if expected == b'Set -DOUTPUT':
                    self.assertEqual(list(output.iterdir()), [output/'keep'])
                    self.assertEqual((output/'keep').read_bytes(), b'original')
                else:
                    self.assertFalse(output.exists())
