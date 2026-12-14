"""N03 mixed capacitances and N05 return pathways from pinned author models."""
from campaign import assemble,exe,table,root,sys,load,save,read,np,Path,xml,deepcopy,setp,hashlib,json
from buffered import capture
from historical import spec as sizespec
import gzip

spec=root/'Experiments/legacy-networks.json'
def design():
    batches=[]
    common=json.loads(sizespec.read_text())['batches'][0]['cases'][0]['properties']
    def case(name,n,d,stim,**changes):
        return dict(id=name,Ns=n,Nd=d,Nsyn=1,Mode=0,Gain=1,properties={**common,**changes},
                    stimulus=stim,clipped=True)
    for f in [20,50]:
        stim=dict(start=.15,width=.001,frequency=f)
        for k in [0,2,1]:
            cs=[case('Motor',3,3,stim,FeedbackCoefficient=1.),case('Renshaw',1,0,stim)]
            batches.append(dict(group=f'N05F{f}K{k}',source='N05',stop_s=1.,hz=([4000,8000,16000,32000] if f==50 else [4000,8000]),repeat=2,
                           frequency=f,motor_ksi=.2,return_ksi=k,cases=cs))
    for interval in [.3,.15,.6]:
        stim=dict(start=5.,width=.001,frequency=1/interval)
        cs=[]
        for name,cd,csoma in [('Fast',1e-9,1e-9),('Mixed',1e-9,1e-7),('Slow',1e-7,1e-7)]:
            cs.append(case(name,1,1,stim,DendriteCapacity=cd,MembraneCapacity=csoma,ThresholdOn=.00001,
                           UsePresynapticInhibition=False))
        batches.append(dict(group=f'N03T{round(interval*1000)}',source='N03',stop_s=10.,hz=[2000,4000],
                            repeat=2,interval_s=interval,active_s=2.,cases=cs))
    spec.write_text(json.dumps(dict(sources=['MN_Renshow_system.mdl','PulseNeuronMembraneCapacityTest.mdl',
        'NeuroModelerLibrary.mdl'],revision='38938b6858dd26b4492f1f8e1c2b08bcbcd611a0',
        units=dict(time='s',potential='dimensionless',electrical_parameters='SI'),
        origin='Mask values and LinkData. N05 20 Hz both loops, 50 Hz article challenge, K0 disconnects the return. N03 300 ms MDL, 150/600 ms and Fast controls. Fcn input unconnected on stimulating synapses, zero assumed.',
        initial='resting contributions +/-1 and zero mediator, off relay and zero filter',
        observations='actual input, motor and Renshaw levels, filter, soma mean, spike onsets, N03 dendritic potential and conductance',
        measurement='rising edge of native level, reference localized events, relative to the first recorded input',
        batches=batches),indent=2)+'\n',encoding='utf8')

def prepare(folder,b,hz):
    assemble(folder,b['group'],hz,b['cases'],'C2')
    tree=read(folder/'Model_00.xml')
    comp=tree.find('Model/Components')
    links=tree.find('Model/Links')
    def connect(src,prop,dst,slot):
        row=next((x for x in links if x.find('Item').text==src and x.find('Item').get('Name')==prop),None)
        if row is None:
            row=xml.SubElement(links,'elem',Type='ULink')
            xml.SubElement(row,'Item',Type='ULinkSide',Name=prop,Index='-1').text=src
        xml.SubElement(row,'Connector',Type='ULinkSide',Name=slot,Index='-1').text=dst
    def record(src,prop='Output'):connect(src,prop,'Recorder','InputMatrixData')
    def vector(cell,name,typ,values):
        entry=xml.SubElement(comp.find(cell+'/Parameters'),name,Type='simplevector',Size=str(len(values)),
                             elemType=typ,PType='257',IoType='33')
        entry.text=' '.join(map(str,values))
    for c in b['cases']:
        uid=c['id']
        record(uid,'Signal')
        record(uid,'Conductance')
        record(uid,'Channels')
        for s in ['Exc','Inh']:
            for j in range(1,c['Ns']+1):record(f'N{uid}.Soma{j}.{s}Channel')
            if c['Nd']:
                record(f'N{uid}.Dendrite1_{c["Nd"]}.{s}Channel')
                record(f'N{uid}.Dendrite1_{c["Nd"]}.{s}Synapse1')
    if b['source']=='N05':
        k=b['return_ksi']
        for target in list(links.find("elem[Item='PGenerator']")):
            if target.text in ('Renshaw','NRenshaw.Soma1.ExcSynapse1'):
                links.find("elem[Item='PGenerator']").remove(target)
        connect('Motor','Signal','Renshaw','Input')
        connect('NMotor.LTZone','Output','NRenshaw.Soma1.ExcSynapse1','Input')
        k0=b['motor_ksi']
        motor=comp.find('NMotor/Components/Dendrite1_3/Components')
        setp(motor.find('ExcSynapse1'),InhibitionCoeff=k0)
        if k:
            setp(comp.find('Motor'),Nsyn=2)
            vector('Motor','SynapseSites','int',[1,-1])
            connect('Renshaw','Signal','Motor','ReturnInput')
            connect('NRenshaw.LTZone','Output','NMotor.Dendrite1_3.InhSynapse1','Input')
            setp(motor.find('InhSynapse1'),InhibitionCoeff=float(k))
        vector('Motor','MaskInhibitionCoefficients','double',[k0,float(k)] if k else [k0])
    else:
        trigger=deepcopy(comp.find('PGenerator'))
        trigger.tag='StartPattern'
        setp(trigger,Frequency=.05,Coord='2 24 0')
        comp.insert(0,trigger)
        gen=comp.find('PGenerator')
        gen.set('Class','NPulseGeneratorTransit')
        setp(gen,Delay=0.,UseTransitSignal=False,UsePatternOutput=True,
             PatternDuration=b['active_s'],PatternFrequency=1/b['interval_s'])
        connect('StartPattern','Output','PGenerator','Input')
    links.set('Size',str(len(links)))
    comp.set('Size',str(len(comp)))
    save(folder/'Model_00.xml',tree)
    tree.tag='SaveProperties'
    tree.find('Model').remove(links)
    save(folder/'Parameters_00.xml',tree)

def summarize(folder,b,hz):
    x=load(folder,'PGenerator.Output')
    assert len(x)==round(hz*b['stop_s'])
    def v(src):
        a=load(folder,src)
        assert np.array_equal(a[:,:2],x[:,:2]) and np.isfinite(a).all()
        return a[:,2:]
    def rising(level):return np.flatnonzero((level>0) & np.r_[True,level[:-1]<=0])
    edges=rising(x[:,2])
    expected=np.arange(.15,1,1/b['frequency']) if b['source']=='N05' else np.arange(5,7,b['interval_s'])
    # Rdk schedules the initial delay on its microsecond clock. The
    # pulse period and model integration use integer calculation steps.
    assert len(edges)==len(expected) and abs(x[edges[0],1]-expected[0])<2.1/hz
    assert np.allclose((edges-edges[0])/hz,expected-expected[0],rtol=0,atol=1.1/hz),(edges/hz,expected)
    assert np.count_nonzero(x[:,2])==len(edges)*(hz//1000) and x[:,2].max()==1
    t=(x[:,0]-edges[0]+1)/hz
    data=[x[:,1],t,x[:,2]];labels=['clock_end_s','end_from_edge_s','input']
    rows=[]
    for c in b['cases']:
        uid=c['id'];n=c['Ns'];d=c['Nd']
        ref=v(uid+'.Output')
        ion=v(uid+'.Channels')
        assert ion.shape[1]==2*(n+d)
        potential=sum(v(f'N{uid}.Soma{j}.{s}Channel.Output')[:,0] for j in range(1,n+1) for s in ('Exc','Inh'))/n
        add={'body_au':potential,'filter_au':v('N'+uid+'.LTZone.OutputPotential')[:,0],
             'relay':v('N'+uid+'.LTZone.Output')[:,0],'ref_body_au':ref[:,0],
             'ref_event':ref[:,1],'ref_offset_s':ref[:,2],'ref_level':v(uid+'.Signal')[:,0]}
        if d:
            gr=v(uid+'.Conductance')
            add['dendrite_au']=sum(v(f'N{uid}.Dendrite1_{d}.{s}Channel.Output')[:,0] for s in ('Exc','Inh'))
            add['ref_dendrite_au']=ion[:,0]+ion[:,d+n]
            for i,s in enumerate(['Exc','Inh']):
                add[s+'_S']=v(f'N{uid}.Dendrite1_{d}.{s}Synapse1.Output')[:,0]
                add['ref_'+s+'_S']=gr[:,i*(d+n)]
            if uid=='Motor':
                assert gr[:,0].max()>0 and gr[:,0].max()<6.401e-9,gr[:,0].max()
                if b['return_ksi']:assert gr[:,n+d].max()>0 and add['Inh_S'].max()>0
            if uid=='Mixed':
                assert np.max(np.abs(ion[:,0]-v('Slow.Channels')[:,0]))>1.e-4
        labels.extend(uid+'_'+s for s in add)
        data.extend(add.values())
        on=ref[:,1]>0
        for impl,ev,body,lev in [('PulseLib',t[rising(add['relay'])],potential,add['relay']),
                 ('NArticleNeuron',t[on]-1/hz+ref[on,2],ref[:,0],add['ref_level'])]:
            assert np.all(ev>=0) and np.all(np.diff(ev)>0)
            active=t>0
            peak=body[active].max()
            rows.append([b['group'],hz,impl,uid,len(edges),len(ev),len(ev)/len(edges),
                      ev[0]*1000 if len(ev) else None,1/np.diff(ev).mean() if len(ev)>1 else None,
                      peak,t[active][body[active].argmax()]*1000,body[-1],float(lev[active].mean()),
                      ';'.join('%.11g'%q for q in ev*1000)])
    return np.column_stack(data),labels,rows

def run(base,selected):
    rows=[];repeats=[]
    out=root/'Results/Legacy-Networks'
    out.mkdir(parents=True,exist_ok=True)
    for b in json.loads(spec.read_text())['batches']:
        group=b['group']
        if selected and group not in selected:continue
        for hz in b['hz']:
            for trial in range(1,b['repeat']+1):
                folder=base/group/f'{hz}-{trial}'
                marker=folder/'checked.json'
                if not marker.exists():
                    if folder.exists():raise RuntimeError('Incomplete run: '+str(folder))
                    prepare(folder,b,hz)
                    capture(exe,folder,round(hz*b['stop_s']))
                x,names,obs=summarize(folder,b,hz)
                digest=hashlib.sha256(x.tobytes()).hexdigest()
                stamp=dict(data=digest,binary=hashlib.sha256(exe.read_bytes()).hexdigest(),batch=b)
                if marker.exists():
                    completed=json.loads(marker.read_text())
                    assert hz in completed['batch']['hz']
                    completed['batch']['hz']=b['hz']
                    assert stamp==completed
                else:marker.write_text(json.dumps(stamp))
                repeats.append([group,hz,trial,digest])
                if trial==1:
                    first=x;rows.extend(obs)
                else:assert np.array_equal(first,x)
                print(group,hz,trial,[q[5] for q in obs],flush=True)
            with (out/f'{group}-{hz}.csv.gz').open('wb') as fh:
                with gzip.GzipFile(filename='',fileobj=fh,mode='wb',mtime=0) as z:
                    np.savetxt(z,x,fmt='%.17g',delimiter=',',header=','.join(names),comments='')
    if not selected:
        table('Results/Legacy-Networks/Measurements','group Hz implementation cell inputs count count_per_input first_ms ISI_Hz peak_au peak_ms end_au duty events_ms',rows)
        table('Results/Legacy-Networks/Repeat','group Hz trial sha256_numeric',repeats)
if __name__=='__main__':
    if sys.argv[1]=='design':design()
    else:run(Path(sys.argv[1]).resolve(),sys.argv[2:])
