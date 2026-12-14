"""Validate factory, XML, first-step and frequency limit measurements from the archive."""
import csv,gzip,unittest
from collections import Counter
import numpy as np
from campaign import root

out=root/'Parameters/Elements'
def rows(name):
    with (out/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

class Elements(unittest.TestCase):
    def test_inventory(self):
        names={r['name']:r for r in rows('Registrations')}
        self.assertEqual(Counter(r['family'] for r in names.values()),{'element':117,'neuron':67})
        self.assertTrue(all(int(x['build_changes'])==int(x['reset_changes'])==0 for x in names.values()))
        children=rows('Children')
        self.assertEqual(len({r['path'] for r in children}),780)
        for r in children:self.assertEqual(names[r['registration']]['runtime_class'],r['runtime_class'])
        diffs=rows('Differences')
        self.assertEqual(len(diffs),31)
        self.assertEqual(Counter(r['path'] for r in diffs),{r['path']:int(r['changes']) for r in children if int(r['changes'])})
        self.assertEqual(Counter(r['field'] for r in rows('Before')),
                         {'UseLegacyPulsePause':1,'ZeroInitialPotential':32,'SynapticInputMode':52})
        self.assertTrue(all(not r['before_class'] and r['after_value']=='0' for r in rows('Before')))
        with gzip.open(out/'Stages.csv.gz','rt',encoding='utf8') as f:
            data=list(csv.DictReader(f))
        self.assertEqual(len(data),115681)
        self.assertEqual({r['component'] for r in data if '.' not in r['component']},set(names))
        for stage in ['prototype','TakeObject','Build','Reset']:
            props={(r['component'],r['property']):r['value'] for r in data if r['stage']==stage}
            for key in ['NPSynapseBio','NPSynapseBio2']:
                self.assertEqual(float(props[key,'Resistance']),86e6)
            self.assertEqual(float(props['NPExcChannelBio2','Capacity']),2.5e-10)
            self.assertEqual(props['NPulseChannelIaFGrid','UseContinuousReset'],'0')

    def test_projects(self):
        summary=rows('Projects')
        self.assertEqual(sum(int(r['nodes']) for r in summary),847)
        self.assertEqual({r['registration'] for r in summary if int(r['stable_cycles'])!=3},{'NPulseNeuronIaFStdp'})
        self.assertEqual({r['registration'] for r in summary if int(r['not_ready'])},
                         {'NArticleNeuron','NArticleNeuronN01','NArticleNeuron2015','NArticleNeuron2022Table'})
        self.assertEqual(len(rows('Connected')),84)
        for r in rows('Connected'):
            self.assertEqual(r['zero_input_ready'],'1')
            self.assertEqual(int(r['differences']),int(r['stage'].endswith('FirstStep')))
        counts=Counter()
        with gzip.open(out/'Projects.csv.gz','rt',encoding='utf8') as f:
            for r in csv.DictReader(f):
                counts[r['stage']]+=1
                if r['property']=='ready' and r['value']=='0':
                    self.assertTrue(r['component'].startswith('NArticleNeuron') and r['stage'].endswith('FirstStep'))
        self.assertEqual(len(counts),21)
        self.assertEqual(set(counts.values()),{15201})

    def test_override(self):
        direct=rows('Reset-Overrides')
        nested=rows('Nested')
        self.assertEqual(len(direct),252)
        self.assertEqual(len(nested),735)
        for r in direct+nested:
            if 'field' in r and r['field']!='UseContinuousReset':continue
            expected=(r['model'] if r['stage']=='ModelXML' else r['parameters'] or r['model']) or '0'
            self.assertEqual(float(r['value']),float(expected))

    def test_limit(self):
        cases=rows('Limit/Comparison')
        self.assertEqual(len(cases),8)
        for version in ['before','fixed']:
            self.assertEqual(len(rows('Limit/'+version)),16)
            with np.load(out/'Limit'/(version+'.npz')) as archive:
                for r in cases:
                    signal=float(r['input'])
                    cap=float(r['limit_Hz'])
                    freq=min(signal,cap) if version=='fixed' else signal
                    name='Zone'+r['case']
                    self.assertTrue(np.all(archive[name+'.OutputFrequency']==freq))
                    y=archive[name+'.Output'][:,0]
                    self.assertEqual(len(y),2000)
                    self.assertEqual(np.count_nonzero(np.diff(y,prepend=0)>0),int(r[version+'_events']))
                    if version=='fixed':self.assertEqual(float(r['fixed_events']),freq)

    def test_sources(self):
        from zone_sources import inputs
        archived=list(inputs(True))
        self.assertEqual(len(archived),88)
        old=rows('Limit/before-sources')
        new=rows('Limit/fixed-sources')
        self.assertEqual(len(old),264)
        self.assertEqual(len(new),264)
        self.assertEqual(len(set(r['file'] for r in new)),9)
        for x,y in zip(old,new):
            self.assertEqual([x[k] for k in ('file','component','input','active')],[y[k] for k in ('file','component','input','active')])
            file,path,model,params=archived[int(y['index'])]
            self.assertEqual((file,path),(y['file'],y['component']))
            self.assertEqual(int(params.findtext('Parameters/Activity')),int(y['active']))
            for zone in (model,params):
                self.assertEqual(zone.get('Class'),'NPSimpleLTZone')
                self.assertEqual(float(zone.findtext('Parameters/MaxFrequency')),100.)
            active=int(y['active'])
            signal=int(y['input'])
            self.assertEqual(int(x['events']),active*signal)
            self.assertEqual(int(y['events']),active*min(100,signal))
            self.assertEqual(x['level_sha256']==y['level_sha256'],not active or signal<=100)
        self.assertEqual(sum(int(r['active']) for r in new),3*76)
        for signal in [50,100,200]:
            for label in ['before','fixed']:
                with np.load(out/'Limit'/f'{label}-{signal}.npz') as raw:
                    for r in old if label=='before' else new:
                        if int(r['input'])!=signal:continue
                        y=raw['Zone'+r['index']+'.Output'][:,0]
                        self.assertEqual(np.count_nonzero(np.diff(y,prepend=0)>0),int(r['events']))
if __name__=='__main__':unittest.main()
