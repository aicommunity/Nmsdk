"""Verify the public inputs and the generated C++ content index without a compiler."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest

import web_parts as web
from example_trial_inputs import TRIAL_EXAMPLES
from web_fragments import split

ROOT = web.HERE.parent
sys.path.insert(0, str(ROOT / 'Scripts/Distribution'))
import public_profile
sys.path.pop(0)


class PortalParts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.assets = Path(temp.name) / 'Assets'
        policy = public_profile.read_policy()
        generated = public_profile.dictionaries(policy, lambda name: (ROOT / name).read_bytes())
        for name in policy['assets']:
            if name.startswith(('App/ResearchPortal/', 'Bin/Help/ru/training/', 'Bin/Help/ru/components/')) or \
                    name == 'Bin/Configs/NeuronLab/References/Fig5.dat':
                dest = cls.assets / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(generated[name] if name in generated else (ROOT / name).read_bytes())
        cls.sources = web.read_assets(cls.assets)
        cls.parts = split(cls.sources)
        cls.files = web.generate(cls.assets)

    def test_public_snapshot(self):
        self.assertEqual(len(self.sources), 27)
        self.assertEqual({name: len(group) for name, group in self.parts.items()},
                         dict(portal=11, course=30, publications=33, control=21))
        self.assertEqual(web.validate(self.parts, set(self.sources)), self.files)
        self.assertEqual(len(self.files), 95)
        index = web.header(self.files)
        self.assertEqual(sha256(index).hexdigest(),
                         '63debd6981a46e524004ba1079ab0bbdb103a245eb3e788179d1438324b304f3')
        self.assertEqual(web.header(dict(reversed(list(self.files.items())))), index)
        for key, body in self.files.items():
            self.assertEqual(index.count(('"' + key + '"').encode()), 1)
            self.assertIn(sha256(body).hexdigest().encode(), index)

    def test_section_trials(self):
        raw = (ROOT / 'Docs/ResearchPortal/WebPartsEvidence.json').read_bytes().replace(b'\r\n', b'\n')
        self.assertEqual(sha256(raw).hexdigest(),
                         '26e14ca046e444b2f01f716abe39445dc55394aa22b5d174875aa1ebec1cc815')
        proof = json.loads(raw)
        self.assertFalse(any(proof[k] for k in ('installedFromMedia', 'independentReview', 'releaseAuthorized')))
        # Restore the lesson 10 rows from b323074407a7990d4f896ebd4d995c7a559eecac
        # in memory, including in source exports without Git. test_public_snapshot pins today's index.
        old = b'4947887cf0465b9c0f31bbb3a87ec777bc15112924b63ef8c6aaadcd12e1abdd'
        lesson = self.files['course/course-developer.js']
        self.assertEqual(lesson, self.sources['course-developer.js'])
        current = sha256(lesson).hexdigest().encode('ascii')

        def restore(data, line, historical):
            self.assertEqual(data.splitlines(keepends=True).count(line), 1)
            return data.replace(line, historical, 1)

        entry = b'    {"course/course-developer.js", "text/javascript", %d, "%s"},\n'
        index = restore(web.header(self.files), entry % (len(lesson), current), entry % (30692, old))
        self.assertEqual(sha256(index).hexdigest(), proof['index'])
        self.assertEqual(len(proof['sourceLf']), 9)
        for key, stamp in proof['sourceLf'].items():
            source = (ROOT / key).read_bytes().replace(b'\r\n', b'\n')
            if key == 'Scripts/Distribution/public_inputs.json':
                row = b'    "App/ResearchPortal/web/course-developer.js": "%s",\n'
                source = restore(source, row % current, row % old)
                # The six desktop resources belong to the profile, not the web index.
                for path, (_, _, original) in TRIAL_EXAMPLES.items():
                    lf = (ROOT / path).read_bytes().replace(b'\r\n', b'\n')
                    row = b'    "' + path.encode('ascii') + b'": "%s",\n'
                    source = restore(source, row % sha256(lf).hexdigest().encode('ascii'),
                                     row % original.encode('ascii'))
            self.assertEqual(sha256(source).hexdigest(), stamp, key)
        expected = []
        for mask in range(1, 8):
            groups = [part for bit, part in enumerate(web.GROUPS[1:]) if (1 << bit) & mask]
            for active in ([False, True] if 'control' in groups else [False]):
                body = web.expand(self.files, self.files['portal/index.html'], {'portal', *groups})
                if active:
                    body = body.replace(b'data-dispatch="off"', b'data-dispatch="on"')
                expected.append((groups, active, sum(len(self.parts[x]) for x in ['portal', *groups]),
                                 sha256(body).hexdigest()))
        self.assertEqual([(x['parts'], x['workspace'], x['files'], x['index']) for x in proof['cases']], expected)
        self.assertEqual({(x['responses'], x['fig5Rows']) for x in proof['cases']}, {(199, 3200)})
        self.assertEqual(proof['refused'], [[1, 'workspace'], [1, 'extra-section'], [2, 'workspace'],
                                            [3, 'workspace'], [7, 'changed'], [7, 'missing'], [7, 'missing-section']])
        for os in ('windows', 'linux'):
            program = proof['programs'][os]
            self.assertEqual(program['http'], 2189)
            self.assertEqual(program['expected404'], sum(x['missing'] for x in proof['cases']))
            for name in ('Portal', 'Dispatcher', 'Compute', 'report'):
                self.assertRegex(program[name], '^[0-9a-f]{64}$')
        self.assertEqual(len(proof['runpath']), 3)
        self.assertEqual(proof['legacy']['routes'], dict(default=40, workspace=40))
        for engine in ('chromium', 'firefox'):
            result = proof['browser'][engine]
            self.assertEqual((len(result['visits']), sum(result['visits'])), (11, 292))
            self.assertEqual(len(result['requests']), 11)
            self.assertTrue(all(n > 0 for n in result['requests']))

    def test_public_inputs_only(self):
        # A checkout's dictionaries may include non-public entries.
        for name in ('App/ResearchPortal/web/components.js', 'Bin/Help/ru/components/properties.json',
                     'App/ResearchPortal/Portal.qrc', 'App/ResearchPortal/web/course.js',
                     'App/ResearchPortal/data/Fig5.json', 'Bin/Configs/NeuronLab/References/Fig5.dat'):
            path = self.assets / name
            original = path.read_bytes()
            try:
                path.write_bytes((ROOT / name).read_bytes() if 'components' in name else original + b' ')
                with self.assertRaisesRegex(ValueError, 'Public resource mismatch'):
                    web.read_assets(self.assets)
            finally:
                path.write_bytes(original)

    def test_staged_bytes_and_unknown_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / 'Content'
            web.stage(tree, self.files)
            web.stage(tree, self.files, verify=True)
            file = tree / 'publications/research.js'
            file.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'Stale or missing'):
                web.stage(tree, self.files, verify=True)
            self.assertEqual(file.read_bytes(), b'changed')
            web.stage(tree, self.files)
            self.assertEqual(file.read_bytes(), self.files['publications/research.js'])
            (tree / 'portal/old.js').write_bytes(b'old')
            with self.assertRaisesRegex(ValueError, 'Stale portal tree'):
                web.stage(tree, self.files)

    def test_empty_groups_and_cross_package_content(self):
        for name, target in [('course.json', 'portal'), ('ScienceCatalog.json', 'course'),
                             ('dispatch.js', 'publications'), ('index.html', 'control')]:
            parts = copy.deepcopy(self.parts)
            owner = next(group for group in parts.values() if name in group)
            parts[target][name] = owner.pop(name)
            with self.assertRaisesRegex(ValueError, 'Wrong owner'):
                web.validate(parts, set(self.sources))
        with self.assertRaisesRegex(ValueError, 'Invalid portal groups'):
            web.validate(dict(self.parts, control={}), set(self.sources))

    def test_private_fragments(self):
        token = b'@@NM(course/menu.part)@@'
        files = {'course/menu.part': b'label'}
        self.assertEqual(web.expand(files, token, {'course'}), b'label')
        self.assertEqual(web.expand(files, token, {'control'}), b'')
        for body in (b'@@NM(course/../course/menu.part)@@', b'@@NM(course/menu.js)@@',
                     b'@@NM(bad/unknown.part)@@', b'@@NM()@@'):
            with self.assertRaises(ValueError):
                web.expand(files, body, set())
        with self.assertRaisesRegex(ValueError, 'recursive'):
            web.expand({'course/menu.part': token}, token, {'course'})


if __name__ == '__main__':
    unittest.main()
