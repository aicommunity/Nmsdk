"""Autonomous N02 activity. Compare the nine connected visual ports of PacemakerCells."""
from copy import deepcopy
from campaign import assemble,exe,table,root,sys,read,np,Path,xml,setp,json,csv
from matlab_results import digest,events,Run,compare
import n02_frequency as freq
import inertia,midpoint

out=root/'Results/Pacemaker'
protocol=root/'Experiments/Pacemaker.json'

def design():
    template=next(b['cases'][0] for b in json.loads(inertia.protocol.read_text())['batches'] if b['group']=='SizeD3')
    cases=[]
    for uid,label,ns,depth in [
            ('P11','Pacemaker1-1 Cell',1,0),('Copy11','Pacemaker1-1 Cell1',1,0),
            ('P12','Pacemaker1-2 Cell',1,1),('P13','Pacemaker1-3 Cell',1,2),('P14','Pacemaker1-4 Cell',1,3),
            ('P2','Pacemaker2 Cell',2,0),('P3','Pacemaker3 Cell',3,0),('P4','Pacemaker4 Cell',4,0),
            ('Slow','Slow Pacemaker Cell',1,0)]:
        c=deepcopy(template)
        c.update(id=uid,cell=label,Ns=ns)
        c['stimulus']['start']=10.5
        c['properties'].update(NegativeRestPotential=-.99,FeedbackCoefficient=[1.7,1.2,1.,.9][ns-1],
            SomaResistance=1.e8 if uid=='Slow' else 0.,AdditionalSomaNegativeOffset=-.01 if ns>1 else 0.,
            DendriteFeedbackDepth=depth)
        cases.append(c)
    spec=dict(revision='38938b6858dd26b4492f1f8e1c2b08bcbcd611a0',source='N02 Typical neuron model activity tests/PacemakerCells.mdl',
        parameters='NeuroModelerLibrary.mdl / Pacemaker Cells / cell name: C2,C3 and subsequent constant pairs, Simple Membrane ARm/ERm, ACm/ECm, feedback resistances, Synapse mask, LTZone NM,T,FB,IT. Depth counts proximal dendrite feedback links. SomaResistance=0 inherits MembraneResistance.',
        stimulus='Four observed generator outputs identically zero over [0,0.5]. One silent scalar input in C++ replaces all silent synapses with zero initial transmitter. Generator start outside window.',
        initial='Ionic and generator integrators zero, relay off. Potentials dimensionless. Times in seconds.',
        signals='MATLAB Visual port 2 is 1 when firing and filtered potential otherwise. C++ channels, generator, relay levels and event times.',
        criteria='Absolute times from start. Equal counts, first onset within 0.25 ms, frequency (inverse mean interval) within 1%. Compare filtered potential when all relays are low. No time alignment.',
        batches=[dict(kind='autonomous',source='013',group=group,mode='A',stop_s=.5,hz=[8000,16000,32000],repeat=2,cases=subset)
                 for group,subset in [('PaceDepth',cases[:5]),('PaceSize',cases[5:])]])
    protocol.write_text(json.dumps(spec,indent=2)+'\n')

def prepare(d,b,hz,automatic=False,additive=False):
    assemble(d,b['group'],hz,b['cases'],'C2',detail=True)
    tree=read(d/'Model_00.xml')
    midpoint.configure(tree,b,hz,4)
    comp=tree.find('Model/Components')
    links=tree.find('Model/Links')
    def connect(src,prop,dst,slot):
        row=xml.SubElement(links,'elem',Type='ULink')
        xml.SubElement(row,'Item',Type='ULinkSide',Name=prop,Index='-1').text=src
        xml.SubElement(row,'Connector',Type='ULinkSide',Name=slot,Index='-1').text=dst
        return row
    for c in b['cases']:
        uid=c['id'];n='N'+uid
        p=c['properties']
        parts=comp.find(n+'/Components')
        connect(uid,'GeneratorTrace','Recorder','InputMatrixData')
        row=links.find("elem[Item='"+n+".LTZone']")
        assert row.find('Item').get('Name')=='Output'
        for i in range(1,p['DendriteFeedbackDepth']+1):
            xml.SubElement(row,'Connector',Type='ULinkSide',Name='InputFeedbackSignal',Index='-1').text=n+'.Dendrite1_'+str(i)
        if p['SomaResistance']:
            r=p['SomaResistance']
            for kind in ('ExcChannel','InhChannel'):
                setp(parts.find('Soma1/Components/'+kind),Resistance=r,RestingResistance=r)
        if c['Ns']>1:
            # Automatic structure creation reconnects the distal generator to all
            # soma sections without a dendrite, averaging it with our second source.
            if not (automatic or additive):setp(comp.find(n),StructureBuildMode=0)
            node=deepcopy(parts.find('NegGenerator'))
            node.tag='Rest'+uid
            setp(node,Amplitude=(0 if additive else p['NegativeRestPotential'])+p['AdditionalSomaNegativeOffset'])
            comp.insert(0,node)
            src=links.find("elem[Item='"+n+".NegGenerator']")
            for dest in list(src.findall('Connector')):
                if '.Soma' in dest.text:
                    if additive:
                        tag=dest.text.split('.')[1]
                        setp(parts.find(tag+'/Components/ExcChannel'),UseAveragePotential=False)
                    else:src.remove(dest)
                    connect(node.tag,'Output',dest.text,'ChannelInputs')
            assert len(src.findall('Connector'))==(c['Ns'] if additive else 1)
    comp.set('Size',str(len(comp)))
    links.set('Size',str(len(links)))
    midpoint.store_pair(tree,d)

def traces(raw,b,hz):
    assert not raw['PGenerator.Output'].any()
    for c,(uid,data) in zip(b['cases'],inertia.traces(raw,b,hz)):
        assert c['id']==uid
        tags=['Dendrite1_3','Dendrite1_2','Dendrite1_1']+['Soma'+str(i+1) for i in range(c['Ns'])]
        data.update(ref_filter_au=raw[uid+'.GeneratorTrace'][:,0],ref_level=raw[uid+'.Signal'][:,0],
            ref_channels=raw[uid+'.Channels'],channels=np.column_stack([
                raw['N'+uid+'.'+tag+'.'+kind+'Channel.Output'][:,0] for kind in ('Exc','Inh') for tag in tags]))
        assert data['channels'].shape==data['ref_channels'].shape
        assert data['ref_event'].sum()>0 and (data['on_s']>=0).any(),uid
        yield uid,data

if __name__=='__main__':
    if sys.argv[1]=='design':design()
    elif sys.argv[1]=='additive':
        base=Path(sys.argv[2]).resolve()
        base.mkdir(exist_ok=True,parents=True)
        spec=json.loads(protocol.read_text())
        spec['batches']=spec['batches'][1:]
        path=base/'additive.json'
        path.write_text(json.dumps(spec))
        inertia.run(base,path,out/'Additive',lambda d,b,h:prepare(d,b,h,additive=True),traces)
    elif sys.argv[1]=='automatic':
        base=Path(sys.argv[2]).resolve()
        inertia.run(base,protocol,out/'Automatic',lambda d,b,h:prepare(d,b,h,True),traces)
    else:inertia.run(Path(sys.argv[1]).resolve(),protocol,out,prepare,traces)
