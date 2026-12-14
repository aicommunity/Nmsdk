"""Cross-check raw runs, profile selection, all spike times, and published markers."""
import unittest
from collections import Counter
from table2022_common import analyze,rows,folder,dest,cfg,pixels,np,hz

class CommonGrid(unittest.TestCase):
    def test_rebuild(self):
        for name,expected,count in zip(['Measurements','Pairs','Summary','Replay','Legacy','Control'],
                analyze(),[440,438,74,3,146,294],strict=True):
            stored=rows(folder/(name+'.csv'))
            self.assertEqual(len(expected),count)
            for x,y in zip(stored,expected,strict=True):
                for value,raw in zip(x.values(),y,strict=True):
                    if raw is None:self.assertEqual(value,'')
                    elif isinstance(raw,(str,bool,np.bool_)):self.assertEqual(value,str(raw))
                    else:np.testing.assert_allclose(float(value),raw,rtol=1e-12,atol=1e-13)

    def test_matrix(self):
        summary=rows(folder/'Summary.csv')
        graphs=rows(dest/'Graphs.csv')
        pairs=rows(folder/'Pairs.csv')
        measurements=rows(folder/'Measurements.csv')
        for p in ['C2','C3']:
            self.assertEqual(Counter(r['group'][:4] for r in summary if r['profile']==p),
                             {'Fig5':2,'Fig6':16,'Fig7':10,'Fig8':8})
        self.assertEqual(len({(r['profile'],r['group'],r['case']) for r in summary}),74)
        for r in summary:
            def match(x):return all(r[k]==x[k] for k in ('group','case','profile'))
            graph=graphs[int(r['graph_row'])-2]
            self.assertTrue(match(graph))
            self.assertEqual(r['digitized'],graph['digitized'])
            self.assertEqual(int(r['Hz']),hz)
            self.assertEqual(r['UseKsi'],str(r['profile'].startswith('C3')))
            self.assertEqual(float(r['Gain']),.3 if r['case']=='CSNM' and r['profile'] in ('C2','C3Swap') else 1.)
            group=pairs[int(r['pair_start'])-2:int(r['pair_end'])-1]
            self.assertTrue(all(match(x) for x in group))
            self.assertEqual(len(group),3 if r['case']=='IaF' else 6)
            self.assertEqual(float(r['max_curve_au']),max(float(x['maximum_au']) for x in group))
            self.assertEqual(r['curve_pass'],str(float(r['max_curve_au'])<=cfg['criteria']['waveform_au']))
            obs=[x for x in measurements if match(x) and x['selected']=='True']
            self.assertEqual(len(obs),3 if r['case']=='IaF' else 4)
            self.assertEqual({x['count'] for x in obs},{r['matlab_count']})
            spikes=[[float(t) for t in x['events_ms'].split(';') if t] for x in obs]
            delta=max((max(t)-min(t) for t in zip(*spikes,strict=True)),default=None)
            self.assertEqual(r['max_event_ms'],'' if delta is None else str(delta))
            for x in obs:
                value=float(x['first_ms' if r['unit']=='ms' else 'peak_au'])
                self.assertEqual(value,float(x['measured']))
                self.assertAlmostEqual((value-float(graph['digitized']))*pixels[r['group'][:4]],float(x['delta_pixels']))

    def test_layers(self):
        from table2022_inputs import read_layers
        records,files=read_layers()
        self.assertEqual(len(files),18)
        self.assertEqual(len(records),656)
        for name,data in [('InputFiles',files),('Inputs',records)]:
            stored=rows(folder/(name+'.csv'))
            self.assertEqual([list(x.values()) for x in stored],[list(map(str,x)) for x in data])

    def test_independent(self):
        records=rows(folder/'Control.csv')
        self.assertEqual(len(records),294)
        self.assertTrue(all(r['count_python']==r['count_other'] for r in records))
        self.assertTrue(all(bool(r['max_event_ms'])==bool(int(r['count_python'])) for r in records))
        self.assertTrue(all(float(r['max_event_ms'])<=.25 for r in records if r['max_event_ms']))

    def test_marker_distance(self):
        observations=rows(folder/'Measurements.csv')
        comparisons=rows(folder/'Markers.csv')
        self.assertEqual(len(comparisons),143)
        self.assertEqual(len({(r['group'],r['case']) for r in comparisons}),36)
        for r in comparisons:
            center=float(r['digitized'])
            scale=pixels[r['group'][:4]]
            x,y=float(r['C2']),float(r['C3'])
            for profile in ['C2','C3']:
                obs=observations[int(r['row_'+profile])-2]
                self.assertEqual(obs['profile'],profile)
                self.assertTrue(all(obs[k]==r[k] for k in ['group','case','implementation','unit','digitized']))
                self.assertEqual(obs['measured'],r[profile])
            self.assertAlmostEqual(float(r['advantage_C2']),abs(y-center)-abs(x-center))
            self.assertAlmostEqual(float(r['margin_pixels']),abs(center-(x+y)/2)*scale)
            for displacement in [-4,0,4]:
                v=center+displacement/scale
                self.assertLess(abs(x-v),abs(y-v))

    def test_controls(self):
        expected={'C2':1,'C2Swap':4,'C3Swap':3,'C3':11}
        for r in rows(folder/'Measurements.csv'):
            if r['case']=='CSNM' and r['selected']=='True':
                self.assertEqual(int(r['count']),expected[r['profile']])

if __name__=='__main__':unittest.main()
