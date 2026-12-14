"""Check selectable parameter sets and evidence independently of the HTML UI."""
import unittest
import json
from collections import Counter
import numpy as np
from model_guide import build,root,page,read,protocol
from n02_dendrite_fine import folder,grid,fine_batches,checksum

class GuideTest(unittest.TestCase):
    def test_published(self):
        path=root/'Model-History/Guide-RU.html'
        self.assertEqual(path.read_text(encoding='utf-8'),page())
        raw=path.read_text(encoding='utf-8').split('id="data">')[1].split('</script>')[0]
        self.assertEqual(json.loads(raw),build())

    def test_coverage(self):
        data=build()
        curves=data['cases']
        self.assertEqual(len({(r['group'],r['case']) for r in curves}),120)
        self.assertEqual(Counter(r['publication'] for r in curves),{'2015':2,'2022':36,'N01':11,'N02':65,'N03':6})
        for r in curves:
            self.assertTrue(data['papers'][r['publication']]['source'].startswith('https://'))
            self.assertEqual(float(r['max_curve_au'])<=.0005,r['curve_pass']=='True')
            if r['max_event_ms']:self.assertLessEqual(float(r['max_event_ms']),.25)
            if r['publication']=='2022':
                self.assertFalse(r['case_spec']['properties']['UsePresynapticInhibition'])
                if r['case']=='CSNM':self.assertEqual(r['case_spec']['Gain'],.3)
        changed=[r for r in curves if int(r['inputs'])!=r['case_spec']['Nsyn']]
        self.assertEqual(len(changed),8)
        for r in changed:self.assertEqual(len(r['sites']),int(r['inputs']))

    def test_reject_wrong_rate(self):
        r=next(r for r in read('Model-History/Selection') if r['group']=='ModGen')
        with self.assertRaises(ValueError):protocol(dict(r,protocol='Experiments/N02-dendrites.json'))

    def test_long_dendrites(self):
        self.assertEqual((grid['Hz'],grid['delay_advance_ticks']),(64000,.1))
        logs=read('Results/N02-dendrites/Fine/Runs')
        for b in fine_batches:
            g=b['group']
            with np.load(folder/(g+'.npz')) as raw:
                sha=checksum(raw)
                self.assertEqual([(r['trial'],r['numeric_sha256']) for r in logs if r['group']==g],[('1',sha),('2',sha)])
                for c in b['cases']:
                    ports=raw['Mux'+c['id']+'.OutputMatrixData']
                    for col,t in zip(ports.T,c['stimulus']['start_s'],strict=True):
                        i=round(t*grid['Hz'])
                        np.testing.assert_array_equal(np.flatnonzero(col),np.arange(i,i+64))

if __name__=='__main__':unittest.main()
