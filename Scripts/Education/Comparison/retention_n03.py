"""Drive the two UNet implementations of Multistate with the seven N03 pulses."""
import sys,json
from pathlib import Path
import multistate as ms
import numpy as np
from retention_cycle import dest

def setup(d,b,hz):
    # Reuse the two-channel N02 wiring, with a train instead of two pulses.
    ms.setup(d,dict(b,source='014',exc=b['exc'][:2]),hz)
    tree=ms.read(d/'Model_00.xml')
    comp=tree.find('Model/Components')
    ms.setp(comp.find('Multi'),MembraneCapacity=b['body_nF']*1e-9,DendriteCapacity=b['dend_nF']*1e-9)
    for part in ('Dendrite1_1','Dendrite1_2','Soma1'):
        for sign in ('Exc','Inh'):
            node=comp.find('NMulti/Components/'+part+'/Components/'+sign+'Channel')
            ms.setp(node,Capacity=(b['body_nF'] if part=='Soma1' else b['dend_nF'])*1e-9)
    ms.midpoint.store_pair(tree,d)

def collect(raw,b,hz):
    assert raw['Multi.Channels'].shape==(10*hz,6)
    expected=np.zeros(10*hz)
    for start in b['exc']:
        i=round(start*hz)
        expected[i:i+hz//1000]=1
    pulse=raw['PGenerator.Output'][:,0]
    assert np.array_equal(expected,pulse),np.flatnonzero(expected!=pulse)[:30]
    assert not raw['Second.Output'].any()
    uid,data=next(ms.inertia.traces(raw,b,hz))
    data.update(second=raw['Second.Output'][:,0],ref_filter_au=raw[uid+'.GeneratorTrace'][:,0],
                ref_level=raw[uid+'.Signal'][:,0],ref_channels=raw[uid+'.Channels'],
                channels=np.column_stack([raw['NMulti.'+tag+'.'+kind+'Channel.Output'][:,0]
                         for kind in ('Exc','Inh') for tag in ('Dendrite1_2','Dendrite1_1','Soma1')]))
    for pre in ('','ref_'):
        data[pre+'distal_au']=.5*data[pre+'channels'][:,[0,1,3,4]].sum(axis=1)
    yield uid,data

def main(base):
    spec=json.loads(ms.protocol.read_text())
    template=spec['batches'][0]
    spec.update(batches=[],stimulus='N03 excitation 5 to 6.8 s, seven 1 ms pulses, no inhibition.',
                signals='Simulink MS_grid_tol port 1, port 3. Native N02 composition and NArticleNeuron variant 4.',
                parameters='N02 Multistate library masks. N03 body and dendrite settings from n03_multistate.m in nF.')
    for block,body,dend in [('Linked',1,1),('Body100',100,1),('Both10',100,10),('Both100',100,100),('Dend100',1,100)]:
        b=ms.deepcopy(template)
        b.update(group='MS_'+block,source='015',mode='MS_grid_tol',stop_s=10.,hz=[8000,16000,32000],
                 exc=[5+.3*i for i in range(7)],body_nF=body,dend_nF=dend)
        c=b['cases'][0]
        c['stimulus'].update(start=5.,pattern_frequency=1/.3,pattern_duration=2.)
        c['properties'].update(MembraneCapacity=body*1e-9,DendriteCapacity=dend*1e-9)
        spec['batches'].append(b)
    dest.mkdir(exist_ok=True,parents=True)
    path=dest/'N03.json'
    path.write_bytes((json.dumps(spec,indent=2)+'\n').encode())
    ms.inertia.run(base.resolve(),path,dest,setup,collect)

if __name__=='__main__':main(Path(sys.argv[1]))
