"""Host-only checks of the common private Linux installer. No ELF execution."""
from collections import Counter
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from LinuxFull import boot_media as media
from LinuxFull import check_base
from layout import digest, document, measure, zip_stream


class Boot(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_pins(self):
        pins = media.sources(media.DOCS)
        self.assertEqual(pins['Lite'][1], pins['Full'][1])
        self.assertNotEqual(pins['Lite'][1], pins['Standalone'][1])
        src = self.root/'Full.zip'
        src.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'Unexpected Full'):
            media.unpack(src, self.root/'Medium', 'Full', pins['Full'])
        self.assertFalse((self.root/'Medium').exists())

    def test_evidence(self):
        proof = json.loads((media.DOCS/'LinuxStartup.json').read_bytes())
        self.assertTrue(proof['localTest'])
        self.assertFalse(proof['releaseAuthorized'])
        for name, pin in proof['inputs'].items():
            self.assertEqual(media.digest(media.HERE/name), pin)
        kinds = {'Full': 12, 'Standalone': 5, 'Lite': 1}
        self.assertEqual(proof['inputArchives'], {k: v[0]['sha256'] for k, v in media.sources(media.DOCS).items()})
        self.assertEqual(set(proof['media']), set(kinds))
        self.assertEqual(len({r['setup'] for r in proof['media'].values()}), 1)
        self.assertEqual(proof['media']['Full']['layout'], proof['media']['Lite']['layout'])
        self.assertEqual(set(proof['ubuntu']), {'22.04', '24.04', '26.04'})
        self.assertFalse(proof['visual']['nativeWayland'])
        self.assertEqual(proof['Fig5']['rows'], 3200)
        for os in proof['ubuntu'].values():
            self.assertEqual(os['python3'], 'absent')
            self.assertEqual(os['Fig5']['traceSha256'], proof['Fig5']['control'])
            self.assertTrue(os['Fig5']['inputsUnchanged'] and os['Fig5']['installationUnchanged'])
            self.assertEqual(os['Fig5']['returncode'], 0)
            self.assertEqual(set(os['windows']), {'full', 'standalone', 'lite', 'designer'})
            self.assertFalse(any(row['exit'] for row in os['windows'].values()))
            for kind, count in kinds.items():
                result = os['media'][kind]
                self.assertEqual(result['commands'], count)
                self.assertEqual(result['failures'], 0)
                self.assertEqual(result['files'], {'Standalone': 2477, 'Full': 2773, 'Lite': None}[kind])

    def test_profile(self):
        extra = media.supplements()
        self.assertEqual(len(extra), 24)
        self.assertEqual(sum(f['size'] for f in extra.values()), 11393504)
        self.assertFalse(set(extra) & {'libc.so.6', 'ld-linux-x86-64.so.2', 'libpthread.so.0'})
        for desktop in (True, False):
            rows = list(media.additions(desktop, extra))
            self.assertEqual(len({name.casefold() for _, name, _ in rows}), len(rows))
            counts = dict(console=2, designer=22)
            if not desktop:
                counts.update(services=9, developer=33)
            self.assertEqual(Counter(part for part, _, _ in rows), counts)
            for _, name, source in rows:
                self.assertEqual(Path(name).name, source)
                if desktop:
                    self.assertTrue(name.startswith('Bin/Platform/Linux/lib/'))

    def fixture(self):
        lib = self.root/'libA.so.1'
        lib.write_bytes(b'fixture')
        data = b'unchanged'
        name = 'Bin/Platform/Linux/NeuroModelerConsole'
        row = dict(size=len(data), sha256=digest(data), executable=True, part='console')
        parts = self.root/'payload'
        parts.mkdir()
        with (parts/'console.zip').open('xb') as f:
            info = zip_stream({name: (data, row)}, f)
        index = dict(files={name: row}, distribution='standalone',
                     parts={'console': dict(path='payload/console.zip', **info)})
        libraries = {lib.name: dict(size=7, sha256=digest(b'fixture'), group='console')}
        return index, {lib.name: lib}, libraries

    def test_preserve_program(self):
        index, paths, libraries = self.fixture()
        media.extend(self.root, index, paths, libraries)
        archive = self.root/'payload/console.zip'
        self.assertEqual(index['version'], media.VERSION)
        self.assertEqual((self.root/'layout.json').read_bytes(), document(index))
        self.assertEqual(index['parts']['console']['sha256'], measure(archive)[1])
        with zipfile.ZipFile(archive) as source:
            self.assertEqual(source.namelist(), sorted(index['files']))
            for name, row in index['files'].items():
                exec_bit = (source.getinfo(name).external_attr >> 16) & 0o111
                self.assertEqual(bool(exec_bit), row['executable'])
                self.assertEqual(source.read(name), b'unchanged' if exec_bit else b'fixture')
        with self.assertRaisesRegex(ValueError, 'Unexpected library'):
            media.extend(self.root, index, paths, libraries)

    def test_changed_library(self):
        index, paths, libraries = self.fixture()
        paths['libA.so.1'].write_bytes(b'changed')
        archive = self.root/'payload/console.zip'
        before = measure(archive)
        with self.assertRaisesRegex(ValueError, 'Changed input'):
            media.extend(self.root, index, paths, libraries)
        self.assertEqual(before, measure(archive))
        self.assertFalse((self.root/'layout.json').exists())

    def test_startup_pins(self):
        (self.root/'Medium').mkdir()
        files = {'Medium/NeuroModelerSetup': digest(b'a'), 'Medium/layout.json': digest(b'b')}
        start = media.launcher(files, {'Medium'})
        self.assertNotIn(b'@files@', start)
        self.assertIn(b'[[ 4 -eq ', start)
        for key in files:
            (self.root/key).write_bytes(b'a' if key.endswith('Setup') else b'b')
        (self.root/media.START).write_bytes(start)
        pins = dict(start=digest(start), setup=digest(b'a'), layout=digest(b'b'))
        check_base.verify(self.root, pins)
        (self.root/media.START).write_bytes(start+b'\n')
        with self.assertRaisesRegex(ValueError, 'StartNeuroModeler'):
            check_base.verify(self.root, pins)
