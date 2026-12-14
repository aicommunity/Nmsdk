import unittest
from body_series import (compare, versions, read, base, full, out, group, motor, checksum,
                         signal, events, csv, gzip, np, digest, hashlib, root)

class BodyTest(unittest.TestCase):
    def test_tables(self):
        results,pairs=compare()
        for name,rows in [('Comparison',results),('Pairs',pairs),('Versions',versions())]:
            self.assertEqual([[str(v) if v is not None else '' for v in x] for x in rows],
                             [list(x.values())[:-1] for x in read(base+name)])
        for label in ('013-A-0','013-A_tol-0','016-B_50_long-0-tol9'):
            rows=[r for r in results if r[0]==label and r[3]==32000]
            self.assertEqual(len(rows),9 if label.startswith('013') else 2)
            self.assertTrue(all(r[-1] and r[-2] for r in rows))
        original=[r for r in results if r[0]=='016-B_50_long-0' and r[3]==32000]
        self.assertEqual(len(original),2)
        self.assertTrue(all(r[-1] and not r[-2] for r in original))

    def test_matlab_exports(self):
        rows=read(base+'MatlabRuns')
        self.assertEqual(len(rows),72)
        self.assertEqual(sum(bool(x['prior_sha256']) for x in rows),50)
        for r in rows:
            file=out/r['series']/r['file']
            if r['file'].startswith('b'):
                sha=hashlib.sha256(gzip.decompress(file.with_suffix('.csv.gz').read_bytes())).hexdigest()
            else:sha=digest(file)
            self.assertEqual(sha,r['first_sha256'])
            if r['file']!='settings.csv':self.assertEqual(sha,r['second_sha256'])
            if r['prior_sha256']:self.assertEqual(sha,r['prior_sha256'])
            else:self.assertTrue(r['file'].endswith('p003.csv'))
        for a,b in [('013-e3','013-e7'),('016-e7','016-e9')]:
            for f in ['treatment.csv','masks.csv','ports.csv','source.txt']:
                self.assertEqual(digest(out/a/f),digest(out/b/f))

    def test_n05_events(self):
        with gzip.open(root/(full+'Spikes.csv.gz'),'rt',encoding='utf-8-sig') as f:
            spikes=list(csv.DictReader(f))
        for hz in [8000,16000,32000]:
            with np.load(out/f'N05-{hz}.npz') as data:
                for c,(label,n) in motor.items():
                    for alg in ['PulseLib','cuts','newlong','n05precision']:
                        previous=[float(r['on_s']) for r in spikes if int(r['Hz'])==hz
                                  and r['cell']==c and r['implementation']==alg]
                        if alg in ('PulseLib','cuts'):
                            actual=data[c+('_pulse' if alg=='PulseLib' else '_cuts')]
                        else:
                            actual=events(*signal('016',7 if alg=='newlong' else 9,label,1))
                        np.testing.assert_allclose(previous,actual,atol=1e-12,rtol=0)

    def test_recorded_inputs(self):
        for r in read(full+'Reference'):
            self.assertEqual(r['input_sha256'],digest(out/'request.txt'))
        for r in read(base+'BodyRuns'):
            native,=[x for x in read(full+'Runs') if (x['Hz'],x['repeat'])==(r['Hz'],r['trial'])]
            self.assertEqual(native['arrays_sha256'],r['native_sha256'])
        trials=read(base+'Grid64/Repeat')
        self.assertEqual(len(trials),72)
        self.assertEqual(len({x['console_sha256'] for x in trials}),1)
        self.assertEqual({x['trial'] for x in trials},{'1','2'})

if __name__=='__main__':unittest.main()
