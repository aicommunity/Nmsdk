"""Focused checks for observations in the cross-edition installation trials."""
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zlib

import accept_course_history as history
import accept_edition_transfer as trial
from layout import digest, document


class TrialInputs(unittest.TestCase):
    def test_selected_archives_and_activation(self):
        parts = trial.sections.ARCHIVES
        index = dict(files={n: dict(part=n) for n in parts}, version='0.0.0.18', schema=3)
        media = SimpleNamespace(index=index)
        desktop = trial.selection(media, trial.DESKTOP)
        course = trial.selection(media, trial.DESKTOP+',course')
        with_sdk = trial.selection(media, trial.BASE+',developer')
        base = trial.selection(media, trial.BASE)
        self.assertEqual(set(desktop.files), {'designer', 'console', 'examples', 'profiles', 'common'})
        self.assertEqual(course.files.keys()-desktop.files.keys(), {'course', 'services', 'portal'})
        self.assertEqual(set(with_sdk.files), parts)
        self.assertEqual(set(base.files), parts-{'developer'})
        self.assertEqual(desktop.slot, digest(document(dict(choices='00000101', layout=index)))+'b')
        self.assertEqual(course.slot, digest(document(dict(choices='00001101', layout=index)))+'b')
        self.assertEqual(base.slot, digest(document(dict(choices='01111111', layout=index)))+'b')
        self.assertEqual(with_sdk.slot, digest(document(dict(choices='11111111', layout=index)))+'d')

    def test_preview_must_preserve_explicit_choice(self):
        index = dict(files={'console': dict(part='console', size=5)}, version='0.0.0.18', schema=3)
        media = SimpleNamespace(index=index, pin=digest(document(index)))
        state = trial.selection(media, trial.DESKTOP)
        reply = dict(version=state.version, activation=state.slot, pin=media.pin, requested=trial.DESKTOP,
                     installed='designer,console,examples', automatic='console', developer=False,
                     portal=False, files=1, fileBytes=5)
        trial.match(reply, state)
        for changes in (dict(automatic='', requested=reply['installed']), dict(activation=media.pin+'b'),
                        dict(developer=True), dict(files=2), dict(fileBytes=0)):
            with self.subTest(changes), self.assertRaises(ValueError):
                trial.match(dict(reply, **changes), state)

    def test_publications_uses_portal_without_console(self):
        index = dict(files={trial.sections.PORTAL: dict(part='portal', size=5),
                            trial.sections.CONSOLE: dict(part='console', size=2)},
                     version='0.0.0.18', schema=3)
        media = SimpleNamespace(index=index, pin=digest(document(index)))
        state = history.publications(media)
        reply = dict(version=state.version, activation=state.slot, pin=media.pin, requested='publications',
                     installed='publications', automatic='', developer=False, portal=True, files=1, fileBytes=5)
        trial.match(reply, state)
        with self.assertRaises(ValueError):
            trial.match(dict(reply, installed='console,publications', automatic='console'), state)

    def test_log_link_snapshot(self):
        # No symlink privileges needed to exercise a glog link on a Windows build machine.
        root = Path('data')
        folder = root/'Profile/Platform/Linux/EventsLog'
        info = folder/'NeuroModeler.INFO'
        target = 'NeuroModeler.host.uid1000.log.INFO.20270101-135959.12'
        with patch.object(Path, 'rglob', return_value=[info]), patch.object(Path, 'is_symlink', return_value=True), \
                patch.object(trial, 'os') as linux, patch.object(trial, 'ordinary') as ordinary:
            linux.name = 'posix'
            linux.fsencode.side_effect = lambda v: v.encode('ascii')
            linux.readlink.return_value = target
            snapshot = trial.documents(root)
            ordinary.assert_called_once_with(folder/target)
            self.assertEqual(snapshot[info.relative_to(root).as_posix()], ('link', digest(target.encode())))
            for wrong in ('../'+target, '/tmp/'+target, target.replace('INFO', 'WARNING'), 'file'):
                linux.readlink.return_value = wrong
                with self.subTest(wrong), self.assertRaises(ValueError):
                    trial.documents(root)
            linux.name = 'nt'
            linux.readlink.return_value = target
            with self.assertRaises(ValueError):
                trial.documents(root)

    def test_detect_missing_or_reset_custom_input(self):
        with tempfile.TemporaryDirectory() as name:
            project = Path(name)
            folder = project/'StatisticLog'
            folder.mkdir()
            ref = project/'ref.dat'
            raw = b''.join(struct.pack('<9d', *([0]*8), int(i == 800)) for i in range(3200))
            ref.write_bytes(struct.pack('>I', len(raw))+zlib.compress(raw))
            for channel in ('CSNM', 'IaF'):
                (folder/(channel+'.Output.txt')).write_text(
                    ''.join(f'{i} {i/8000} 0 0 0\n' for i in range(3200)), encoding='ascii')
            edited = ''.join(f'{i} {i/8000} {0.5 if i == 800 else 0}\n' for i in range(3200))
            signal = project/trial.GENERATOR
            signal.write_text(edited, encoding='ascii')
            with self.assertRaisesRegex(ValueError, 'Wrong reference'):
                trial.stimulus(project, ref)
            with patch.object(trial, 'REFERENCE', digest(raw)):
                self.assertEqual(set(trial.stimulus(project, ref)), {'CSNM', 'IaF', 'PGenerator'})
                for wrong in (edited.replace('0.1 0.5\n', '0.1 1\n'), edited.split('\n', 1)[1],
                              edited.replace('0.1 0.5\n', '0.1 NaN\n')):
                    signal.write_text(wrong, encoding='ascii')
                    with self.assertRaises(ValueError):
                        trial.stimulus(project, ref)


class TransferEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        docs = Path(__file__).resolve().parents[1]/'Docs/ResearchPortal'
        cls.report = trial.load(docs/'EditionTransfer.json')
        cls.actual = trial.load(docs/'ActualTransfer.json')
        cls.standalone = trial.load(docs/'StandaloneEvidence.json')['packages']
        cls.modular = trial.load(docs/'ModularEvidence.json')['media']

    def test_trials_have_independent_comparison(self):
        r = self.report
        self.assertEqual((r['commands'], r['runs'], r['samples'], r['amplitude']), (164, 26, 3200, .5))
        self.assertFalse(any(r[k] for k in ('cleanSystem', 'realLegacyInstall', 'releaseAuthorized',
                                            'independentReview')))
        self.assertEqual(r['control']['raw'], self.actual['review']['verified'])
        self.assertEqual(set(r['control']['traces']), {'CSNM', 'IaF', 'PGenerator'})
        self.assertEqual(set(r['platforms']), {'windows', 'linux'})
        self.assertEqual(r['pulseLF'], r['platforms']['linux']['developer']['pulses'][0])
        runs = [v for platform in r['platforms'].values() for v in platform.values()]
        self.assertEqual(sum(run['commands'] for run in runs), r['commands'])
        self.assertEqual(sum(run['calculations'] for run in runs), r['runs'])
        self.assertEqual(len({run['parameters'] for run in runs}), 1)
        self.assertEqual(len({run['raw'] for run in runs}), 6)

    def test_two_browser_profiles_survive_removal(self):
        driver = digest(Path(history.__file__).with_name('course_history.cjs').read_bytes().replace(b'\r\n', b'\n'))
        profiles = self.report['courseHistory']
        self.assertEqual(set(profiles), {'linux', 'windows'})
        self.assertNotEqual(profiles['windows']['record'], profiles['linux']['record'])
        for os, record in profiles.items():
            previous, new, _, _ = self.report['platforms'][os]['base']['files']
            self.assertEqual(record['codes'], [0, 75]+[0]*8)
            self.assertTrue(record['checkedReload'] and record['unsavedWhileBusy'])
            self.assertEqual((record['attempts'], record['disabledStatus']), (2, 404))
            self.assertEqual(record['programFiles'], [previous, new, previous, new, 60 if os == 'windows' else 67, new, new])
            self.assertEqual(record['available'], [True]*4+[False, True, True])
            self.assertEqual(record['origin']+'/', history.ORIGIN)
            self.assertEqual(record['driver'], driver)
            screens = record['screenshots']
            self.assertEqual(set(screens), {f'{i:02}' for i in range(1,8)} | {'01-after-refusal'})
            self.assertEqual({value for step, value in screens.items() if step != '05'}, {screens['01']})
            self.assertNotEqual(screens['05'], screens['01'])

    def test_installed_states_and_removal(self):
        for platform, trials in self.report['platforms'].items():
            old = self.standalone[platform]
            new = self.modular[platform]['0.0.0.18']
            win = platform == 'windows'
            prefix, ext = ('Portal/Win/', '.exe') if win else ('Portal/Linux/', '')
            counts = ((2409, 2465, 2413, 2503) if win else (2453, 2516, 2464, 2599))
            desktop, course, base, addon = counts
            standalone = trials['standalone']
            self.assertEqual(standalone['previous'], old['layoutSha256'])
            self.assertEqual(standalone['previousTool'], old['setup']['sha256'])
            self.assertEqual(standalone['files'], [desktop, desktop, course, desktop, desktop])
            self.assertEqual(standalone['responses'], [189])
            self.assertEqual(standalone['difference']['changed'], [])
            self.assertEqual(standalone['difference']['added'], 0)
            self.assertEqual(standalone['removals']['08-remove-full']['removed'], desktop+course)
            self.assertEqual(standalone['removals']['10-remove-original']['removed'], desktop)
            for record in trials.values():
                self.assertEqual(record['latest'], new['layout'])
                self.assertEqual(record['difference']['missing'], [])
                self.assertEqual(record['protected'], 8+3*record['calculations']+len(record['pulses']))
                for removal in record['removals'].values():
                    self.assertGreaterEqual(removal['preserved'], record['protected'])
            for case in ('base', 'developer'):
                record = trials[case]
                sdk = case == 'developer'
                count = addon if sdk else base
                self.assertEqual(record['files'], ([base] if sdk else [])+[count, count+108]*2)
                self.assertEqual(record['previous'], old['sourceLayoutSha256'])
                self.assertEqual(record['responses'], [189, 189])
                self.assertEqual(record['difference']['added'], 108)
                self.assertEqual(record['difference']['changed'],
                                 [prefix+'NeuroModeler'+k+ext for k in ('Compute', 'Dispatcher', 'Portal')])
                self.assertEqual(record['removals']['07-remove-full']['removed'], 2*count+108+(base if sdk else 0))
                self.assertEqual(len(record['pulses']), 4 if sdk else 0)
                self.assertEqual(len(set(record['pulses'])), int(sdk))
                before, after, restored, repeated = record['pages']
                self.assertNotEqual(before, after)
                self.assertEqual((before, after), (restored, repeated))
                self.assertEqual(self.report['platforms']['windows'][case]['pages'], record['pages'])
            self.assertEqual(trials['base']['pages'], trials['developer']['pages'])
            self.assertEqual(trials['base']['difference'], trials['developer']['difference'])


if __name__ == '__main__':
    unittest.main()
