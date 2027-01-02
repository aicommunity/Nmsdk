"""Cross-platform practice observations are independent of human transfer or expert approval."""
import json
import unittest

from inventory import json_object
from test_manual_evidence import DOC, check_sha


class PracticeEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((DOC / 'PracticeEvidence.json').read_bytes(), object_pairs_hook=json_object)

    def test_scope_and_controls(self):
        d = self.data
        self.assertEqual((d['scope'], d['steps']), ('12.02', 43))
        self.assertEqual(d['revision'], '97ee35eeb50e1b43c7ab08566381b1e14d32cea8')
        self.assertEqual(d['revision'], d['stages']['console'])
        self.assertEqual(d['review'], 'd74b6b4618d05ee42abcdfd4a9f9792c444db444e916ca5d9e53fcf5e80a023c')
        self.assertEqual(d['humanObservations'], 0)
        self.assertIs(d['expertApproval'], False)
        self.assertEqual(d['independent'], ['02:model', '03:model', '04:model', '05:interpretation',
                                             '07:model', '09:interpretation'])
        self.assertEqual({key[:2] for key in d['actions']}, {f'{i:02}' for i in range(1, 10)})
        self.assertEqual(len(set(d['actions']) | set(d['independent'])), 21)
        self.assertEqual(len(set(d['actions'].values())), 15)
        self.assertEqual({k:v for k,v in d['actions'].items() if k.startswith('08:')},
                         {'08:browser':'submit', '08:desktop':'resume',
                          '08:console':'direct', '08:network':'compatibility'})
        self.assertEqual([x['failure'] for x in d['trials']],
                         ['Verifiers', 'PublishedAssets', 'offscreen', 'offscreen', 'ambiguousPreview'])
        for item in [*d['trials'], *d['checks'].values(), d['replay']]:
            check_sha(item['logSha256'])
        for key, count in [('cckeys02', 20), ('ccnet01', 22), ('ccnative01', 7),
                           ('ccnative03', 38), ('ccdirect02', 15)]:
            self.assertEqual(len(set(d['checks'][key]['tests'])), count)
        for browser in ('chromium', 'firefox'):
            for group in ('Actions', 'Console'):
                self.assertIn(f'ResearchPortal.Course.{group}.{browser}', d['checks']['ccdirect02']['tests'])

    def test_native_laboratory_and_diagrams(self):
        systems = self.data['systems']
        versions = {'W15':'5.15.2', 'W08':'5.15.2', 'L11':'5.15.3', 'L12':'6.2.4'}
        self.assertEqual(set(systems), set(versions))
        cases = set(('pass global default deviation mode gain missing port extra different changed late '
                     'post-file automatic cancel-create cancel-load bad-load external foreign-save').split())
        for system, row in systems.items():
            self.assertEqual(row['qt'], versions[system])
            self.assertEqual(set(row['diagrams']), cases)
            for value in (row['archive'], row['source'], row['console'], *row['diagrams'].values()):
                check_sha(value)
            if system.startswith('W'):
                self.assertEqual(row['book'], '36ece50d5c52c390048e22abcd0e459e2ae12056a2e897f4d2b5cb8ac6a19f6b')
                self.assertEqual(len(row['programs']), 6)
                for value in row['programs'].values():
                    check_sha(value)
            lab = row['desktop']
            self.assertEqual(lab['topics'], ['01', '02', '04', '06', '07'])
            self.assertEqual(lab['rows'], [1, 1, 3200, 3200, 3200, 3200])
            self.assertEqual([lab['lab'][k] for k in sorted(lab['lab'])], [0,0,0,1,1,2,2,3,3,3,4])
            self.assertEqual(lab['series'], dict(consoles=8, afterStop=1, resumedAt=2, completed=6, repeated=3))
            self.assertEqual((lab['points'], lab['repeat'], lab['seconds']), ([1280]*6, 1280, .06))
            expected = {'W08':{'chromium'}, 'W15':set()}.get(system, {'chromium','firefox'})
            self.assertEqual(set(row['browsers']), expected)
            for reports in row['browsers'].values():
                self.assertEqual(set(reports), {'console', 'lab', 'series'})
                for value in reports.values():
                    check_sha(value)
        self.assertEqual(len(self.data['desktop']), 4)
        for record in self.data['desktop']:
            check_sha(record['reportSha256'])
            if record['group']=='03':
                self.assertEqual((record['beforeWrite'], record['overlay'], record['requests']), ('rejected', True, 4))
            else:
                self.assertEqual([record[k] for k in ('automaticReads','automaticWrites','previews',
                                                     'liveRequests','explicitWrites','repeatWrites')], [0,0,2,3,1,0])

    def test_training_subset(self):
        d = self.data
        x = d['observer']
        self.assertEqual(x['sha256'], '45d77619a8547489500137111a2cb4535d693289b61a65c41866730a568164e8')
        check_sha(x['crossCheck'])
        self.assertEqual(x['errors'], [28, 20, 13, 12, 12, 8])
        self.assertEqual(x['changed'], [54, 57, 73, 78, 94, 134])
        self.assertEqual(x['reruns'], ['local:chromium','L11:firefox','L12:chromium'])
        self.assertEqual(len({r['reportSha256'] for r in d['iris']}), 6)
        self.assertEqual({r['system']+':'+r['browser'] for r in d['iris'] if not r['overlay']},
                         set(x['reruns']) | {'local:firefox'})
        for r in d['iris']:
            check_sha(r['reportSha256'])
            check_sha(r['auditSha256'])
            # L12 logged one more confirmation when discarding the private copy after PASS.
            expected = 315 if r['system']=='L12' else 314
            self.assertEqual([r[k] for k in ('checks','stages','answers','requests','writes')],
                             [expected, 6, 900, 2, 1])
            self.assertEqual(r['final'], {'D':[11,16,13,14,1], 'S':[21,27,24,25,1],
                                         '51':1, '61':1, 'epoch':6, 'errors':8})

    def test_submission_and_repeat(self):
        d = self.data
        self.assertEqual((d['replay']['sets'], d['replay']['pairs']), (5,20))
        self.assertEqual(d['replay']['observer'], dict(tests='course-proof', rejected=42, deduplicated=True,
                         actualDispatchValidators=True, positive=['08:browser','08:desktop','09:browser','retry']))
        for engine in ('chromium','firefox'):
            a,b = sorted([r for r in d['queue'] if r['browser']==engine], key=lambda r:r['topic'])
            for item in (a,b):
                self.assertEqual(set(item['checked']), {'pending-before-last-open','hashes','deduplication',
                                                       'reload','clear','read-only'})
                check_sha(item['reportSha256'])
            self.assertEqual((a['topic'], a['runs'], a['requests'], a['nativeAction']), ('08', 2, 2, 'resume'))
            self.assertEqual((b['topic'], b['runs'], b['requests']), ('09', 5, 10))
            for key, values in [('D', [2400,2400,.5,2]), ('E', [2401,None,1,4])]:
                case = b['cases'][key]
                self.assertEqual([case[v] for v in ('tick','difference','signal','events')], values)
                check_sha(case['trace'])
                self.assertEqual(case['trace']==a['trace'], key=='E')

    def test_console_and_server(self):
        d = self.data
        self.assertEqual((len(d['direct']['rejected']), d['direct']['rows']), (11, 3200))
        self.assertEqual(set(d['direct']['files']), {'IaF','CSNM','PGenerator'})
        self.assertEqual({row['browser'] for row in d['console']}, {'chromium','firefox'})
        for row in d['console']:
            check_sha(row['reportSha256'])
            self.assertEqual(len(set(row['rejected'])), 6)
        self.assertEqual([(r['client'],r['server']) for r in d['network']],
                         [('local','L11'),('local','L12'),('L12','L11')])
        for row in d['network']:
            self.assertEqual(row['engines'], ['chromium','firefox'])
            self.assertEqual((row['requests'], row['records'], row['calculations']), (3,1,0))
            check_sha(row['reportSha256'])
