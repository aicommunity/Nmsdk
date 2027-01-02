"""Tiny, offline standalone media. All executables are inert fixture bytes."""
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import layout
import native
import standalone as tool


PROJECT = 'Bin/Configs/SpikeSamples/NM-Neurons/Fig5/project.ini'


def archive(items):
    stream = BytesIO()
    layout.zip_stream(items, stream)
    return stream.getvalue()


def executable(win):
    header = bytearray(80)
    if win:
        header[:2] = b'MZ'
        header[60:64] = (64).to_bytes(4, 'little')
        header[64:70] = b'PE\0\0\x64\x86'
    else:
        header[:6] = b'\x7fELF\x02\x01'
        header[18:20] = b'\x3e\0'
    return bytes(header)


class Standalone(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.full, self.setup = self.root / 'Full.zip', self.root / 'Setup'
        self.out = self.root / 'trial'
        names = [PROJECT, *(tool.MUSCLE_ROOT + p + '/Project.ini' for p in tool.MUSCLE_NAMES)]
        fixture = (len(names), layout.digest('\n'.join(sorted(names)).encode()))
        for change in (patch.object(tool, 'APPROVED_PROJECTS', fixture), patch.dict(tool.FULL, {}, clear=True),
                       patch.object(tool, 'PROJECTS', (1, layout.digest(PROJECT.encode())))):
            change.start()
            self.addCleanup(change.stop)

    def medium(self, win=True, damage=None):
        target = 'win-x64-qt5' if win else 'linux-x64-qt6'
        platform, portal, dev, _ = native.locations(target)
        data = {n: (kind.encode(), part, kind in ('program', 'setup')) for n, (part, kind)
                in native.native_files(target, core22=not win, vc143=win).items()}
        data.update({PROJECT: (b'<Project/>', 'base', False), tool.EMPTY: (b'', 'base', False),
                     'Bin/Help/ru/portal-runs.html': (b'help', 'base', False),
                     'license.txt': (b'license', 'base', False),
                     platform + 'Styles/style.qss': (b'style', 'base', False),
                     portal + 'data/Fig5.dat': (b'portal-only', 'base', False),
                     dev + 'Styles/style.qss': (b'course-only', 'developer', False),
                     'Developer/Rebuild/Inputs-01.tar.gz': (b'kit', 'developer', False)})
        if damage == 'python':
            data['Bin/Help/extra.py'] = b'other', 'base', False
        if damage == 'developer':
            data[dev + 'Styles/style.qss'] = b'other', 'base', False
        if damage == 'license':
            del data['license.txt']
        if damage == 'projects':
            data['Bin/Configs/Other/project.ini'] = data.pop(PROJECT)
        if damage == 'executable':
            data[PROJECT] = b'file', 'base', True
        name = 'NeuroModelerSetup' + ('.exe' if win else '')
        data.pop(name)
        self.setup.write_bytes(executable(win))
        old = self.setup.read_bytes() + b'old'
        info = dict(name=name, size=len(old), sha256=layout.digest(old))
        index = dict(schema=1, qt=native.TARGETS[target][1], target=target,
                     version='0.0.0.9' if win else '0.0.0.7', setup=info, parts={}, files={})
        outer = {name: (old, dict(info, executable=True))}
        for part in ('base', 'developer'):
            items = {}
            for n, (raw, group, flag) in data.items():
                if part == group:
                    row = dict(part=part, executable=flag, size=len(raw), sha256=layout.digest(raw))
                    items[n] = raw, row
                    index['files'][n] = row
            key = 'payload/' + part + '.zip'
            outer[key] = layout.record(archive(items))
            index['parts'][part] = dict(path=key, **outer[key][1])
        index['parts']['developer']['requiresBase'] = index['parts']['base']['sha256']
        if damage in ('base', 'skipped'):
            item = PROJECT if damage == 'base' else 'Developer/Rebuild/Inputs-01.tar.gz'
            index['files'][item]['sha256'] = layout.digest(b'other')
        if damage == 'binding':
            index['parts']['developer']['requiresBase'] = layout.digest(b'other')
        raw = layout.document(index)
        outer['layout.json'] = layout.record(raw)
        self.full.write_bytes(archive(outer))
        tool.FULL[layout.measure(self.full)[1]] = (
            target, index['version'], layout.digest(raw if damage != 'index' else b'other'))
        return index, {n: raw for n, (raw, group, _) in data.items()
                       if group == 'base' and not n.startswith(portal)}

    def build(self, output=None):
        return tool.compose(self.full, self.setup, layout.measure(self.setup)[1], output or self.out)

    def verify(self, win):
        source, expected = self.medium(win)
        inputs = [layout.measure(p) for p in (self.full, self.setup)]
        preview = tool.compose(self.full)
        self.assertTrue(preview['inspectOnly'])
        self.assertFalse(preview['partial'])
        extra = tool.muscle_inputs(Path(tool.__file__).resolve().parents[1])
        expected.update(extra)
        self.assertEqual(preview['examples']['included'], 3)
        self.assertEqual(preview['examples']['missing'], [])
        self.assertFalse(self.out.exists())
        first = self.build()
        self.assertFalse(first['releaseAuthorized'])
        self.assertEqual(preview['counts'], first['counts'])
        other = self.root / 'other'
        self.assertEqual(first, self.build(other))
        self.assertEqual([layout.measure(p) for p in (self.full, self.setup)], inputs)
        self.assertEqual(sorted(f.name for f in self.out.iterdir()), ['Standalone.zip', 'layout.json'])
        for name in ('Standalone.zip', 'layout.json'):
            self.assertEqual((self.out / name).read_bytes(), (other / name).read_bytes())
        doc = layout.load(self.out / 'layout.json')
        self.assertEqual((doc['schema'], doc['distribution']), (2, 'standalone'))
        for field in ('target', 'qt', 'version'):
            self.assertEqual(doc[field], source[field])
        self.assertEqual(set(doc['parts']), {'designer', 'console', 'examples'})
        platform = native.locations(source['target'])[0]
        self.assertEqual(doc['files'][platform + 'THIRD-PARTY-NOTICES.txt']['part'], 'console')
        self.assertEqual(doc['files'][platform + 'Styles/style.qss']['part'], 'designer')
        self.assertEqual(doc['files'][PROJECT]['part'], 'examples')
        exe = '.exe' if win else ''
        self.assertEqual({n: r['part'] for n, r in doc['files'].items() if r['executable']},
                         {platform + 'NeuroModeler' + exe: 'designer',
                          platform + 'NeuroModelerConsole' + exe: 'console'})
        with zipfile.ZipFile(self.out / 'Standalone.zip') as ar:
            setup = source['setup']['name']
            self.assertEqual(ar.namelist(), sorted([setup, 'layout.json', 'payload/designer.zip',
                                                    'payload/console.zip', 'payload/examples.zip']))
            self.assertEqual(ar.read(setup), self.setup.read_bytes())
            self.assertEqual(ar.read('layout.json'), layout.document(doc))
            self.assertEqual(first['layoutSha256'], layout.digest(layout.document(doc)))
            self.assertEqual(set(doc['files']), set(expected))
            for part, packet in doc['parts'].items():
                key = 'payload/' + part + '.zip'
                blob = ar.read(key)
                self.assertEqual(packet, dict(path=key, size=len(blob), sha256=layout.digest(blob)))
                with zipfile.ZipFile(BytesIO(blob)) as payload:
                    names = sorted(n for n, row in doc['files'].items() if row['part'] == part)
                    self.assertEqual(payload.namelist(), names)
                    for n in names:
                        self.assertEqual(payload.read(n), expected.pop(n))
                        record = layout.record(extra[n])[1] if n in extra else source['files'][n]
                        self.assertEqual(doc['files'][n], dict(record, part=part, executable=record.get('executable', False)))
            self.assertFalse(expected)

    def test_windows(self):
        self.verify(True)

    def test_linux(self):
        self.verify(False)

    def test_review_boundaries(self):
        for error in ('index', 'binding', 'base', 'skipped', 'projects', 'license',
                      'developer', 'python', 'executable'):
            with self.subTest(error=error):
                self.medium(damage=error)
                with self.assertRaises(ValueError):
                    self.build()
                self.assertFalse(self.out.exists())

    def test_input_and_setup(self):
        self.medium()
        with self.assertRaises(ValueError):
            tool.compose(self.full, self.setup, 'a' * 64, self.out)
        for data in (executable(True) + b'old', executable(False)):
            self.setup.write_bytes(data)
            with self.assertRaises(ValueError):
                self.build()
        self.assertFalse(self.out.exists())
        with self.full.open('ab') as stream:
            stream.write(b'changed')
        with self.assertRaisesRegex(ValueError, 'Unreviewed Full'):
            tool.compose(self.full)

    def test_included_muscle_examples_are_identical_across_platforms(self):
        ordinary_files = tool.muscle_inputs(Path(tool.__file__).resolve().parents[1])
        self.assertEqual(len(ordinary_files), 13)
        self.assertFalse(any("history" in k.lower() for k in ordinary_files))
        for name, data in ordinary_files.items():
            copy = self.root / name
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_bytes(data.replace(b"\n", b"\r\n"))
        (self.root / tool.MUSCLE_ROOT / "History.xml").write_bytes(b"personal")
        self.assertEqual(tool.muscle_inputs(self.root), ordinary_files)
        copy.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Unreviewed MC-Muscles"):
            tool.muscle_inputs(self.root)
        items, files = {}, {PROJECT: dict(part='examples', executable=False)}
        tool.attach_muscles(items, files, Path(tool.__file__).resolve().parents[1])
        files.pop(PROJECT)
        self.assertEqual(set(items), set(ordinary_files))
        self.assertEqual(len([k for k in files if k.endswith("/Project.ini")]), 2)
        for k, row in files.items():
            self.assertEqual(row, dict(size=len(ordinary_files[k]), sha256=layout.digest(ordinary_files[k]),
                                       part="examples", executable=False))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            tool.attach_muscles(items, files, Path(tool.__file__).resolve().parents[1])

    def test_desktop_media_contains_reviewed_examples(self):
        self.medium()
        result = tool.compose(self.full, self.setup, layout.measure(self.setup)[1], self.out, muscles=True)
        self.assertEqual(result["examples"]["included"], 3)
        self.assertEqual(result["examples"]["missing"], [])
        self.assertEqual(result["examples"]["repositoryOnly"], ["MC0-RCN"])
        self.assertFalse(result["releaseAuthorized"])
        with zipfile.ZipFile(self.out/"Standalone.zip") as outer:
            with zipfile.ZipFile(BytesIO(outer.read("payload/examples.zip"))) as examples:
                extra = {n:examples.read(n) for n in examples.namelist() if n.startswith(tool.MUSCLE_ROOT)}
        self.assertEqual(extra, tool.muscle_inputs(Path(tool.__file__).resolve().parents[1]))

    def test_incomplete_rebuild_is_rejected(self):
        self.medium()
        with self.assertRaisesRegex(ValueError, 'required'):
            tool.compose(self.full, muscles=False)

    def test_existing_directory_unchanged(self):
        self.medium()
        self.out.mkdir()
        (self.out / 'layout.json').write_bytes(b'old')
        with self.assertRaises(ValueError):
            self.build()
        self.assertEqual((self.out / 'layout.json').read_bytes(), b'old')


if __name__ == '__main__':
    unittest.main()
