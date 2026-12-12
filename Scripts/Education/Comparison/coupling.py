"""Special N02 membranes. Native ionic paths are independent UNet connections."""
from pacemaker import *
from pacemaker_results import relay_events
out=root/'Results/Coupling'
protocol=root/'Experiments/Coupling.json'

def design():
    batches=[]
    proto=next(b['cases'][0] for b in json.loads(inertia.protocol.read_text())['batches'] if b['group']=='SizeD3')
    for group,source,stop,start,variants in [
        ('Multistate','014',.4,.15,[('Multi','Multistate Membrane Cell',2,True,None)]),
        ('Electric','006',1.,.2,[('Chem','Electric Simple2 Cell2',1,True,None),
            ('Direct','Electric Simple2 Cell',1,False,'PGenerator'),
            ('Driver','Electric Simple2 Cell1',1,True,'Receiver'),
            ('Receiver','Electric Simple Cell3',0,False,'Driver')])]:
        cases=[]
        for uid,cell,nd,chem,other in variants:
            c=deepcopy(proto)
            c.pop('site')
            c.update(id=uid,cell=cell,Nd=nd,chemical=chem,electric=other)
            c['stimulus'].update(start=start,frequency=.05 if source=='014' else 5.)
            c['properties'].update(ModelVariant=4 if source=='014' else 5)
            if source=='014':c.update(sites=[2,-2],second_s=.25)
            cases.append(c)
        batches.append(dict(group=group,kind='coupling',source=source,mode='A',stop_s=stop,
            hz=[8000,16000,32000],repeat=2,cases=cases))
    spec=dict(revision='38938b6858dd26b4492f1f8e1c2b08bcbcd611a0',batches=batches,
        parameters='NeuroModelerLibrary.mdl: LTZone and Synapse masks, Simple Membrane and Multistate Membrane wiring. Nsyn=1 per native site, explicit sites [2,-2] in Multistate. Positive and negative electric ports are averaged with their respective constant sources. Missing input is zero.',
        initial='Ionic and generator integrators zero, relay off. Potentials dimensionless. Times in seconds.',
        stimulus='014: two 1 ms pulses at .15 and .25 s. 006: three 1 ms pulses at .2, .4 and .6 s. The nominal .8 s edge has duration below 1e-12 s in ode45 and is excluded in discrete time.',
        signals='014 port 2 visual relay and port 3 distal sum. 006 ports 1 relay, 3 soma, 4 and 5 separate electrical outputs where connected. Native S4 sequential connections. Reference RK4 inside each component, previous return sample between instances.',
        criteria='Times relative to actual front. Equal counts, first onset within 0.25 ms, frequency (inverse mean interval) within 1%. Peak tolerance 0.0005.')
    protocol.write_text(json.dumps(spec,indent=2)+'\n')

def prepare(d,b,hz):
    assemble(d,b['group'],hz,b['cases'],'C2',detail=True)
    tree=read(d/'Model_00.xml')
    comp=tree.find('Model/Components')
    links=tree.find('Model/Links')
    midpoint.configure(tree,b,hz,4,align_delay=True)
    multi=b['source']=='014'
    for row in list(links):
        for target in list(row.findall('Connector')):
            if (multi and target.get('Name')=='ChannelInputs') or (row.find('Item').text=='PGenerator' and target.text!='Recorder'):
                row.remove(target)
        if len(row)==1:links.remove(row)
    def connect(src,prop,dst,slot):
        row=next((x for x in links if x.find('Item').text==src and x.find('Item').get('Name')==prop),None)
        if row is None:
            row=xml.SubElement(links,'elem',Type='ULink')
            xml.SubElement(row,'Item',Type='ULinkSide',Name=prop,Index='-1').text=src
        xml.SubElement(row,'Connector',Type='ULinkSide',Name=slot,Index='-1').text=dst
    def record(src,prop):connect(src,prop,'Recorder','InputMatrixData')
    gen=comp.find('PGenerator')
    start=deepcopy(gen)
    tick=(1000000//hz)*1e-6
    if multi:
        start.tag='Second'
        setp(start,Delay=(round(hz*.25)-.1)*tick)
        record(start.tag,'Output')
    else:
        start.tag='StartPattern'
        setp(start,Frequency=.05)
        gen.set('Class','NPulseGeneratorTransit')
        setp(gen,Frequency=0.,UseTransitSignal=False,UsePatternOutput=True,
             PatternDuration=round(hz*.5)*tick,PatternFrequency=5.)
        connect(start.tag,'Output','PGenerator','Input')
        zero=deepcopy(comp.find('N'+b['cases'][0]['id']+'/Components/NegGenerator'))
        zero.tag='Zero'
        setp(zero,Amplitude=0.)
        comp.insert(0,zero)
    comp.insert(0,start)
    def tip(uid):
        return 'N'+uid+('.Soma1' if uid=='Receiver' else '.Dendrite1_1')
    for c in b['cases']:
        uid=c['id'];n='N'+uid
        src='PGenerator' if c['chemical'] else 'Zero'
        connect(src,'Output',uid,'Input')
        connect(src,'Output',tip(uid)+'.ExcSynapse1','Input')
        record(uid,'GeneratorTrace')
        if multi:
            setp(comp.find(n),StructureBuildMode=0)
            ref=comp.find(uid)
            setp(ref,Nsyn=2)
            v=xml.SubElement(ref.find('Parameters'),'SynapseSites',Type='simplevector',Size='2',elemType='int',PType='257',IoType='33')
            v.text='2 -2'
            connect('Second','Output',uid,'ReturnInput')
            connect('Second','Output',tip(uid)+'.InhSynapse1','Input')
            parts=comp.find(n+'/Components')
            for tag,other in [('Dendrite1_2','Dendrite1_1'),('Dendrite1_1','Dendrite1_2'),('Soma1',None)]:
                for kind,opposite in [('Exc','Inh'),('Inh','Exc')]:
                    ch=kind+'Channel'
                    block=parts.find(tag+'/Components/'+ch)
                    setp(block,UseAveragePotential=other is None,UpstreamSegment=other is None)
                    if other:
                        path=n+'.NegGenerator' if kind=='Exc' else n+'.PosGenerator'
                        sign=opposite if tag=='Dendrite1_2' else kind
                        origins=[path,n+'.'+other+'.'+sign+'Channel']
                    else:origins=[n+'.Dendrite1_'+idx+'.'+ch for idx in ['1','2']]
                    for origin in origins:connect(origin,'Output',n+'.'+tag+'.'+ch,'ChannelInputs')
        else:
            for sign,kind in [('Negative','Exc'),('Positive','Inh')]:
                other=c['electric']
                if other in ['Driver','Receiver']:
                    connect(other,sign+'Output',uid,sign+'Input')
                    origin=tip(other)+'.'+kind+'Channel'
                else:
                    origin='PGenerator' if sign=='Positive' and other else 'Zero'
                    connect(origin,'Output',uid,sign+'Input')
                connect(origin,'Output',tip(uid)+'.'+kind+'Channel','ChannelInputs')
                block=comp.find(n+'/Components/'+tip(uid).split('.')[-1]+'/Components/'+kind+'Channel')
                setp(block,UseAveragePotential=True,UpstreamSegment=False)
                record(uid,sign+'Output')
    comp.set('Size',str(len(comp)))
    links.set('Size',str(len(links)))
    midpoint.store_pair(tree,d)

def traces(raw,b,hz):
    pulse=raw['PGenerator.Output'][:,0]
    multi=b['source']=='014'
    def check(v,starts):
        expected=np.concatenate([np.arange(round(t*hz),round(t*hz)+hz//1000) for t in starts])
        assert np.array_equal(np.flatnonzero(v),expected) and v.max()==1,(starts,events(np.arange(len(v))/hz,v))
    check(pulse,[.15] if multi else [.2,.4,.6])
    for c,(uid,data) in zip(b['cases'],inertia.traces(raw,b,hz)):
        tags=['Dendrite1_'+str(i) for i in range(c['Nd'],0,-1)]+['Soma1']
        data.update(ref_filter_au=raw[uid+'.GeneratorTrace'][:,0],ref_level=raw[uid+'.Signal'][:,0],
            ref_channels=raw[uid+'.Channels'],channels=np.column_stack([
                raw['N'+uid+'.'+tag+'.'+kind+'Channel.Output'][:,0] for kind in ('Exc','Inh') for tag in tags]))
        data['body_au']=data['channels'][:,[len(tags)-1,-1]].sum(axis=1)
        if multi:
            data['second']=raw['Second.Output'][:,0]
            check(data['second'],[.25])
            for pre in ('','ref_'):
                data[pre+'distal_au']=.5*data[pre+'channels'][:,[0,1,3,4]].sum(axis=1)
        else:
            for idx,sign in enumerate(['Negative','Positive']):
                assert np.array_equal(raw[uid+'.'+sign+'Output'][:,0],data['ref_channels'][:,idx*len(tags)])
        a,r=relay_events(data,hz)
        print(hz,uid,len(a),len(r),a[:1],r[:1],flush=True)
        yield uid,data

def check_reloaded(base):
    rows=[]
    for name in ['N02Electric','N02Inputs','N02Multi']:
        for file in ('Model_00.xml','Parameters_00.xml'):
            def params(p):
                t=read(p/file)
                fields={'UseAveragePotential','UpstreamSegment','ModelVariant','ZeroInitialChannels','InhibitionCoeff','UseClippedInhibition'}
                return {e.getroottree().getpath(e):float(e.text) for e in t.iter() if e.tag in fields}
            initial=params(base/'Inputs'/name)
            final=params(base/name)
            assert initial and all(final.get(k)==v for k,v in initial.items())
            rows.extend([[name,file,k,v,final[k]] for k,v in initial.items()])
    table('Results/Coupling/Reloaded','project file property initial reloaded',rows)

if __name__=='__main__':
    if sys.argv[1]=='design':design()
    else:inertia.run(Path(sys.argv[1]).resolve(),protocol,out,prepare,traces)
