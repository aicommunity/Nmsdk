"""Preserve the distinction between calculations, implementation checks and independent use."""
from hashlib import sha256
import json
import unittest

from inventory import json_object
from test_manual_evidence import DOC, check_sha


class DeveloperEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((DOC / 'DeveloperEvidence.json').read_bytes(), object_pairs_hook=json_object)
        cls.samples = [.75 if k in (2,3,4,10,11,12,18,19,20) else 0 for k in range(24)]

    def test_reference(self):
        d = self.data
        self.assertEqual(d['scope'], ['13.01','13.02','13.03'])
        self.assertEqual(d['versions'], {'base':'34d965030b0923d20fb001c2ca1f9f6172f039e7',
                                         'palette':'6e1870313aea344e001cc02e6507b848ac35ea95'})
        self.assertEqual(d['humanObservations'], 0)
        self.assertIs(d['expertApproval'], False)
        r = d['reference']
        self.assertEqual([r['hz'], r['ticks']], [1000,24])
        self.assertEqual(r['parameters'], dict(StartTick=2, WidthTicks=3, PeriodTicks=8, Amplitude=.75))
        expected = [[k,k*1000,v] for k,v in enumerate(self.samples)]
        self.assertEqual(r['samples'], expected)
        self.assertEqual(r['traceSha256'], sha256(json.dumps(expected, separators=(',',':')).encode()).hexdigest())
        self.assertEqual(r['projectSha256'], '603b8802cb35363f408d7bd70b36b35981555df5f83bb7eca3a47c618d393616')

    def test_build_and_reopen(self):
        d = self.data['systems']
        self.assertEqual(set(d), {'local','W08','W15','L11','L12'})
        versions = {'L11':'5.15.3', 'L12':'6.2.4'}
        for name, row in d.items():
            self.assertEqual(row['qt'], versions.get(name, '5.15.2'))
            self.assertEqual(row['checks'], 7 if name=='local' else 5 if name.startswith('L') else 6)
            check_sha(row['ctest'])
            if name!='local':
                check_sha(row['source'])
                check_sha(row['archive'])
            project = row['project']
            self.assertEqual(project['samples'], {k:self.samples for k in ('console','designer','save')})
            self.assertEqual(project['standard'], dict(code=1,missing='NCoursePulse'))
            self.assertIs(project['invalid_width']['diagnostic'], True)
            self.assertIs(project['invalid_width']['accepted_by_course'], False)
            self.assertEqual(set(project['inputs']), {'project.ini','Model_00.xml','Parameters_00.xml',
                                                     'Interface.xml','README.md'})
            exe = project['executables']
            self.assertEqual(exe['preflight'], exe['save'])
            self.assertEqual(exe['console'], exe['save'])
            self.assertEqual(len({exe['console'],exe['designer'],exe['missing']}), 3)
            for value in [project['reportSha256'], *project['inputs'].values(), *exe.values()]:
                check_sha(value)
            browsers = [b['browser'] for b in row['browsers']]
            self.assertEqual(browsers, {'W15':[], 'W08':['chromium']}.get(name,['chromium','firefox']))
            for b in row['browsers']:
                self.assertEqual(b['layout'], [1360]*4+[320]*4)
                self.assertEqual(len(b['screens']), 8)
                for value in (b['reportSha256'], *b['screens'].values()):
                    check_sha(value)

    def test_debug_and_palette(self):
        d = self.data
        self.assertEqual(set(d['debug']), {'local','L11','L12'})
        self.assertEqual(set(d['palette']), set(d['debug']))
        for host, frame in d['debug'].items():
            check_sha(frame['reportSha256'])
            self.assertTrue(frame['sameComponent'])
            self.assertEqual(frame['before'], [4,.75])
            self.assertEqual(frame['after'], [0,0])
            self.assertEqual(frame['passes'], [self.samples[:4], self.samples[:15]])
            self.assertEqual((frame['widthErrors'], frame['restored'], frame['exit']), (5, .75, 0))
            palette = d['palette'][host]
            if host=='local':
                self.assertEqual((frame['tool'],frame['stops']), ('DbgEng',133))
                check_sha(palette['screenshot'])
                check_sha(palette['reportSha256'])
            else:
                self.assertEqual(frame['tool'], 'GDB')
                self.assertEqual(palette['control'], 'No NCoursePulse; UStatisticDoubleMatrix is listed')
                self.assertEqual(palette['reusedObjects'], 150)
                self.assertEqual({name for name,_ in palette['tests']},
                                 {'Developer.Palette.Build','Developer.Palette.Connect'})
                self.assertEqual(palette['samples'], '3 x 24, exact')
                for value in (palette['driverSha256'], palette['standardDriverSha256'],
                              palette['archiveSha256'], frame['archive']):
                    check_sha(value)

    def test_service(self):
        d = self.data
        for host in ('local', 'L11', 'L12'):
            loop = d['systems'][host]['loopback']
            check_sha(loop['reportSha256'])
            self.assertTrue(loop['restart'] and loop['deduplication'])
            self.assertEqual((loop['wrongRecipient'], loop['wrongEngine']), ('refused','refused'))
            self.assertEqual({k:v['status'] for k,v in loop['outcomes'].items()},
                             {'developer':'verified', 'standard':'missing_component',
                              'timeout':'console_timeout','timeout_run':'console_timeout'})
        self.assertEqual([(t['client'],t['server']) for t in d['network']],
                         [('L12','L11'),('L11','L12'),('local','L11'),('local','L12')])
        for item in d['network']:
            self.assertEqual(item['trace'], d['reference']['traceSha256'])
            self.assertEqual(item['engine'], d['systems'][item['server']]['project']['executables']['console'])
            self.assertEqual((item['requests'],item['missing'],item['closed']), (8,'NCoursePulse',True))
            for value in ('reportSha256','serverSha256','clientSha256'):
                check_sha(item[value])
        self.assertEqual([(r['sequence'],r['case']) for r in d['attempts']],
                         [('01','developer'),('02','standard'),('04','standard'),('05','developer')])
        for r in d['attempts']:
            self.assertEqual((r['client'],r['server'],r['command'],r['exit']), ('L11','L12','status',3))
