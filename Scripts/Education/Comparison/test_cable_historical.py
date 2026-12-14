"""Verify historical grid limits, the XML switch, repeats and trace coverage."""
from cable_historical import channels,read,samples,root,target,np
from collections import Counter
import csv

def rows(path):
    with (root/path).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def verify():
    life=rows('Parameters/Cable-Lifecycle.csv')
    assert len(life)==96
    stages=['ModelXML','Parameters','Build','Reset','FirstStep']
    expected=['opened']+[(f'cycle{i}_' if i else '')+stage for i in range(4) for stage in stages]
    for cell in ['NPulseNeuronCable','NPulseNeuronCableMulti']:
        for profile in ['factory','default','override']:
            items=[r for r in life if r['component']==cell+'.Soma1.ExcChannel' and r['profile']==profile]
            assert [r['stage'] for r in items]==(['constructor','Default','prototype','TakeObject','Build','Reset']
                                                 if profile=='factory' else expected)
            for r in items:
                assert r['property']=='ContinuousCable'
                assert int(r['value'])==int(profile=='override' and r['stage']!='ModelXML')
    saved=rows(target+'/Reload.csv')
    assert len(saved)==48
    assert {(r['variant'],float(r['length_m']),int(r['cycle']),r['file'],r['cell']) for r in saved}=={
        (version,length,cycle,file,name) for version in ('reset','continuous') for length in (3e-5,2e-4)
        for cycle in (1,2,3) for file in ('Model_00.xml','Parameters_00.xml') for name in ('CableNeuron3','CableNeuron')}
    data=rows(target+'/Historical.csv')
    runs=rows(target+'/Historical-Runs.csv')
    assert len(data)==267 and len(runs)==66
    lookup={(r['project'],r['path']):r for r in data}
    counts=Counter()
    for path in (samples/'CableModel').glob('*/Model_00.xml'):
        items=channels(read(path))
        if not items:continue
        name=path.parent.name
        def array(version):
            with np.load(root/target/'Historical'/(name+'-'+version+'.npz')) as f:return dict(f)
        old,rest,final=map(array,['before','rest','updated'])
        assert set(old)==set(rest)==set(final)=={'tick','clock','PGenerator.Output'}|{k+'.Output' for k in items}
        assert np.array_equal(old['tick'][:,0],np.arange(60))
        assert np.allclose(old['clock'][:,0],np.arange(1,61)/2000,rtol=0,atol=1e-14)
        for k in ('tick','clock','PGenerator.Output'):
            assert np.array_equal(old[k],rest[k]) and np.array_equal(old[k],final[k])
        log={r['version']:r for r in runs if r['project']==name}
        assert len(log)==3
        for key,(active,length,dx,valid) in items.items():
            r=lookup.pop((name,key))
            assert (active,valid)==(r['active']=='True',r['valid_grid']=='True')
            assert (length,dx)==(float(r['length_m']),float(r['dx_m']))
            a,b,c=[arr[key+'.Output'][:,0] for arr in (old,rest,final)]
            assert a.shape==b.shape==c.shape==(60,)
            assert np.count_nonzero(a!=b)==int(r['rest_changed_rows'])
            assert np.count_nonzero(a!=c)==int(r['changed_rows'])
            if valid:assert np.array_equal(a,c),(name,key)
            counts[active,valid,np.count_nonzero(a!=b),np.count_nonzero(a!=c)]+=1
    assert not lookup
    print(counts)

if __name__=='__main__':verify()
