"""Offline checks for the two-machine Actual Installer data trial. No installer is launched."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import accept_actual_parts as trial
from layout import digest, document, load


class ActualParts(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def fixture(self):
        for folder in (trial.legacy.FIG, trial.legacy.IRIS):
            project = self.root/folder
            project.mkdir(parents=True)
            for name in trial.legacy.MODEL:
                (project/name).write_bytes(b'test')
        (self.root/trial.legacy.IRIS/'input_data.txt').write_bytes(b'input')
        return digest(document(trial.legacy.inventory(self.root)))

    def test_exact_legacy_set_and_bytes(self):
        pin = self.fixture()
        with self.assertRaisesRegex(ValueError, 'Wrong legacy sample'):
            trial.samples(self.root)
        with patch.object(trial, 'SAMPLES', pin):
            self.assertEqual(len(trial.samples(self.root)), 11)
            (self.root/trial.legacy.FIG/'Parameters_00.xml').write_bytes(b'TEST')
            with self.assertRaisesRegex(ValueError, 'Wrong legacy sample'):
                trial.samples(self.root)

    def test_extraneous_or_missing(self):
        pin = self.fixture()
        other = self.root/'NeuroModeler.exe'
        with patch.object(trial, 'SAMPLES', pin):
            other.write_bytes(b'unexpected')
            with self.assertRaisesRegex(ValueError, 'Unexpected installed item'):
                trial.samples(self.root)
            other.unlink()
            (self.root/trial.legacy.IRIS/'input_data.txt').unlink()
            with self.assertRaisesRegex(ValueError, 'Missing files'):
                trial.samples(self.root)

    def test_prepare_refuses_different_legacy_medium(self):
        file = self.root/'unknown.exe'
        file.write_bytes(b'other')
        with self.assertRaisesRegex(ValueError, 'Unexpected size'):
            trial.prepare(file, self.root/'Samples')
        self.assertFalse((self.root/'Samples').exists())

    def test_prepare_preserves_occupied_folder(self):
        note = self.root/'note.txt'
        note.write_bytes(b'keep')
        with self.assertRaisesRegex(ValueError, 'New sample folder'):
            trial.prepare(self.root/'missing.exe', self.root)
        self.assertEqual(note.read_bytes(), b'keep')

    def test_selections(self):
        names = 'common designer examples console profiles developer portal control services'.split()
        index = {'files': {n: {'part': n, 'size': 1} for n in names}}
        base = set(names[:5])
        for dev in (False, True):
            with self.subTest(developer=dev):
                files, wrapped, result = trial.composition(index, dev)
                self.assertEqual(set(files), base | ({'developer'} if dev else set()))
                self.assertEqual(result['automatic'], 'console')
                self.assertEqual(result['requested'], 'designer,examples'+(',developer' if dev else ''))
                self.assertEqual(wrapped, document({'choices': format(5 + 128*dev, '08b'), 'layout': index}))
                self.assertEqual(result['activation'], digest(wrapped)+('d' if dev else 'b'))
                self.assertFalse(result['portal'])
        del index['files']['profiles']
        with self.assertRaisesRegex(ValueError, 'Incomplete desktop'):
            trial.composition(index, False)

    def test_wrong_receipt_or_history(self):
        index = {'files': {n: {'part': n, 'size': 1} for n in 'common designer examples console profiles'.split()}}
        _, _, wanted = trial.composition(index, False)
        receipt = dict(wanted, testPackage=True, pin=digest(document(index)))
        with self.assertRaisesRegex(ValueError, 'Wrong active desktop'):
            trial.inspect(self.root, index, [False], [dict(receipt, activation=receipt['pin']+'b')])
        (self.root/'current').write_bytes(b'unknown')
        with self.assertRaisesRegex(ValueError, 'Unexpected activation history'):
            trial.inspect(self.root, index, [False], [receipt])

    def test_both_generated_profiles_are_mandatory(self):
        base = (self.root/'Bin').as_posix()
        ini = ('[General]\nAutoexecLastProjectFlag=0\nAutoStartProjectFlag=0\n'
               f'LibrariesPath={base}/\nClDescPath={base}/ClDesc/\nConfigsMainPath={base}/Configs/\n'
               f'WatchPresetsPath={base}/WatchPresets/\n\n[Server]\nAutostartServer=0\n'
               'BindAddress=127.0.0.1\n\n[Log]\nLogCreationMode=3\nDebugMode=0\nCoutLogMode=1\n'
               ).encode('mbcs' if os.name == 'nt' else 'utf8')
        wrapped = b'{}\n'
        slot = digest(wrapped)+'b'
        (self.root/'layout.json').write_bytes(wrapped)
        (self.root/'.nm-runtime').write_text(f'NeuroModeler.Runtime.1\n{slot}\n', 'ascii', newline='\n')
        path = self.root/'Bin/Platform/Win'
        path.mkdir(parents=True)
        records = {}
        for stem in ('NeuroModeler', 'NeuroModelerConsole'):
            (path/(stem+'.exe')).write_bytes(b'test')
            (path/(stem+'.ini')).write_bytes(ini)
            records['Bin/Platform/Win/'+stem+'.exe'] = dict(size=4, sha256=digest(b'test'), executable=False)
        trial.desktop_runtime(self.root, records, wrapped, slot)
        for file in path.glob('*.ini'):
            file.write_bytes(ini.replace(b'AutostartServer=0', b'AutostartServer=1'))
            with self.assertRaisesRegex(ValueError, 'Changed file'):
                trial.desktop_runtime(self.root, records, wrapped, slot)
            file.write_bytes(ini)


class ActualTransferEvidence(unittest.TestCase):
    """Cross-check published facts without requiring either installer or private trial data."""
    @classmethod
    def setUpClass(cls):
        docs = Path(__file__).resolve().parents[1]/'Docs/ResearchPortal'
        cls.report = load(docs/'ActualTransfer.json')
        cls.media = load(docs/'ModularEvidence.json')['media']['windows']
        cls.previous = load(docs/'DeliveryEvidence.json')['projectTransfer']

    def test_pinned_windows_full(self):
        r, media = self.report, self.media
        self.assertEqual((r['schema'], r['mediaSchema'], r['parts']), (1, 3, 12))
        self.assertEqual(len(media['parts']), r['parts'])
        self.assertEqual((r['version'], r['target'], r['qt']), ('0.0.0.18', 'win-x64-qt5', '5.15.2'))
        self.assertEqual((r['version'], r['target'], r['qt']), (trial.VERSION, media['target'], media['qt']))
        medium = media[r['version']]
        self.assertEqual((r['full'], r['layout'], r['setup']),
                         (medium['full']['sha256'], medium['layout'], medium['setup']['sha256']))
        source = Path(trial.__file__).read_bytes().replace(b'\r\n', b'\n')
        self.assertEqual(r['runnerLf'], digest(source))

    def test_desktop_change_rollback_remove(self):
        r, media = self.report, self.media
        base, expanded, restored = r['stages']
        counts = media['counts']
        total = sum(counts[p] for p in ('common', 'designer', 'console', 'examples', 'profiles'))
        self.assertEqual(total, media['desktop']['files'])
        self.assertEqual(base['fileBytes'], media['desktop']['size'])
        self.assertEqual((base['files'], expanded['files']), (total, total + counts['developer']))
        self.assertEqual((base['files'], expanded['files'], r['review']['retained']), (2409, 2499, 37))
        self.assertEqual(r['review']['removed'], base['files'] + expanded['files'])
        self.assertEqual(restored, base)
        for item, suffix, edition in ((base, '', 'b'), (expanded, ',developer', 'd')):
            self.assertEqual(item['requested'], 'designer,examples' + suffix)
            self.assertEqual(item['automatic'], 'console')
            self.assertRegex(item['activation'], '^[0-9a-f]{64}' + edition + '$')
        self.assertEqual(digest(document(r['stages'])),
                         '9380906384023d1140f3604fd769a24298b20b474732cea911bbaa810345efcf')
        for field in ('sourceUnchanged', 'rolledBack'):
            self.assertIs(r[field], True)
        for field in ('realLegacyInstall', 'cleanSystemProven', 'releaseAuthorized'):
            self.assertIs(r[field], False)

    def test_legacy_and_relative_parameters(self):
        r, old = self.report, self.previous['archive']
        review, fixed = r['review'], self.previous['resolved']['0.0.0.5']
        self.assertEqual((r['legacyVersion'], r['actualVersion']), ('1.2.4.2', old['actualVersion']))
        self.assertEqual(review['source'], trial.legacy.OLD)
        self.assertEqual(review['source'], old['legacy'])
        self.assertEqual(review['samples'], trial.SAMPLES)
        self.assertEqual((r['legacyFiles'], r['backupFiles']), (11, 19))
        for field in ('legacyFiles', 'backupFiles', 'conflicts', 'transfer', 'reference'):
            self.assertEqual(r[field], old[field])
        self.assertEqual(review['calls'], 23)
        self.assertEqual(r['refusals'], {'occupied-refused': 65, 'missing': 1})
        self.assertEqual(r['refusals'], fixed['refusals'])
        self.assertEqual(old['refusals']['relative'], 1)
        self.assertEqual(r['relativeSibling'], 'accepted-while-present')
        self.assertEqual(r['reference'], trial.REFERENCE)
        self.assertEqual(review['signals'], {'CSNM': 3200, 'IaF': 3200, 'PGenerator': 3200})
        traces = r['recordings']
        self.assertEqual(traces['shared'], fixed['sharedTraces'])
        self.assertEqual(traces['local'], traces['shared'])
        self.assertEqual(review['half'], fixed['relativeResult'])
        self.assertEqual(review['half'], dict(rows=3200, highTicks=16, sha256=traces['local']['PGenerator']))
        self.assertNotEqual(traces['original']['PGenerator'], traces['local']['PGenerator'])
        self.assertEqual(digest(document(traces)),
                         '358723b7deb40203c70dbf470aad0b2761a2af50c357cee6be400699a4bb9fea')

    def test_archived_review(self):
        # Reconstruct the short independent Windows review (CRLF, no final newline).
        r = self.report
        self.assertEqual(r['elapsedSeconds'], 82.17)
        self.assertEqual(digest(document(r['evidence'])),
                         '54373e3af23f2b57b73c7702ecc717089898986894f37b77a618c04be1029fbf')
        review = json.dumps(r['review'], indent=2).replace('\n', '\r\n').encode()
        self.assertEqual(digest(review), r['evidence']['run03/review.json'])


if __name__ == '__main__':
    unittest.main()
