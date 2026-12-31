"""Course acceptance is historical. Keep technical, archive and human checks distinct."""
import json
import unittest

from inventory import json_object
from test_manual_evidence import DOC, check_sha


class CourseEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((DOC / 'CourseEvidence.json').read_bytes(), object_pairs_hook=json_object)

    def test_scope(self):
        d = self.data
        self.assertEqual(d['scope'], '12.01')
        self.assertEqual(d['revision'], 'bc81ca92d058f7564aa1fae0ba3a1c51b3dd0fc9')
        self.assertEqual(set(d['resources']), {'course.js', 'course-model.js', 'course-proof.js',
                                               'course.css', 'course.json', 'course-starter.json'})
        for value in [d['answerCases'], *d['resources'].values()]:
            check_sha(value)
        topics = d['topics']
        self.assertEqual([row['topic'] for row in topics], [f'{i:02}' for i in range(1, 10)])
        self.assertEqual(d['fresh'], [t['topic'] for t in reversed(topics)])
        self.assertEqual([sum(row[k] for row in topics) for k in ('steps', 'guide', 'section')], [41, 32, 11])
        self.assertEqual(sum(len(row['skills']) for row in topics), 21)
        self.assertTrue(all(len(row['fields']) == 2 for row in topics))
        self.assertEqual(sum(sum(row['fields']) for row in topics), 53)
        self.assertEqual(d['archive']['topics'], ['01', '05', '06'])
        self.assertEqual(len(set(d['archive']['rejected'])), 18)
        self.assertEqual(d['archive']['afterReset'], ['06'])
        self.assertFalse(any(path.startswith('api/') for path in d['requests']))
        self.assertTrue(set(d['resources']).issubset(d['requests']))

    def test_review(self):
        d = self.data
        self.assertEqual([t['failure'] for t in d['trials']], ['Native.Protocol', 'Browser.firefox'])
        for test in [*d['trials'], d['suite'], d['control'], d['pilots']]:
            check_sha(test['logSha256'])
        for label, count in (('control', 27), ('suite', 24)):
            self.assertEqual(len(set(d[label]['tests'])), count)
        self.assertIn('ResearchPortal.Native.Protocol', d['control']['tests'])
        self.assertEqual(d['suite']['python'], 461)
        for group in ('Course', 'Browser', 'Iris2022.Archive', 'Research'):
            for engine in ('chromium', 'firefox'):
                self.assertIn('ResearchPortal.' + group + '.' + engine, d['suite']['tests'])
        pilot = d['pilots']
        self.assertEqual([pilot[k] for k in ('sets', 'pairs', 'traces')], [5, 20, 40])
        self.assertEqual(pilot['observer'], dict(tests='course-proof', rejected=35, deduplicated=True,
                         actualDispatchValidators=True, positive=['08:browser', '09:browser', 'retry']))

    def test_browsers(self):
        hosts = self.data['hosts']
        self.assertEqual(set(hosts), {'local', 'W08', 'W15', 'L11', 'L12'})
        versions = {'W08': '5.15.2', 'W15': '5.15.2', 'L11': '5.15.3', 'L12': '6.2.4'}
        for name, row in hosts.items():
            check_sha(row['exe'])
            windows = name.startswith('W')
            if name != 'local':
                check_sha(row['archive'])
                check_sha(row['source'])
                self.assertEqual(row['inputs'], 111 if windows else 508)
                self.assertEqual(row['qt'], versions[name])
            if windows:
                self.assertEqual(row['routes'], dict(default=39, workspace=39))
                check_sha(row['assets'])
                self.assertEqual(row['review'], '7f87fbb1da1ae1f3a04cbd9c1d0bbc5016f4fb59b6d0380f7f66724f91c1ac84')
            expected = {'W08': {'chromium'}, 'W15': set()}.get(name, {'chromium', 'firefox'})
            self.assertEqual(set(row['browsers']), expected)
            for record in row['browsers'].values():
                self.assertEqual((record['forms'], record['layouts']), (18, 30))
                self.assertEqual((len(record['screens']), len(record['focusScreens'])), (10, 4))
                for value in [record['reportSha256'], *record['screens'].values(), *record['focusScreens'].values()]:
                    check_sha(value)
