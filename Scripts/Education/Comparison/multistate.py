"""N02 multistate segment. Two excitations and zero, one or two inhibitory pulses."""
from coupling import *
import coupling

out=root/'Results/Multistate'
protocol=root/'Experiments/Multistate.json'

def design():
    spec=json.loads(coupling.protocol.read_text())
    original=spec['batches'][0]
    assert original['source']=='014'
    spec.update(batches=[],stimulus='1 ms, unit amplitude. Positive and inhibitory fronts in seconds, verified at both inputs.',
                signals='N02 port 2 visual relay > 0.5 and port 3 mean potential of the coupled sections, dimensionless.')
    for i,mode in enumerate(('hold','once','twice')):
        b=deepcopy(original)
        b.update(group='Reset_'+mode,mode='Reset_'+mode+'_tol',stop_s=.7,exc=[.15,.35],inh=[.25,.45][:i])
        c=b['cases'][0]
        c.pop('second_s')
        c['stimulus'].update(pattern_frequency=5.,pattern_duration=.3)
        spec['batches'].append(b)
    protocol.write_bytes((json.dumps(spec,indent=2)+'\n').encode())

def setup(d,b,hz):
    prepare(d,b,hz)
    tree=read(d/'Model_00.xml')
    comp=tree.find('Model/Components')
    links=tree.find('Model/Links')
    for tag,fronts in [('PGenerator',b['exc']),('Second',b['inh'])]:
        gen=comp.find(tag)
        if not fronts:
            setp(gen,Amplitude=0.)
        elif len(fronts)==2:
            trigger=deepcopy(gen)
            trigger.tag=tag+'Start'
            comp.insert(0,trigger)
            gen.set('Class','NPulseGeneratorTransit')
            s=b['cases'][0]['stimulus']
            setp(gen,Frequency=0.,Delay=0.,UseTransitSignal=False,UsePatternOutput=True,
                 PatternDuration=round(hz*s['pattern_duration'])*(1000000//hz)*1e-6,
                 PatternFrequency=s['pattern_frequency'])
            link=xml.SubElement(links,'elem',Type='ULink')
            xml.SubElement(link,'Item',Type='ULinkSide',Name='Output',Index='-1').text=trigger.tag
            xml.SubElement(link,'Connector',Type='ULinkSide',Name='Input',Index='-1').text=tag
    comp.set('Size',str(len(comp)))
    links.set('Size',str(len(links)))
    midpoint.store_pair(tree,d)

def collect(raw,b,hz):
    assert raw['Multi.Channels'].shape==(round(.7*hz),6), 'Diagnostic console must support ModelVariant 4'
    for key,fronts in [('PGenerator.Output',b['exc']),('Second.Output',b['inh'])]:
        y=raw[key][:,0]
        expected=np.zeros_like(y)
        for t in fronts:expected[round(t*hz):round(t*hz)+hz//1000]=1
        assert np.array_equal(y,expected),(key,np.flatnonzero(y)[:48],np.flatnonzero(expected))
    # Reuse the same channel order as N02, with the extended input protocol.
    uid,d=next(inertia.traces(raw,b,hz))
    d.update(second=raw['Second.Output'][:,0],ref_filter_au=raw[uid+'.GeneratorTrace'][:,0],
             ref_level=raw[uid+'.Signal'][:,0],ref_channels=raw[uid+'.Channels'],
             channels=np.column_stack([raw['NMulti.'+tag+'.'+kind+'Channel.Output'][:,0]
                     for kind in ('Exc','Inh') for tag in ('Dendrite1_2','Dendrite1_1','Soma1')]))
    for pre in ('','ref_'):
        d[pre+'distal_au']=.5*d[pre+'channels'][:,[0,1,3,4]].sum(axis=1)
    yield uid,d

if __name__=='__main__':
    design()
    inertia.run(Path(sys.argv[1]).resolve(),protocol,out,setup,collect)
