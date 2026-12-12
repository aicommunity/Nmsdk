"""N01 v0.1. PulseLib calculates the two branches as independent UNet components."""
import gzip
from campaign import assemble,exe,table,root,sys,load,save,read,np,Path,xml,deepcopy,setp,hashlib,json
from buffered import capture
from matlab_results import Run,events,compare
spec=root/'Experiments/N01.json'
folder=root/'Results/N01'
def design():
    batches=[]
    for group,idx,hz,end,frequency,duration,items in [
        ('SimpleNeuronTest',5,[4000,8000,16000,32000],.4,2.5,0,[(1,1,'')]),
        ('NeuronSizeActivity',3,[8000],1.,2.5,.6,[(1,1,''),(1,3,' - 03'),(1,4,' - 2'),(1,5,' - 02')]),
        ('LargeNeuron',3,[8000],1.,2.5,.6,[(2,1,''),(2,4,' - 2')]),
        ('PresynapticInhibition',4,[8000],1.,20.,.5,[(1,1,''),(2,1,''),(1,4,''),(2,4,'')])]:
        cases=[]
        for n,port,suffix in items:
            k=2. if idx==4 else 1.
            cell='Small' if n==1 else 'Large'
            name=cell+'  NewNeuron v0.1'+suffix
            if idx==4:name=cell+' PresynInh'+(' ' if n==1 else '  ')+'NewNeuron v0.'+('2' if port==4 else '1')
            params=dict(ModelVariant=2,UseGeneratorInertia=True,GeneratorTimeConstant=.005,
                        PositiveRestPotential=100.,NegativeRestPotential=-100.,ThresholdOn=10.,
                        ThresholdOff=0.,FeedbackResistance=1.,FeedbackCoefficient=100.,
                        SynapseResistance=1.,MembraneResistance=1.,MembraneCapacity=.1,
                        SecretionTC=.001,DissociationTC=.1,UseAveragePotential=True,
                        UsePresynapticInhibition=True,InhibitionCoeff=k)
            cases.append(dict(id=cell+str(port),Ns=n,Nd=4,Nsyn=1,Mode=0,Gain=1,properties=params,clipped=True,
                 matlab_cell=name,matlab_port=1 if idx==5 else 2,site={1:1,2:2,3:4,4:5,5:3}[port],
                 stimulus=dict(start=.04,width=.001,frequency=frequency,pattern_s=duration)))
        batches.append(dict(group=group,matlab_index=idx,stop_s=end,hz=hz,repeat=2,cases=cases))
    spec.write_text(json.dumps(dict(source='NeuroMatlab 38938b6 N01 / Simple Cells and Neuron Elements v0.1',
        publication='CEUR 1452, figure 6 (SimpleNeuronTest candidate)',
        units='Original dimensionless range +/-100. Time in seconds. R and C are native MDL scale.',
        origin='Masks and connections of the named MDL cells. Normalize the binary levels only by 100. Observed generator potential retains the native scale.',
        initial='All integrators zero',topology='1 -> 2, mean(2,3) -> 4 -> 5, optional independent soma 6',
        measurement='From first input edge. Detect actual level edges and localized events.',
        batches=batches),indent=2)+'\n',encoding='utf8')

def prepare(d,b,hz):
    assemble(d,b['group'],hz,b['cases'],'C2')
    tree=read(d/'Model_00.xml')
    comp=tree.find('Model/Components')
    links=tree.find('Model/Links')
    def connect(src,prop,dst,slot):
        row=next((x for x in links if x.find('Item').text==src and x.find('Item').get('Name')==prop),None)
        if row is None:
            row=xml.SubElement(links,'elem',Type='ULink')
            xml.SubElement(row,'Item',Type='ULinkSide',Name=prop,Index='-1').text=src
        xml.SubElement(row,'Connector',Type='ULinkSide',Name=slot,Index='-1').text=dst
    pulse=b['cases'][0]['stimulus']
    # Preserve the exact MDL onset on the integration grid. Rdk's wall
    # clock has integer microseconds, even when 1/hz is fractional.
    delay=round(hz*pulse['start'])*(1000000//hz)*1e-6
    gen=comp.find('PGenerator')
    setp(gen,Delay=delay)
    if pulse['pattern_s']:
        trigger=deepcopy(gen)
        trigger.tag='StartPattern'
        setp(trigger,Frequency=.05,Coord='2 32 0')
        comp.insert(0,trigger)
        gen.set('Class','NPulseGeneratorTransit')
        setp(gen,Delay=0.,UseTransitSignal=False,UsePatternOutput=True,
             PatternDuration=pulse['pattern_s'],PatternFrequency=pulse['frequency'])
        connect('StartPattern','Output','PGenerator','Input')
    for row in list(links):
        for slot in row.findall('Connector'):
            if slot.get('Name')=='ChannelInputs' or (slot.get('Name')=='Input' and 'Synapse' in slot.text):row.remove(slot)
        if len(row)==1:links.remove(row)
    for c in b['cases']:
        uid=c['id'];top='N'+uid
        # Manual graph. Automatic linear construction would also connect
        # segment 2 to the independently driven side branch 3.
        setp(comp.find(top),StructureBuildMode=0)
        comp.find(uid).set('Class','NArticleNeuronN01')
        item=xml.SubElement(comp.find(uid+'/Parameters'),'SynapseSites',Type='simplevector',Size='1',elemType='int',PType='257',IoType='33')
        item.text=str(c['site'])
        for prop in ['GeneratorTrace','Signal','Channels','Conductance','Transmitter']:
            connect(uid,prop,'Recorder','InputMatrixData')
        tags=['Dendrite1_4','Dendrite1_3','Dendrite1_2','Dendrite1_1','Soma1','Soma2']
        for j,up in enumerate([[],[0],[],[1,2],[3],[]][:4+c['Ns']]):
            part=comp.find(top+'/Components/'+tags[j])
            path=top+'.'+tags[j]
            for sign,src in [('Exc','NegGenerator'),('Inh','PosGenerator')]:
                kind=sign+'Channel'
                setp(part,**{kind+'ClassName':'NPulseChannelV01'})
                ch=part.find('Components/'+kind)
                ch.set('Class','NPulseChannelV01')
                setp(ch,UseAveragePotential=True)
                origins=[top+'.'+tags[q]+'.'+kind for q in up] or [top+'.'+src]
                for origin in origins:connect(origin,'Output',path+'.'+kind,'ChannelInputs')
                connect(path+'.'+kind,'Output','Recorder','InputMatrixData')
        syn=top+'.'+tags[c['site']-1]+'.ExcSynapse1'
        connect('PGenerator','Output',syn,'Input')
        connect(syn,'Output','Recorder','InputMatrixData')
    links.set('Size',str(len(links)))
    comp.set('Size',str(len(comp)))
    save(d/'Model_00.xml',tree)
    tree.tag='SaveProperties'
    tree.find('Model').remove(links)
    save(d/'Parameters_00.xml',tree)

def signals(d,c,hz,stop):
    m=load(d,'PGenerator.Output')
    assert len(m)==round(stop*hz)
    t=(m[:,0]+1)/hz
    onset=events(t,m[:,2])-1/hz
    start=onset[0];t=t-start
    assert abs(start-.04)<=1.01/hz and np.allclose(onset-start,np.arange(len(onset))/c['stimulus']['frequency'])
    assert len(onset)==(10 if c['stimulus']['frequency']==20 else 2 if stop==1 else 1)
    assert np.count_nonzero(m[:,2])==len(onset)*hz//1000
    uid=c['id'];top='N'+uid
    def a(name):return load(d,name)[:,2:]
    v=a(uid+'.Output')
    labels=['clock_s','relative_end_s','input','native_filter_au','native_level','reference_filter_au','reference_level','event','offset_s','reference_body_au','rho']
    values=[m[:,1],t,m[:,2],a(top+'.LTZone.OutputPotential')[:,0],a(top+'.LTZone.Output')[:,0],
            a(uid+'.GeneratorTrace')[:,0],a(uid+'.Signal')[:,0],v[:,1],v[:,2],v[:,0],a(uid+'.Transmitter')[:,0]]
    tags=['Dendrite1_4','Dendrite1_3','Dendrite1_2','Dendrite1_1','Soma1','Soma2']
    syn=top+'.'+tags[c['site']-1]+'.ExcSynapse1'
    values.extend([a(syn+'.Output')[:,0],a(uid+'.Conductance')[:,c['site']-1]])
    labels.extend(['native_g','reference_g'])
    ion=a(uid+'.Channels')
    for j,tag in enumerate(tags[:4+c['Ns']]):
        for k,sign in enumerate(['Exc','Inh']):
            labels.extend([tag+'_'+sign,tag+'_ref_'+sign])
            values.extend([a(top+'.'+tag+'.'+sign+'Channel.Output')[:,0],ion[:,k*(4+c['Ns'])+j]])
    x=np.column_stack(values)
    assert np.isfinite(x).all() and max(x[:,11])>0 and max(x[:,12])>0
    return x,labels

def run(base,matlab,select):
    folder.mkdir(exist_ok=True,parents=True)
    records=[];repeat=[];peaks=[]
    for b in json.loads(spec.read_text())['batches']:
        group=b['group']
        if select and group not in select:continue
        model=Run(matlab/f"{b['matlab_index']:03d}",'A',0)
        tx,amplitude=model.read('Two-output Pulse Generator')
        onset=events(tx,amplitude,50.)
        for hz in b['hz']:
            for trial in range(1,3):
                d=base/group/f'{hz}-{trial}'
                marker=d/'done.json'
                if not marker.exists():
                    if d.exists():raise RuntimeError('Incomplete run: '+str(d))
                    prepare(d,b,hz)
                    capture(exe,d,round(hz*b['stop_s']))
                checksums={'exe':hashlib.sha256(exe.read_bytes()).hexdigest(),'batch':b}
                for c in b['cases']:
                    x,labels=signals(d,c,hz,b['stop_s'])
                    uid=c['id']
                    checksums[uid]=hashlib.sha256(x.tobytes()).hexdigest()
                    repeat.append([group,uid,hz,trial,checksums[uid]])
                    if trial!=1:continue
                    a,t=x[:,4],x[:,1]
                    flag=x[:,7]>0
                    tm,out=model.read(c['matlab_cell'],c['matlab_port'])
                    ev=events(tm,out,50)-onset[0]
                    if b['matlab_index']==5:
                        u,w=model.read(c['matlab_cell'],3)
                        ongrid=np.interp(t,u-onset[0],w)
                    for impl,v,col in [('PulseLib',events(t,a),3),('NArticleNeuron',t[flag]-1/hz+x[flag,8],5)]:
                        assert len(v) and v[0]>0
                        records.append(compare(model.key,group,uid,onset[0],hz,impl,ev,v))
                        if b['matlab_index']==5:
                            err=x[:,col]-ongrid
                            peaks.append([group,hz,impl,x[:,col].min(),x[:,col].max(),max(abs(err)),np.sqrt(np.mean(err**2))])
                    print(group,hz,uid,len(ev),len(events(t,a)),int(flag.sum()),records[-1][10],flush=True)
                    with (folder/f'{group}-{uid}-{hz}.csv.gz').open('wb') as fh:
                        with gzip.GzipFile(filename='',fileobj=fh,mode='wb',mtime=0) as z:
                            np.savetxt(z,x,fmt='%.17g',delimiter=',',header=','.join(labels),comments='')
                if marker.exists():assert checksums==json.loads(marker.read_text())
                else:marker.write_text(json.dumps(checksums))
                if trial==1:first=checksums
                else:assert checksums==first
    if not select:
        table('Results/N01/Comparison','series model cell matlab_front_s cpp_Hz implementation matlab_count cpp_count matlab_first_ms cpp_first_ms delta_first_ms matlab_ISI_Hz cpp_ISI_Hz delta_frequency_pct max_event_delta_ms matlab_events_ms cpp_events_ms',records)
        table('Results/N01/Repeat','group case Hz trial sha256_numeric',repeat)
        table('Results/N01/Filter','group Hz implementation min_au max_au max_abs_au rms_au',peaks)

if __name__=='__main__':
    if sys.argv[1]=='design':design()
    else:run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3:])
