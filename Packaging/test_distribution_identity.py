"""Reject mixed release payloads without installing them."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest

import distribution_identity as identity
from packages import program_identity


VERSION = '0.0.0.21'
ARCHIVE = 'c0' * 32


def image(app, kind):
    return b'\0NMSDK.DISTRIBUTION.v1|' + f'{app}|{kind}|{VERSION}|{ARCHIVE}|\0'.encode()


class DistributionIdentity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_require_one_matching_stamp(self):
        file = self.root / 'program'
        app = 'NeuroModelerConsole'
        good = image(app, 'standard')
        for data in (b'', good * 2, good[:-1], image(app, 'developer'), image('NeuroModeler', 'standard'),
                     good.replace(b'.21|', b'.09|'), good.replace(b'c0', b'ff')):
            file.write_bytes(data)
            with self.assertRaisesRegex(ValueError, 'identity mismatch'):
                identity.inspect_image(file, app, 'standard', VERSION, ARCHIVE)

    def test_packaging_uses_destination_profile_and_version(self):
        for root,role,name in [('baseBuild','standard','NeuroModelerConsole'),
                               ('developerBuild','developer','NeuroModelerCourseCompute'),
                               ('native','installer','NeuroModelerSetup')]:
            for ext in ('.exe',''):
                file = self.root / (name + ext)
                file.write_bytes(image(name, role))
                item = dict(root=root, kind='setup' if root == 'native' else 'program')
                self.assertEqual(program_identity(file, item, VERSION, ARCHIVE)[0], file.stat().st_size)
                with self.assertRaises(ValueError):
                    program_identity(file, item, VERSION, 'f' * 64)
                with self.assertRaises(ValueError):
                    program_identity(file, item, '0.0.0.22', ARCHIVE)
                file.write_bytes(image(name, 'developer' if role == 'standard' else 'standard'))
                with self.assertRaises(ValueError):
                    program_identity(file, item, VERSION, ARCHIVE)

    def test_mixed_edition(self):
        roots = {kind: self.root / kind for kind in identity.PROFILES}
        for kind, apps in identity.PROFILES.items():
            for app in apps:
                path = roots[kind]
                if kind not in ('launcher', 'installer'):
                    path /= 'runtime/Release' if app in ('NeuroModeler', 'NeuroModelerConsole') else 'portal/Release'
                path.mkdir(exist_ok=True, parents=True)
                (path / app).write_bytes(image(app, kind))
        report = identity.check_builds(roots, VERSION, ARCHIVE, False)
        self.assertEqual(len(report['images']), 14)
        portal = 'portal/Release/NeuroModelerPortal'
        shutil.copyfile(roots['standard'] / portal, roots['modular'] / portal)
        with self.assertRaisesRegex(ValueError, 'modular/NeuroModelerPortal'):
            identity.check_builds(roots, VERSION, ARCHIVE, False)

    @unittest.skipUnless(shutil.which('cmake'), 'CMake unavailable')
    def test_generated_version_cannot_change(self):
        script = Path(__file__).resolve().parents[1] / 'cmake/WriteBuildVersion.cmake'
        cpp = self.root / 'version.cpp'
        args = ['cmake', '-DSOURCE_DIR=' + str(self.root), '-DOUTPUT_HEADER=' + str(self.root / 'version.h'),
                '-DOUTPUT_SOURCE=' + str(cpp), '-DEXPECTED_VERSION=' + VERSION, '-P', str(script)]
        env = os.environ.copy()
        for value in ('0.0.0.9', '', VERSION):
            env['NMSDK_RELEASE_VERSION'] = value
            run = subprocess.run(args, env=env, capture_output=True)
            self.assertEqual(run.returncode == 0, value == VERSION, run.stderr)
            self.assertEqual(cpp.exists(), value == VERSION)
        self.assertIn(f'return "{VERSION}";', cpp.read_text())
