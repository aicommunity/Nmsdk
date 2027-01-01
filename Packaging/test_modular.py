"""Verify the real component trials independently of the files on the test controllers."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import component_media as media
from layout import digest, document, object_pairs, sha


def report(name):
    file = Path(__file__).resolve().parents[1] / 'Docs/ResearchPortal' / (name + 'Evidence.json')
    return json.loads(file.read_bytes(), object_pairs_hook=object_pairs)


class ModularTrials(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = report('Modular')
        cls.portal = report('WebParts')
        cls.sdk = report('Delivery')['installedSdk']['media']
        cls.desktop = report('Standalone')['trials']

    def test_scope_and_physical_files(self):
        proof = self.proof
        self.assertIs(proof['releaseAuthorized'], False)
        for key in ('cleanSystem', 'externalHttps', 'independentReview'):
            self.assertIs(proof[key], False)
        self.assertEqual(set(proof['media']), {'windows', 'linux'})
        for host, platform, files, count, size in (('windows', 'Win', 2409, 2611, 142217517),
                                                  ('linux', 'Linux', 2453, 2707, 204187945)):
            target = proof['media'][host]
            counts = target['counts']
            self.assertEqual(set(counts), set(media.PARTS))
            self.assertEqual(set(target['parts']), set(media.PARTS))
            self.assertEqual((counts['profiles'], counts['examples'], counts['common']), (11, 1963, 1))
            self.assertEqual(sum(counts.values()), count)
            self.assertEqual(sum(counts[k] for k in ('common', 'console', 'designer', 'profiles', 'examples')), files)
            self.assertEqual((target['desktop']['files'], target['desktop']['size']), (files, size))
            self.assertTrue(sha(target['desktop']['signature']))
            self.assertEqual(self.desktop[host]['report']['files'], files)
            source = self.sdk[platform]
            self.assertEqual((target['sourceFull'], target['sourceLayout']),
                             (source['Full']['sha256'], source['layoutSha256']))
            self.assertEqual(media.SOURCES[target['target']], (target['sdk']['applicationLabel'],
                             target['sourceFull'], target['sourceLayout']))
            self.assertEqual(target['parts']['developer']['sha256'], source['parts']['developer']['sha256'])
            for name in ('Portal', 'Dispatcher', 'Compute'):
                path = f'Portal/{platform}/NeuroModeler{name}' + ('.exe' if platform == 'Win' else '')
                self.assertEqual(target['executables'][path], self.portal['programs'][host][name])
            self.assertEqual(len(target['executables']), 8)
            for part, file in target['parts'].items():
                self.assertEqual(file['path'], 'payload/' + part + '.zip')
                self.assertTrue(sha(file['sha256']) and file['size'] > 0)
            for version in media.VERSIONS:
                info = target[version]
                for key in ('build', 'layout', 'verify'):
                    self.assertTrue(sha(info[key]))
                for key in ('lite', 'full', 'setup'):
                    self.assertTrue(sha(info[key]['sha256']))
                self.assertGreater(info['full']['size'], info['lite']['size'] +
                                   sum(f['size'] for f in target['parts'].values()))
            for field in ('layout', 'lite', 'full', 'setup'):
                self.assertNotEqual(target[media.VERSIONS[0]][field], target[media.VERSIONS[1]][field])

    def test_full_and_wizard(self):
        runs = self.proof['runs']
        self.assertEqual(set(runs), {'W17', 'W18', 'L12-17', 'L12-18', 'W08-17'})
        for key, trial in runs.items():
            full = trial['full']
            self.assertEqual((full['cases'], full['responses'], full['refused']), (11, 2079, 3))
            self.assertTrue(sha(full['record']))
            masks = []
            stops = 11
            for batch in full['series']:
                self.assertEqual(batch['masks'][-1], batch['masks'][-3])
                masks.extend(batch['masks'][:-1])
                stops += 1 + ('control' in batch['masks'][-1])
                self.assertTrue(sha(batch['preserved']['sha256']))
                self.assertGreater(batch['preserved']['files'], batch['removed'])
            self.assertEqual(sorted(masks), sorted('+'.join(case['parts']) for case in self.portal['cases']
                                                   if not case['workspace']))
            self.assertEqual(stops, full['stopped'])
            engine = {'W17': 'chromium', 'W18': 'firefox'}.get(key)
            self.assertEqual((full['browser'], full['browserCases'], full['visits']),
                             (engine, 11, 292) if engine else (None, 0, 0))
            if key == 'W08-17':
                self.assertEqual(trial['lite'], runs['W17']['lite'])
                continue
            self.assertTrue(sha(trial['ctest']))
            wizard = trial['wizard']
            count = 33 if key.endswith('18') else 28
            self.assertEqual(wizard['count'], count)
            checks = self.proof['wizard' + str(count)]
            self.assertEqual((len(checks), checks.count('preset checkboxes')), (count, 5))
            self.assertEqual(len(wizard['frames']), 6 if count == 33 else 4)
            self.assertTrue(all(sha(x) for x in [*wizard['frames'].values(), wizard['record'], wizard['driver']]))
            if count == 33:
                self.assertIn('live practice without designer', checks)
                self.assertIn('private control workspace retained after shutdown', checks)

    def test_lite(self):
        transfers = self.proof['transfers']
        self.assertEqual([x['choice'] for x in transfers], [
            'reading', 'course,control', 'reading', '', 'server', 'control,compute', '',
            'desktop', 'researcher', 'complete', ''])
        self.assertEqual(transfers[1]['fetch'], ['console', 'control', 'profiles'])
        self.assertEqual(transfers[2]['fetch'], [])
        self.assertEqual(transfers[5]['fetch'], ['control', 'portal'])
        self.assertEqual(transfers[9]['fetch'], ['compute', 'developer'])
        self.assertEqual(set(transfers[4]['parts']), {'common', 'compute', 'console', 'profiles', 'services'})
        self.assertEqual(set(transfers[7]['parts']), {'common', 'console', 'designer', 'profiles', 'examples'})
        self.assertEqual(set(transfers[9]['parts']), set(media.PARTS))
        for key, trial in self.proof['runs'].items():
            info = trial['lite']
            parts = self.proof['media']['windows' if key.startswith('W') else 'linux']['parts']
            self.assertEqual((info['steps'], info['requests']), (19, 27))
            self.assertEqual(info['bytes'], sum(parts[x]['size'] for t in transfers for x in t['fetch']))
            self.assertTrue(sha(info['record']) and sha(info['client']))

    def test_update_and_rollback(self):
        for host, count, saved in [('windows', 115, 244), ('linux', 135, 284)]:
            proof = self.proof['upgrade'][host]
            archives = self.proof['media'][host]
            self.assertEqual((proof['busy'], proof['continues'], proof['responses']), (75, True, 756))
            self.assertEqual(proof['versions'], list(media.VERSIONS) * 2)
            self.assertEqual(proof['files'], [count] * 4)
            self.assertEqual((proof['requested'], proof['automatic']), ('course,control', 'console'))
            self.assertEqual(proof['removed'], count * 2)
            self.assertEqual(proof['preserved']['files'], saved)
            self.assertTrue({'Workspace/queue.json', 'Profile/notes.txt', 'Projects/Fig5/project.ini'}
                            <= set(proof['personalInputs']))
            self.assertEqual(proof['payload'], digest(document(archives['parts'])))
            for row, version in zip(proof['media'], media.VERSIONS):
                data = archives[version]
                self.assertEqual((row['version'], row['report'], row['layout'], row['setup']),
                                 (version, data['build'], data['layout'], data['setup']['sha256']))
            self.assertEqual(proof['slots'], [row['activation'] for row in proof['media']] * 2)
            self.assertNotEqual(proof['slots'][0], proof['slots'][1])

    def test_trial_sources(self):
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(len(self.proof['sourceLf']), 13)
        # The installed-launcher trials supersede exactly two of these sources.
        # Verify the original bytes at the trial commit AND the new working tree.
        trial = '09bd6f0fa5a27deb90084bde4b726d9aba176a6e'
        updated = json.loads((root/'Docs/ResearchPortal/InstalledLauncher.json').read_bytes(),
                             object_pairs_hook=object_pairs)['binarySources']
        replaced = {'Packaging/Installer/Payload.cpp', 'Packaging/Installer/SetupModel.cpp'}
        self.assertEqual(set(updated) & set(self.proof['sourceLf']), replaced)
        for key, stamp in self.proof['sourceLf'].items():
            if key in replaced:
                raw = subprocess.check_output(['git', 'cat-file', 'blob', trial+':'+key], cwd=root)
                self.assertEqual(digest(raw.replace(b'\r\n', b'\n')), stamp, key)
                stamp = updated[key]
                if key == 'Packaging/Installer/Payload.cpp':
                    launcher = '4c602b8e7ba97b76294db88e7eb32c9dd2716fe1'
                    raw = subprocess.check_output(['git', 'cat-file', 'blob', launcher+':'+key], cwd=root)
                    self.assertEqual(digest(raw.replace(b'\r\n', b'\n')), stamp, key)
                    upgrade = root/'Docs/ResearchPortal/RegisteredUpgrade.json'
                    stamp = json.loads(upgrade.read_bytes(), object_pairs_hook=object_pairs)['launcherSourceLf'][key]
            self.assertEqual(digest((root / key).read_bytes().replace(b'\r\n', b'\n')), stamp, key)

    def test_malformed_pins(self):
        checked = self.proof['media']['windows']
        dev = self.portal['programs']['windows']
        good = dict(target=checked['target'], setup=checked[media.VERSIONS[-1]]['setup']['sha256'],
                    portal=dev['Portal'], control=dev['Dispatcher'], compute=dev['Compute'], header=self.portal['index'])
        with tempfile.TemporaryDirectory() as name:
            file = Path(name) / 'pins.json'
            file.write_bytes(document(good))
            self.assertEqual(media.read_pins(file), good)
            for changed in (dict(good, control=good['portal']), dict(good, target='other'), dict(good, extra=''),
                            dict(good, header=''), {k: v for k, v in good.items() if k != 'compute'}):
                file.write_bytes(document(changed))
                with self.assertRaises(ValueError):
                    media.read_pins(file)


if __name__ == '__main__':
    unittest.main()
