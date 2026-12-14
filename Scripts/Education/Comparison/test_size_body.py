import unittest
from size_body import compare, read, folder, out, old, np, digest, gzip
from model_selection import anchors

class SizeBodyTest(unittest.TestCase):
    def test_tables(self):
        results,pairs=compare()
        for name,rows in [('Comparison',results),('Pairs',pairs)]:
            self.assertEqual([[str(v) if v is not None else '' for v in x] for x in rows],
                             [list(x.values())[:-1] for x in read(folder+name)])
        for tol,hz,expected in [(False,8000,0),(False,32000,0),(True,8000,3),(True,32000,20)]:
            group=[r for r in results if ('tol' in r[0])==tol and r[3]==hz]
            self.assertEqual(len(group),20)
            self.assertEqual(sum(r[4] for r in group),93)
            self.assertTrue(all(r[-1] and r[6]<=1 for r in group))
            self.assertEqual(sum(r[-2] for r in group),expected)

    def test_unchanged_cpp(self):
        prev={(r['group'],r['cell'],r['Hz'],r['trial']):r for r in read('Results/Inertia/Repeat')}
        rows=read(folder+'Repeat')
        self.assertEqual(len(rows),80)
        for r in rows:
            key=r['group'],r['cell'],r['Hz'],r['trial']
            file='-'.join(key[:3])+'.npz'
            with np.load(old.out/file) as prior,np.load(out/file) as replay:
                self.assertEqual(old.checksum(prior),prev[key]['numeric_sha256'])
                for k in prior:np.testing.assert_array_equal(prior[k],replay[k])
                self.assertEqual(replay['parts_au'].shape[1],int(r['cell'][1:]))

    def test_matlab_exports(self):
        rows=read(folder+'MATLAB/Repeat')
        self.assertEqual(len(rows),144)
        self.assertEqual(sum(bool(x['original_sha256']) for x in rows),52)
        for r in rows:
            file=out/'MATLAB'/r['mode']/r['file']
            if r['file'].startswith('b'):
                sha=old.hashlib.sha256(gzip.decompress(file.with_suffix('.csv.gz').read_bytes())).hexdigest()
            else:sha=digest(file)
            self.assertEqual(sha,r['run1_sha256'])
            if r['file']!='settings.csv':self.assertEqual(sha,r['run2_sha256'])
            if r['original_sha256']:self.assertEqual(sha,r['original_sha256'])
            if r['mode'].endswith('_tol') and r['file'] in ('masks.csv','treatment.csv'):
                self.assertEqual(sha,digest(file.parent.parent/r['mode'][:-4]/r['file']))

    def test_previous_events(self):
        cases={(r['group'],r['case']):r for r in anchors()}
        for r in read(folder+'Pairs'):
            if r['Hz']!='32000' or 'tol' in r['series']:continue
            ref=cases[r['group'],r['cell']]
            col={'MP':'matlab_native_ms','MA':'matlab_reference_ms','PA':'native_reference_ms'}[r['pair']]
            self.assertEqual(r['count_left'],ref['matlab_n'])
            self.assertAlmostEqual(float(r['event_ms']),float(ref[col]),delta=2e-6)

if __name__=='__main__':unittest.main()
