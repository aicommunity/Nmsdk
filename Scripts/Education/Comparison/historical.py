"""N02 / CEUR 2015. Generate and run isolated single-site challenges sequentially."""
import gzip, os
from buffered import capture
from campaign import assemble, execute, exe, load, np, Path, read, save, xml, table, root, json, hashlib, sys

spec=root/'Experiments/size-2015.json'
sizes={1:1.7,2:1.2,3:1.,4:.9,6:.7}
rates=[2000,4000,8000,16000,32000]

def design():
    batches=[]
    for d,constant in [(3,False),(3,True),(2,False),(1,False),(0,False)]:
        cases=[]
        for n,fb in sizes.items():
            params=dict(ModelVariant=1,UseGeneratorInertia=True,GeneratorTimeConstant=.005,
                        PositiveRestPotential=1.,NegativeRestPotential=-1.,ThresholdOn=.001,
                        ThresholdOff=0.,FeedbackResistance=1e8,FeedbackCoefficient=1.7 if constant else fb,
                        SynapseResistance=1e8,MembraneResistance=1e7,MembraneCapacity=1e-9,
                        SecretionTC=.001,DissociationTC=.01,UseAveragePotential=True,
                        UsePresynapticInhibition=True,InhibitionCoeff=2.)
            cases.append(dict(id='L'+str(n),Ns=n,Nd=d,Nsyn=1,Mode=0,Gain=1,properties=params,
                              stimulus=dict(start=.5,width=.001,frequency=1,amplitude=1)))
        batches.append(dict(group='SizeD'+str(d)+('Fixed' if constant else ''),cases=cases,
                            frequency_hz=rates if d==3 and not constant else [8000],
                            stop_s=.8,repeat=2))
    clipped=json.loads(json.dumps(batches[0]))
    clipped['group']='SizeD3Clip'
    for c in clipped['cases']:c['clipped']=True
    batches.append(clipped)
    spec.write_text(json.dumps(dict(publication='CEUR 1452 paper 1, figures 6 and 7',
        source='NeuroMatlab 38938b6858dd26b4492f1f8e1c2b08bcbcd611a0, N02/MultiSizeCells.mdl, NeuroModelerLibrary.mdl',
        design='Isolate one input site per run. D is the number of segments from that site to the soma. Fixed holds FB at 1.7.',
        origin='Mask values except experimental site isolation, rest initialization, integration settings, constant FB control and inherited UseKsi on for L6 (mask line 19527).',
        initial='opposite contributions at rest, filter and transmitter zero',
        units=dict(potential='dimensionless',time='s',electrical_parameters='SI'),
        signals=['input','mean soma potential','native filter','output levels','event offset'],
        rule='Count positive edges for PulseLib, localized events for NArticleNeuron, from actual input through end. Report intervals separately.',
        figure7b_counts=[7,5,4,3,2],figure7a_hz=[106,75.8,60.6,45.5,30.3],
        figure6_x=[272,315,356,395,434,475,523,586],figure6_stimulus_x=201,
        figure6_ms_per_px=400/(842-129),batches=batches),indent=2)+'\n',encoding='utf8')

def prepare(folder,b,hz):
    assemble(folder,b['group'],hz,b['cases'],'C2')
    file=folder/'Model_00.xml'
    model=read(file)
    links=model.find('Model/Links')
    def record(src,prop):
        item=next((x for x in links if x.find('Item').text==src and x.find('Item').get('Name')==prop),None)
        if item is None:
            item=xml.SubElement(links,'elem',Type='ULink')
            xml.SubElement(item,'Item',Type='ULinkSide',Index='-1',Name=prop).text=src
        xml.SubElement(item,'Connector',Type='ULinkSide',Index='-1',Name='InputMatrixData').text='Recorder'
    for c in b['cases']:
        record(c['id'],'Signal')
        for part in range(1,c['Ns']+1):
            for sign in ['Exc','Inh']:
                record('N%s.Soma%d.%sChannel'%(c['id'],part,sign),'Output')
    links.set('Size',str(len(links)))
    save(file,model)

def series(folder,c,hz,stop):
    x=load(folder,'PGenerator.Output')
    assert len(x)==round(stop*hz) and np.array_equal(x[:,0],np.arange(len(x)))
    high=np.flatnonzero(x[:,2]>0)
    assert np.array_equal(high,np.arange(high[0],high[0]+hz//1000)),high[:4]
    assert np.all(x[high,2]==1)
    t=(x[:,0]-high[0]+1)/hz
    def a(name):
        values=load(folder,name)
        assert np.array_equal(values[:,:2],x[:,:2]) and np.isfinite(values).all()
        return values[:,2:]
    uid=c['id']
    soma=sum(a('N%s.Soma%d.%sChannel.Output'%(uid,j,s))[:,0]
             for j in range(1,c['Ns']+1) for s in ['Exc','Inh'])/c['Ns']
    return np.column_stack([x[:,1],t,x[:,2],soma,a('N'+uid+'.LTZone.OutputPotential')[:,0],
                            a('N'+uid+'.LTZone.Output')[:,0],a(uid+'.Output'),a(uid+'.Signal')[:,0]])

def events(x,hz):
    hi=x[:,5]>0
    rising=hi & ~np.r_[False,hi[:-1]]
    on=x[:,7]>0
    return x[rising,1],x[on,1]-1/hz+x[on,8]

def runs(base):
    mode=os.environ.get('NM_CAPTURE','buffered')
    for b in json.loads(spec.read_text())['batches']:
        group=b['group']
        if mode=='production' and group!='SizeD3':continue
        for hz in b['frequency_hz']:
            if mode=='production' and hz!=2000:continue
            for trial in range(1,b['repeat']+1):
                folder=base/group/f'{hz}-{trial}'
                done=folder/'verified.json'
                config=hashlib.sha256(json.dumps(b,sort_keys=True).encode()+exe.read_bytes()).hexdigest()
                if done.exists():
                    assert json.loads(done.read_text())['config']==config
                    continue
                if folder.exists():raise RuntimeError('Incomplete run: '+str(folder))
                prepare(folder,b,hz)
                if mode=='buffered':capture(exe,folder,round(hz*b['stop_s']))
                elif mode=='steps':
                    execute(exe,folder,[],folder/'console.log',dict(os.environ,NMSDK_EDUCATION_STEPS=str(round(hz*b['stop_s']))))
                else:execute(exe,folder,['-s','-t',str(b['stop_s']),'-S','-x'],folder/'console.log')
                hashes={'config':config}
                counts=[]
                for c in b['cases']:
                    x=series(folder,c,hz,b['stop_s'])
                    hashes[c['id']]=hashlib.sha256(x.tobytes()).hexdigest()
                    counts.append([len(e) for e in events(x,hz)])
                if trial>1:assert hashes==json.loads((folder.parent/f'{hz}-1'/'verified.json').read_text())
                done.write_text(json.dumps(hashes))
                print(group,hz,trial,counts,flush=True)

if __name__=='__main__':
    if sys.argv[1]=='design':design()
    elif sys.argv[1]=='run':runs(Path(sys.argv[2]).resolve())

def report(base,control):
    specdata=json.loads(spec.read_text())
    out=root/'Results/2015'
    out.mkdir(exist_ok=True,parents=True)
    records=[];convergence=[];pair=[];repeat=[];masks=[];points={}
    for b in specdata['batches']:
        group=b['group']
        for c in b['cases']:
            uid=c['id'];n=c['Ns'];prior={}
            for hz in b['frequency_hz']:
                samples=[]
                for trial in range(1,b['repeat']+1):
                    folder=base/group/f'{hz}-{trial}'
                    x=series(folder,c,hz,b['stop_s'])
                    digest=hashlib.sha256(x.tobytes()).hexdigest()
                    assert digest==json.loads((folder/'verified.json').read_text())[uid]
                    samples.append(x)
                    repeat.append([group,uid,hz,trial,'buffered',digest,hashlib.sha256(x[:,1:].tobytes()).hexdigest()])
                    if group=='SizeD3' and hz==2000:
                        full=series(control/group/f'{hz}-{trial}',c,hz,b['stop_s'])
                        # Stock logger records the interval start. The observer
                        # runs after Calculate and sees the interval end clock.
                        assert full[0,0]==0 and np.array_equal(full[1:,0],x[:-1,0])
                        assert np.array_equal(full[:,1:],x[:,1:]),(group,uid,hz,np.max(np.abs(full-x),axis=0))
                        repeat.append([group,uid,hz,trial,'production',hashlib.sha256(full.tobytes()).hexdigest(),hashlib.sha256(full[:,1:].tobytes()).hexdigest()])
                assert np.array_equal(*samples)
                eventlist=events(x,hz)
                prefix=[group,uid,n,c['Nd'],c['properties']['FeedbackCoefficient'],hz]
                active=x[:,1]>0
                t=x[active,1]
                for impl,ev,v,level in zip(['PulseLib','NArticleNeuron'],eventlist,[3,6],[5,9]):
                    assert np.all(ev>=0) and np.all(ev<.3) and np.all(np.diff(ev)>0)
                    assert not x[-1,level] and np.count_nonzero(np.diff((x[:,level]>0).astype(int))==1)==len(ev)
                    z=x[active,v]
                    mean_frequency=1/np.diff(ev).mean() if len(ev)>1 else None
                    peak=z.max()
                    first=ev[0]*1000 if len(ev) else None
                    records.append(prefix+[impl,len(ev),first,mean_frequency,peak,t[np.argmax(z)]*1000,
                        np.count_nonzero(x[:,level])/(hz*len(ev))*1000 if len(ev) else None,
                        int((ev<.066).sum()),int((ev<.1).sum()),';'.join('%.11g'%a for a in ev*1000)])
                    if impl in prior:
                        prev,prevpeak,prevfirst,prevcount=prior[impl]
                        convergence.append(prefix+[impl,prev,peak-prevpeak,first-prevfirst if first!=None and prevfirst!=None else None,len(ev)-prevcount])
                    prior[impl]=hz,peak,first,len(ev)
                    points[group,hz,impl,n]=len(ev)
                    if group=='SizeD3' and hz==max(rates):
                        ix=list(sizes).index(n)
                        target=specdata['figure7b_counts'][ix]
                        f=specdata['figure7a_hz'][ix]
                        masks.append([uid,n,impl,target,len(ev),len(ev)-target,max(0,len(ev)-1),f,mean_frequency,
                                      target*1000/f,int((ev<.066).sum())])
                delta=x[active,3]-x[active,6]
                a,r=eventlist
                pair.append(prefix+[len(a)-len(r),1000*(a[0]-r[0]) if len(a) and len(r) else None,
                            np.max(abs(delta)),np.sqrt(np.mean(delta**2)),np.max(x[active,3])-np.max(x[active,6]),
                            t[np.flatnonzero(abs(delta)>.0005)[0]]*1000 if np.any(abs(delta)>.0005) else None])
                header='clock_end_s,end_from_input_s,input,pulse_soma_au,pulse_filter_au,pulse_level,reference_soma_au,reference_event,offset_s,reference_level'
                with (out/f'{group}-{uid}-{hz}.csv.gz').open('wb') as fh:
                    with gzip.GzipFile(filename='',fileobj=fh,mode='wb',mtime=0) as z:
                        np.savetxt(z,x,fmt='%.17g',delimiter=',',header=header,comments='')
    pre='group case Ns Nd FB Hz '
    table('Results/2015/Measurements',pre+'implementation spikes first_ms ISI_Hz peak_au peak_ms mean_width_grid_ms count_66ms count_100ms events_ms',records)
    table('Convergence/Size-2015',pre+'implementation previous_Hz delta_peak_au delta_first_ms delta_count',convergence)
    table('Results/2015/Comparison',pre+'count_diff first_diff_ms max_abs_au rms_au delta_peak_au first_exceedance_ms',pair)
    table('Results/2015/Repeat','group case Hz trial run sha256_numeric sha256_without_absolute_clock',repeat)
    table('Results/2015/Figure7','case Ns implementation Np_graph spikes delta intervals F_graph_Hz ISI_Hz Np_over_F_ms count_66ms',masks)
    table('Results/2015/Factors','implementation Ns Hz D3 D3_fixed_FB D2 D1 D0',
          [[impl,n,8000]+[points[g,8000,impl,n] for g in ['SizeD3','SizeD3Fixed','SizeD2','SizeD1','SizeD0']]
          for impl in ('PulseLib','NArticleNeuron') for n in sizes])
    # The figure has no definite L or stimulation site. Report relative times and avoid fitting.
    table('Results/2015/Figure6','ordinal graph_x graph_time_ms approximate_tolerance_ms',
          [[i+1,px,(px-specdata['figure6_stimulus_x'])*specdata['figure6_ms_per_px'],4] for i,px in enumerate(specdata['figure6_x'])])
    plot(points,specdata)

if __name__=='__main__' and sys.argv[1]=='report':
    from size_plot import plot
    report(Path(sys.argv[2]).resolve(),Path(sys.argv[3]).resolve())
