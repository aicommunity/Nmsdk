"""Validate the archived Table2022 experiment without launching any model."""
import unittest
from table2022_results import *

class TestTable2022(unittest.TestCase):
    def test_runs(self):
        self.assertEqual(len(matlab()),152)
        records=rows(dest/'CppRuns.csv')
        self.assertEqual(len(records),90)
        for b in batches:
            for hz in cfg['rates_Hz']:
                group=b['group']
                logs=[r for r in records if r['group']==group and int(r['Hz'])==hz]
                self.assertEqual([r['trial'] for r in logs],['1','2'])
                with np.load(dest/'Cpp'/f'{group}-{hz}.npz') as raw:
                    data=dict(raw)
                self.assertEqual({r['sha256'] for r in logs},{digest(data)})
                self.assertEqual({int(r['signals']) for r in logs},{len(data)})
                self.assertEqual(len(data['clock']),round(hz*b['stop_s']))
                self.assertTrue(all(np.isfinite(v).all() for v in data.values()))

    def test_factors(self):
        graphs=rows(dest/'Graphs.csv')
        self.assertEqual(len(graphs),74)
        self.assertEqual({r['profile']:int(r['events']) for r in graphs if r['case']=='CSNM'},
                         dict(C2=1,C2Swap=4,C3Swap=3,C3=11))
        for fig,lim in zip(cfg['figures'],[.00005,.0007,.001,.14]):
            def error(k):
                return max(abs(float(r['delta'])) for r in graphs
                           if r['profile']==k and r['group'].startswith('Fig'+str(fig)))
            self.assertLess(error('C2'),lim)
            self.assertGreater(error('C3'),lim*10)
        self.assertEqual(len(rows(dest/'Factors.csv')),120)
        self.assertEqual(len(rows(dest/'Comparison.csv')),5460)
        self.assertEqual(len(rows(dest/'Measurements.csv')),2200)
        self.assertEqual(len(rows(dest/'Summary.csv')),20)

    def test_convergence(self):
        replay=rows(dest/'Replay.csv')
        self.assertEqual(len(replay),180)
        self.assertTrue(all(r['pulse_equal']==r['reference_equal']=='True' for r in replay))
        passed={(r['profile'],int(r['Hz'])):(int(r['response']),int(r['both']))
                for r in rows(dest/'Summary.csv') if r['method']=='Midpoint'}
        for hz in [16000,32000]:
            self.assertEqual(passed['C2',hz],(36,36))
        self.assertEqual(passed['C3',32000],(36,31))
        gaps=[r for r in rows(dest/'Gaps.csv') if r['profile']=='C3' and r['Hz']=='32000'
              and int(r['excess_samples'])>0]
        self.assertEqual({r['case'] for r in gaps},{'IaF','S1D1','S1D2','S1D3','S2D3'})
        for r in gaps:
            self.assertLessEqual(float(r['max_before_last_au']),cfg['criteria']['waveform_au'])

    def test_refinement(self):
        from table2022_fine import out,subset,rates
        runs=rows(out/'Runs.csv')
        self.assertEqual(len(runs),12)
        for hz in rates:
            for b in subset():
                group=b['group']
                logs=[r for r in runs if int(r['Hz'])==hz and r['group']==group]
                self.assertEqual([r['trial'] for r in logs],['1','2'])
                with np.load(out/f'{group}-{hz}.npz') as raw:
                    self.assertEqual({r['sha256'] for r in logs},{digest(dict(raw))})
        comparisons=rows(out/'Pairs.csv')
        self.assertEqual(len(comparisons),7*(4*6+3))
        for hz in rates:
            sample=[r for r in comparisons if int(r['Hz'])==hz]
            self.assertTrue(all(r['response_pass']=='True' for r in sample))
            failed={r['case'] for r in sample if r['waveform_pass']=='False'}
            self.assertEqual(failed,set() if hz==64000 else {'IaF'})
        controls=rows(out/'Feedback.csv')
        self.assertEqual(len(controls),28)
        for r in controls:
            if int(r['Hz'])>=32000:
                self.assertLess(float(r['residual_max_au']),5e-6)
        resets=rows(out/'Reset.csv')
        self.assertEqual(len(resets),21)
        for r in resets:
            self.assertLess(float(r['reconstruction_au']),1e-12)

    def test_continuous_reset(self):
        from table2022_reset import folder,rates
        logs=rows(folder/'Runs.csv')
        self.assertEqual(len(logs),14)
        for hz in rates:
            with np.load(folder/f'{hz}.npz') as raw:
                data=dict(raw)
            records=[r for r in logs if int(r['Hz'])==hz]
            self.assertEqual([r['trial'] for r in records],['1','2'])
            self.assertEqual({r['sha256'] for r in records},{digest(data)})
            for tag,count in [('C2',1),('C3',3)]:
                prefix='M'+tag+'_IaF.'
                state=data[prefix+'Soma1.ExcChannel.ResetEvents']
                self.assertEqual(state.shape,(hz//5,4))
                self.assertTrue(np.array_equal(state[:,3],data[prefix+'LTZone.OutputPotential'][:,0]))
                self.assertEqual(sum(state[:,2]),count)
                times=state[state[:,2]>0,0]
                self.assertTrue(np.all((times>=0)&(times<=1/hz)))
        records=rows(folder/'Pairs.csv')
        self.assertEqual(len(records),84)
        for r in records:
            if r['left'] in ['MATLAB','Article'] and r['right']=='Continuous':
                if r['profile']=='C3' and r['Hz']=='2000':
                    self.assertEqual(r['waveform_pass'],'False')
                else:
                    self.assertEqual(r['waveform_pass'], 'True')
                    self.assertEqual(r['response_pass'], 'True')
        self.assertEqual(len(rows(folder/'Legacy.csv')),36)
        self.assertEqual(len(rows(folder/'Reload.csv')),24)
        release=rows(folder/'Release-Signals.csv')
        self.assertEqual(len(release),4)
        self.assertTrue(all(float(r['max_difference'])==0 for r in release))

    def test_reload(self):
        records=rows(dest/'Reload.csv')
        self.assertEqual(len(records),2220)
        for cycle in '123':
            for file in ('Model_00.xml','Parameters_00.xml'):
                observed={(r['group'],r['name'],int(r['inhibition']),float(r['gain'])) for r in records
                          if r['cycle']==cycle and r['file']==file}
                self.assertEqual(observed,{(b['group'],p+c['id'],int(c['id'].startswith('C3')),c['Gain'])
                                           for b in batches for c in settings(b) for p in ['','N','B','M','T']})

    def test_independent(self):
        passive=rows(dest/'Passive.csv')
        self.assertEqual(len(passive),52)
        with np.load(dest/'Passive.npz') as data:
            self.assertEqual(len(data.files),52)
            for r in passive:
                u=data['_'.join(r[k] for k in ('group','profile','case'))]
                self.assertEqual(len(u),3200)
                self.assertAlmostEqual(u.max(),float(r['peak_au']),places=12)
                self.assertLess(float(r['quadrature_au']),1e-10)
        with np.load(dest/'Independent.npz') as data:
            self.assertEqual(len(data.files),44)
            for r in rows(dest/'Events.csv'):
                base='_'.join(r[k] for k in ('group','profile','case'))
                ev=data[base+'_events_ms']
                self.assertTrue(np.all(np.diff(ev)>0))
                self.assertEqual(len(ev),int(r['count_python']))
                self.assertEqual(len(data[base+'_potential']),3200)
                self.assertAlmostEqual(ev[0],float(r['first_python_ms']),places=10)
                self.assertLess(float(r['quadrature_ms']),1e-7)

if __name__=='__main__':unittest.main()
