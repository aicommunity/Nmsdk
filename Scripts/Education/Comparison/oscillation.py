"""Two reciprocal pairs in N02/OscillationSystem, assembled via UNet."""
from pacemaker import *
out=root/'Results/Oscillation'
protocol=root/'Experiments/Oscillation.json'

def design():
    template=json.loads(inertia.protocol.read_text())['batches']
    proto=next(b['cases'][0] for b in template if b['group']=='SizeD3')
    cases=[]
    for uid,ns,sites,sources in [('SixA',6,[2,1],['PGenerator','SixB']),('SixB',6,[2],['SixA']),
        ('LongA',1,[1,2,-4],['PGenerator','LongB','LongB']),('LongB',1,[3,-4],['LongA','LongA'])]:
        c=deepcopy(proto)
        c.pop('site')
        label='Size6 Cell' if ns==6 else 'Long Dendite Cell ModGen(FBC)'
        c.update(id=uid,cell=label+('1' if uid.endswith('B') else ''),Ns=ns,sites=sites,sources=sources)
        c['stimulus'].update(start=.15,frequency=.05)
        c['properties'].update(FeedbackCoefficient=.7 if ns==6 else 2.,InhibitionCoeff=2. if ns==6 else 1.)
        cases.append(c)
    spec=dict(revision='38938b6858dd26b4492f1f8e1c2b08bcbcd611a0',source='N02 Typical neuron model activity tests/OscillationSystem.mdl',
        parameters='Size6 Cell and Long Dendite Cell ModGen(FBC) in NeuroModelerLibrary.mdl. C2/C3, Simple Membrane and Synapse masks, LTZone. Sites counted from tip, -4 inhibits the soma. Nsyn in the template allocates one excitatory synapse per segment, actual reference Nsyn equals len(sites).',
        initial='Ionic and generator integrators zero, relay off. Potentials dimensionless. Times in seconds. One 1 ms pulse beginning at 0.15 s.',
        signals='MATLAB port 1 relay, port 3 sum over soma. PulseLib S4 and NArticleNeuron RK4 connected by sampled levels, A before B. Explicit reverse edge carries the previous level.',
        criteria='Times relative to actual front. Equal counts, first onset within 0.25 ms, frequency (inverse mean interval) within 1%. Peak tolerance 0.0005 for mean potential.',
        batches=[dict(group='Pairs',kind='coupled',source='012',mode='A',stop_s=1.,hz=[8000,16000,32000,64000,128000],repeat=2,cases=cases)])
    protocol.write_text(json.dumps(spec,indent=2)+'\n')

def prepare(d,b,hz):
    assemble(d,b['group'],hz,b['cases'],'C2')
    tree=read(d/'Model_00.xml')
    comp=tree.find('Model/Components')
    links=tree.find('Model/Links')
    for row in list(links):
        if row.find('Item').text=='PGenerator':
            for dest in row.findall('Connector'):
                if dest.text!='Recorder':row.remove(dest)
    def connect(src,prop,dst,slot):
        row=next((x for x in links if x.find('Item').text==src and x.find('Item').get('Name')==prop),None)
        if row is None:
            row=xml.SubElement(links,'elem',Type='ULink')
            xml.SubElement(row,'Item',Type='ULinkSide',Name=prop,Index='-1').text=src
        xml.SubElement(row,'Connector',Type='ULinkSide',Name=slot,Index='-1').text=dst
    def record(src,prop):connect(src,prop,'Recorder','InputMatrixData')
    def mux(name,before):
        obj=xml.Element(name,Class='UMDMatrixDoubleMux')
        xml.SubElement(obj,'Parameters')
        xml.SubElement(obj,'Components')
        setp(obj,Mode=1)
        comp.insert(comp.index(before),obj)
        return obj
    for c in b['cases']:
        uid=c['id'];native='N'+uid
        ref=comp.find(uid)
        setp(ref,Nsyn=len(c['sites']))
        item=xml.SubElement(ref.find('Parameters'),'SynapseSites',Type='simplevector',Size=str(len(c['sites'])),elemType='int',PType='257',IoType='33')
        item.text=' '.join(map(str,c['sites']))
        join=mux('Mux'+uid,ref)
        for site,src in zip(c['sites'],c['sources']):
            seg='Dendrite1_'+str(4-abs(site)) if abs(site)<4 else 'Soma1'
            target=native+'.'+seg+('.InhSynapse1' if site<0 else '.ExcSynapse1')
            stim=src=='PGenerator'
            connect(src if stim else 'N'+src+'.LTZone','Output',target,'Input')
            prop='Output' if stim else 'Signal'
            if site<0:
                # The same presynaptic signal drives two different synapses.
                # Use a scalar pass-through for the second input of the mux.
                dup=mux('Copy'+uid,join)
                connect(src,prop,dup.tag,'InputMatrixData')
                src,prop=dup.tag,'OutputMatrixData'
            connect(src,prop,join.tag,'InputMatrixData')
            record(target,'Output')
        connect(join.tag,'OutputMatrixData',uid,'Input')
        record(join.tag,'OutputMatrixData')
        record(uid,'Signal')
        record(uid,'GeneratorTrace')
        for j in range(1,c['Ns']+1):
            for sign in ['Exc','Inh']:record(f'{native}.Soma{j}.{sign}Channel','Output')
    comp.set('Size',str(len(comp)))
    midpoint.configure(tree,b,hz,4,align_delay=True)
    midpoint.store_pair(tree,d)

def traces(raw,b,hz):
    pulse=raw['PGenerator.Output'][:,0]
    assert np.array_equal(np.flatnonzero(pulse),np.arange(round(.15*hz),round(.151*hz)))
    for c,(uid,data) in zip(b['cases'],inertia.traces(raw,b,hz)):
        u=raw['Mux'+uid+'.OutputMatrixData']
        assert u.shape==(len(pulse),len(c['sites']))
        for i,src in enumerate(c['sources']):
            level=pulse if src=='PGenerator' else raw[src+'.Signal'][:,0]
            if src.endswith('B'):level=np.r_[0,level[:-1]]
            assert np.array_equal(level,u[:,i]),(uid,i,src,np.flatnonzero(level!=u[:,i])[:3])
        data.update(ref_inputs=u,ref_filter_au=raw[uid+'.GeneratorTrace'][:,0],ref_level=raw[uid+'.Signal'][:,0],
            body_au=sum(raw[f'N{uid}.Soma{j}.{s}Channel.Output'][:,0] for j in range(1,c['Ns']+1) for s in ('Exc','Inh'))/c['Ns'])
        for site in c['sites']:
            seg='Dendrite1_'+str(4-abs(site)) if abs(site)<4 else 'Soma1'
            target='N'+uid+'.'+seg+('.InhSynapse1' if site<0 else '.ExcSynapse1')
            data['conductance_'+str(site)]=raw[target+'.Output'][:,0]
        print(uid,int(data['ref_event'].sum()),sum(data['on_s']>=0),flush=True)
        yield uid,data

if __name__=='__main__':
    if sys.argv[1]=='design':design()
    else:inertia.run(Path(sys.argv[1]).resolve(),protocol,out,prepare,traces)
