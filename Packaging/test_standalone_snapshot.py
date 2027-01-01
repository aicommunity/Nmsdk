"""Small offline controls for the same-source desktop trial."""
from pathlib import Path
import tarfile
import tempfile
import unittest
import zipfile

import layout
import standalone_snapshot as standalone


class SnapshotDesktop(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_refuse_wrong_inputs_before_opening_archives(self):
        path = self.root / 'unknown'
        path.write_bytes(b'wrong file')
        with self.assertRaisesRegex(ValueError, 'dependency archive'):
            standalone.dependencies(path, 'linux')
        with self.assertRaisesRegex(ValueError, 'source archive'):
            standalone.source_assets(path, 'f' * 64, 'Bin/Platform/Win/')

    def test_fresh_setup_and_launcher_are_both_required(self):
        version = '0.0.0.21'
        snapshot = '8a' * 32
        proof = dict(version=version, system='linux', snapshot=snapshot, images={})
        for app, kind in standalone.ROLES.items():
            body = (b'\x7fELF\x02\x01' + bytes(12) + b'\x3e\x00' +
                    f'NMSDK.DISTRIBUTION.v1|{app}|{kind}|{version}|{snapshot}|\0'.encode())
            (self.root/app).write_bytes(body)
            proof['images'][kind + '/' + app] = dict(bytes=len(body), sha256=layout.digest(body))
        report = self.root/'build.json'
        report.write_bytes(layout.document(proof))
        def check():
            return standalone.applications(self.root, 'linux', version, snapshot, report, layout.measure(report)[1])
        self.assertEqual(len(check()), 4)
        launcher = self.root/'NeuroModelerLauncher'
        original = launcher.read_bytes()
        launcher.write_bytes(original + b'new')
        with self.assertRaisesRegex(ValueError, 'Changed program'):
            check()
        launcher.write_bytes(original)
        (self.root/'NeuroModelerSetup').write_bytes(original)
        with self.assertRaisesRegex(ValueError, 'identity mismatch'):
            check()

    def test_tar_keeps_modes_and_exact_startup_inventory(self):
        medium = self.root/'medium.zip'
        with zipfile.ZipFile(medium, 'x') as out:
            out.writestr('NeuroModelerSetup', b'new setup')
            out.writestr('payload/console.zip', b'example')
        path = self.root/'Standalone.tar.gz'
        startup = standalone.linux_archive(path, {'lib/Qt': b'runtime'}, medium)
        with tarfile.open(path, 'r:gz') as tar:
            script = tar.extractfile('Standalone/StartNeuroModeler').read()
            self.assertEqual(layout.digest(script), startup)
            self.assertNotIn(b'@files@', script)
            self.assertEqual(tar.getmember('Standalone/StartNeuroModeler').mode, 0o500)
            for name in ('Medium/NeuroModelerSetup', 'Medium/payload/console.zip', 'lib/Qt'):
                obj = tar.getmember('Standalone/' + name)
                self.assertEqual(obj.mode, 0o500 if name == 'Medium/NeuroModelerSetup' else 0o400)
                stamp = layout.digest(tar.extractfile(obj).read())
                self.assertEqual(script.count(f'{stamp}  {name}\n'.encode()), 1)
