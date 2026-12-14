"""Validate the saved profiles against the measured traces and words in project help."""
import unittest
from article_project_profiles import archive,inputs,batches,rates,samples,sha,rows,out,dest,np
from model_guide import build

class Projects(unittest.TestCase):
    def test_all_series(self):
        logs=rows(out/'Replay.csv')
        self.assertEqual(len(logs),288)
        self.assertEqual(len({r['console_sha256'] for r in logs}),1)
        for b in batches:
            group=b['group']
            for hz in rates:
                series=archive(group,hz)
                for profile in ('C2','C3'):
                    for uid,c in inputs(b,profile).items():
                        ref=series[c['id']+'.Output']
                        self.assertEqual(ref.shape,(round(hz*b['stop_s']),3))
                        pair=[r for r in logs if (r['group'],r['case'],r['profile'],int(r['Hz']))==(group,uid,profile,hz)]
                        self.assertEqual([r['trial'] for r in pair],['1','2'])
                        for r in pair:
                            self.assertEqual(int(r['samples']),len(ref))
                            self.assertEqual(sha(series['PGenerator.Output']),r['input_sha256'])
                            self.assertEqual(sha(ref),r['project_sha256'])
                            self.assertEqual(sha(ref),r['experiment_sha256'])

    def test_instructions(self):
        records=rows(dest/'Measurements.csv')
        for b in batches:
            group=b['group']
            helpfile=samples/'Article2022'/group/'README.md'
            text=helpfile.read_text(encoding='utf-8').split('## Дополнительный опыт.')[1]
            for field in ('ZeroInitialChannels','UsePresynapticInhibition','InhibitionCoeff = 1',
                          'Frequency = 1','PulseLength = 0,001','https://andjournal.sgu.ru/ru/node/6012'):
                self.assertIn(field,text)
            for profile in ('C2','C3'):
                selected=[r for r in records if r['Hz']=='8000' and r['group']==group and
                          r['profile']==profile and r['implementation']=='Article']
                self.assertEqual(len(selected),len(b['cases']))
                if group.startswith('Fig8'):
                    self.assertIn(', '.join(r['pre_events'] for r in selected),text)
                    self.assertIn(', '.join(format(float(r['first_ms']),'.3f').replace('.',',') for r in selected),text)
                elif group=='Fig5':
                    self.assertEqual([int(r['count']) for r in selected],[1,1] if profile=='C2' else [3,11])
                    self.assertEqual([r['pre_events'] for r in selected],['0','1'])
                else:
                    for r in (selected[0],selected[-1]):
                        self.assertIn(format(float(r['peak_au']),'.5f').replace('.',','),text)

    def test_help_map(self):
        cases=[r for r in build()['cases'] if 'project' in r]
        self.assertEqual(len(cases),36)
        self.assertEqual(len({r['project']['name'] for r in cases}),9)
        for r in cases:
            self.assertEqual(r['project']['name'],'Article2022/'+r['group'])
            self.assertIn('ZeroInitialChannels',r['project']['instructions'])

if __name__=='__main__':unittest.main()
