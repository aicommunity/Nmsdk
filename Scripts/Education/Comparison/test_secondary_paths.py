"""Check reconstructed historical source paths and isolate later evidence."""
import unittest
from secondary_paths import read,refs,resolve,review,Counter

class HistoricalPaths(unittest.TestCase):
    def test_rebuild(self):
        data=[resolve(r) for r in refs.values()]
        for name,results in [('Secondary-Paths',data),('Secondary-Path-Review',review(data))]:
            self.assertEqual([list(r.values()) for r in read(name)], [list(map(str,row)) for row in results])

    def test_coverage(self):
        def key(r):return tuple(r[k] for k in ('commit','side','cmake','tree_commit','name'))
        paths=read('Secondary-Paths')
        self.assertEqual(len(paths),136)
        src=read('Secondary-References')
        self.assertEqual({key(r) for r in paths},{key(r) for r in src if r['candidates']!='1'})
        for row in paths:
            if row['candidates']=='0' or not row['blob']:continue
            found=[r for r in src if key(r)==key(row) and r['source']==row['path'] and r['blob']==row['blob']]
            self.assertEqual(len(found),1)
        self.assertEqual(Counter(r['status'] for r in paths),dict(exact=45,generated=75,directory=1,
            absent=11,**{'exclude-absent':2,'both-absent':1,'standalone-path':1}))

    def test_distinct_revisions(self):
        records=read('Secondary-Path-Review')
        self.assertEqual(Counter(r['relation'] for r in records),{'added-later':10,'removed-earlier':1,'at-pin':13})
        self.assertTrue(all(int(r['lines'])>0 and int(r['count'])==0 for r in records))
        for r in read('Secondary-Paths'):
            if r['relation']:
                self.assertFalse(r['blob'])
                self.assertTrue(r['evidence_blob'])
                if r['relation']!='generator':self.assertNotEqual(r['revision'],r['evidence_revision'])

if __name__=='__main__':unittest.main()
