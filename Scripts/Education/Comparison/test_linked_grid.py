import unittest
from linked_grid import (base, out, read, controls, checksum, np, hashlib, gzip, digest, request,
                         reference_results, oscillation, policies, json, unique)
from linked_edges import results
from linked_filter import compare

class LinkedGridTest(unittest.TestCase):
    def verify(self,name,rows):
        self.assertEqual([[str(v) if v is not None else '' for v in x] for x in rows],
                         [list(x.values())[:-1] for x in read(base+name)])

    def test_matlab(self):
        ledger=read(base+'MatlabRuns')
        self.assertEqual(len(ledger),37)
        for row in ledger:
            file=out/row['model']/row['file']
            sha=(hashlib.sha256(gzip.decompress(file.with_suffix('.csv.gz').read_bytes())).hexdigest()
                 if row['file'].startswith('b') else digest(file))
            self.assertEqual(sha,row['run1'])
            if row['file']!='settings.csv':self.assertEqual(sha,row['run2'])
            if row['file'] in ('masks.csv','treatment.csv'):self.assertEqual(sha,row['prior'])

    def test_replay(self):
        s,p,v=controls()
        self.verify('Comparison',s)
        self.verify('Pairs',p)
        self.verify('Versions',v)
        for e in [7,9]:
            failed=[x[1] for x in s if x[3]==e and not x[-2]]
            self.assertCountEqual(failed,['Receiver','SixA','SixB','LongA','LongB'])
            self.assertTrue(all(x[-1] for x in s if x[3]==e))

    def test_article(self):
        records=read(base+'ReferenceRuns')
        self.assertEqual(len(records),32)
        spec=json.loads((out/'Pairs.json').read_text())['batches'][0]['cases']
        for pair in ['Six','Long']:
            cells=[unique([x for x in spec if x['id']==pair+side]) for side in ['A','B']]
            for hz in [32000,128000]:
                for mode,name in enumerate(policies):
                    checks=[x for x in records if (x['pair'],int(x['Hz']),x['policy'])==(pair,hz,name)]
                    self.assertEqual([x['trial'] for x in checks],['1','2'])
                    self.assertEqual(checks[0]['raw_sha256'],checks[1]['raw_sha256'])
                    sha=hashlib.sha256(request(hz,mode,cells)).hexdigest()
                    with np.load(out/f'Reference/{pair}-{hz}-{name}.npz') as data:
                        self.assertEqual([x['request_sha256'] for x in checks],[sha]*2)
                        self.assertEqual([x['array_sha256'] for x in checks],[checksum(data)]*2)
                        if mode!=0:continue
                        for i,c in enumerate(cells):
                            with np.load(oscillation.out/f"Pairs-{c['id']}-{hz}.npz") as prior:
                                for k,col in [('ref_body_au',i),('ref_level',i+2)]:
                                    np.testing.assert_array_equal(prior[k],data['samples'][:,col])
        self.verify('Reference',reference_results(out/'Reference'))

    def test_edges(self):
        s,p=results()
        self.verify('Edges',s)
        self.verify('EdgePairs',p)
        self.assertTrue(all(x[-1] and x[-2] for x in s))
        self.assertEqual(sum(r[4] for r in s if r[2:4]==[128000,7]),173)
        for hz in [32000,128000]:
            records=[r for r in read(base+'NativeRuns') if int(r['Hz'])==hz]
            self.assertEqual([x['trial'] for x in records],['1','2'])
            for col in ['numeric_sha256','trace_sha256','six_sha256','long_sha256']:
                self.assertEqual(records[0][col],records[1][col])
            with np.load(out/f'Edges-{hz}.npz') as data:
                for pair in ['Long','Six']:
                    np.testing.assert_array_equal(data[pair+'B'],data[pair+'Return'])

    def test_native_filter(self):
        self.verify('Filter',compare())

if __name__=='__main__':unittest.main()
