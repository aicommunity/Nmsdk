"""Pair the two N02 dendrite models with separately wired PulseLib and reference cells."""
import gzip
from campaign import assemble,exe,table,root,sys,load,save,read,np,Path,xml,setp,hashlib,json,deepcopy,csv
from buffered import capture
from matlab_results import Run,events,dest,digest
import historical

spec=root/'Experiments/N02-dendrites.json'
out=root/'Results/N02-dendrites'

def design():
    batches=[]
    # Number each pulse by the generator suffix and the output port.
    for model,variant,fb,k in [('009','ModGenSyn',2.,1.),('010','ModGen',1.7,2.)]:
        cases=[]
        for uid,suffix,sites,start,edges in [
            ('Line',None,[1,2,3,4],[.5,.7,.9,1.1],['41','42','1','2']),
            ('Tree','',[1,3,4,5,2,2,2,2],[.5,.7,.9,1.1,.55,.72,.95,1.12],['41','42','1','2','11','12','21','22']),
            ('Spaced','1',[2]*4,[.5,.55,.60,.65],['51','52','31','32']),
            ('Together','2',[2]*4,[.5]*4,['51']*4)]:
            c=json.loads(historical.spec.read_text())['batches'][-1]['cases'][0]
            assert c['Ns']==1 and c['Nd']==3 and c['Mode']==0 and c['clipped']
            branch=suffix is not None
            name='Branching Dendrites Cell '+variant+suffix if branch else 'Long Dendite Cell '+variant
            c.update(id=uid,cell=name,Nd=4 if branch else 3,Nsyn=len(sites),sites=sites,
                     stimulus=dict(start_s=start,width=.001,edges=edges,frequency=.05))
            c['properties'].update(ThresholdOn=.1,ZeroInitialChannels=True,ModelVariant=3 if branch else 1,
                                   FeedbackCoefficient=fb,InhibitionCoeff=k)
            cases.append(c)
        batches.append(dict(source=model,group=variant,hz=[8000,32000],stop_s=1.5,repeat=2,cases=cases))
    spec.write_text(json.dumps(dict(batches=batches,source='NeuroMatlab 38938b6 N02 LongDendriteCells and LongDendriteCells2, series 009/010, port 3 (unfiltered soma potential).',
        origin='Dendrites Cells masks and MDL connections. Pulse generator suffix and final digit for port. A distinct synapse per address, including repeated addresses.',
        topology='Line 1->2->3->4. Tree mean(1,2)->3->4->5. Last site is soma.',
        initial='Ionic and generator integrators initially zero. Potential dimensionless. Time in seconds.',
        measurement='From t=0 to 1.5 s, integrate at 8 and 32 kHz. PulseLib sequential Euler, NArticleNeuron RK4. Interpolate MATLAB on the C++ step end grid, no shifts.'),indent=2)+'\n',encoding='utf8')

def prepare(d,b,hz):
    # Generate one synapse per site first. Add extra independent synapses
    # only at the sites with multiple inputs, then replace the linear links.
    assemble(d,b['group'],hz,[dict(c,Nsyn=1) for c in b['cases']],'C2')
    tree=read(d/'Model_00.xml')
    comp=tree.find('Model/Components')
    links=tree.find('Model/Links')
    proto=comp.find('PGenerator')
    comp.remove(proto)
    for row in list(links):
        if row.find('Item').text=='PGenerator':
            links.remove(row)
            continue
        for slot in row.findall('Connector'):
            if slot.get('Name')=='ChannelInputs':row.remove(slot)
        if len(row)==1:links.remove(row)
    def connect(src,prop,dst,slot):
        row=next((x for x in links if x.find('Item').text==src and x.find('Item').get('Name')==prop),None)
        if row is None:
            row=xml.SubElement(links,'elem',Type='ULink')
            xml.SubElement(row,'Item',Type='ULinkSide',Name=prop,Index='-1').text=src
        xml.SubElement(row,'Connector',Type='ULinkSide',Name=slot,Index='-1').text=dst
    cursor=0
    for i,c in enumerate(b['cases']):
        uid=c['id'];top='N'+uid
        setp(comp.find(top),StructureBuildMode=0)
        ref=comp.find(uid)
        setp(ref,Nsyn=c['Nsyn'])
        item=xml.SubElement(ref.find('Parameters'),'SynapseSites',Type='simplevector',Size=str(c['Nsyn']),elemType='int',PType='257',IoType='33')
        item.text=' '.join(map(str,c['sites']))
        mux=xml.Element('Mux'+uid,Class='UMDMatrixDoubleMux')
        xml.SubElement(mux,'Parameters')
        xml.SubElement(mux,'Components')
        setp(mux,Mode=1)
        tags=['Dendrite1_'+str(j) for j in range(c['Nd'],0,-1)]+['Soma1']
        upstream=[[],[],[0,1],[2],[3]] if c['Nd']==4 else [[],[0],[1],[2]]
        for j,up in enumerate(upstream):
            part=comp.find(top+'/Components/'+tags[j])
            path=top+'.'+tags[j]
            n=max(1,c['sites'].count(j+1))
            setp(part,NumExcitatorySynapses=n)
            children=part.find('Components')
            for q in range(2,n+1):
                syn=deepcopy(children.find('ExcSynapse1'))
                syn.tag='ExcSynapse'+str(q)
                children.insert(q-1,syn)
                connect(path+'.'+syn.tag,'Output',path+'.ExcChannel','SynapticInputs')
            children.set('Size',str(len(children)))
            for sign,src in [('Exc','NegGenerator'),('Inh','PosGenerator')]:
                kind=sign+'Channel'
                setp(children.find(kind),UseAveragePotential=True)
                origins=[top+'.'+tags[q]+'.'+kind for q in up] or [top+'.'+src]
                for origin in origins:connect(origin,'Output',path+'.'+kind,'ChannelInputs')
                if tags[j]=='Soma1':connect(path+'.'+kind,'Output','Recorder','InputMatrixData')
        for q,(site,t) in enumerate(zip(c['sites'],c['stimulus']['start_s'])):
            gen=deepcopy(proto)
            gen.tag=f'A{i:02d}P{q:02d}'
            # Gate before this tick by a fraction of a tick, to avoid a
            # floating point tie with Rdk's integer microsecond clock.
            setp(gen,Delay=(round(hz*t)-.1)*(1000000//hz)*1.e-6,Coord=f'2 {3+cursor*4} 0')
            comp.insert(cursor,gen);cursor+=1
            index=c['sites'][:q+1].count(site)
            connect(gen.tag,'Output',mux.tag,'InputMatrixData')
            connect(gen.tag,'Output',top+'.'+tags[site-1]+'.ExcSynapse'+str(index),'Input')
        comp.insert(cursor,mux);cursor+=1
        connect(mux.tag,'OutputMatrixData',uid,'Input')
        connect(mux.tag,'OutputMatrixData','Recorder','InputMatrixData')
    links.set('Size',str(len(links)))
    comp.set('Size',str(len(comp)))
    save(d/'Model_00.xml',tree)
    tree.tag='SaveProperties'
    tree.find('Model').remove(links)
    save(d/'Parameters_00.xml',tree)

def signals(d,c,hz,stop):
    uid=c['id'];top='N'+uid
    p=load(d,'Mux'+uid+'.OutputMatrixData')
    assert p.shape==(round(hz*stop),2+c['Nsyn'])
    t=(p[:,0]+1)/hz
    for col,start in zip(p[:,2:].T,c['stimulus']['start_s']):
        expected=np.zeros(len(t))
        i=round(start*hz)
        expected[i:i+round(c['stimulus']['width']*hz)]=1
        assert np.array_equal(col,expected),(uid,start,np.flatnonzero(col))
    v=load(d,uid+'.Output')[:,2:5]
    assert not v[:,1].any() and not load(d,top+'.LTZone.Output')[:,2].any()
    n,m=[load(d,top+'.Soma1.'+s+'Channel.Output')[:,2] for s in ('Exc','Inh')]
    data=np.column_stack([t,n+m,v[:,0],n,m,p[:,2:]])
    assert np.isfinite(data).all()
    return data

def compared(series,c,hz,data,mat):
    s,v=mat
    t=data[:,0]
    assert s[0]==0 and s[-1]==t[-1] and np.all(np.diff(s)>=0)
    target=np.interp(t,s,v)
    for i,impl in enumerate(['PulseLib','NArticleNeuron'],1):
        a=data[:,i]
        err=a-target
        yield [series,c['id'],hz,impl,v.max(),a.max(),a.max()-v.max(),
               s[v.argmax()],t[a.argmax()],1000*(t[a.argmax()]-s[v.argmax()]),
               max(abs(err)),np.sqrt(np.mean(err*err)),t[abs(err).argmax()],max(np.diff(s))]

def validate_inputs(model,c):
    for edge,start in zip(c['stimulus']['edges'],c['stimulus']['start_s']):
        t,u=model.read('Two-output Pulse Generator'+edge[:-1],int(edge[-1]))
        assert np.array_equal(np.unique(u),[0,1])
        on,=events(t,u)
        off,=events(t[t>=on],-u[t>=on],-.5)
        assert abs(on-start)<1.e-10 and abs(off-start-c['stimulus']['width'])<1.e-10

header='series case cpp_Hz implementation matlab_peak_au cpp_peak_au delta_peak_au matlab_peak_s cpp_peak_s delta_peak_ms max_abs_au rms_au max_error_s max_matlab_step_s'
def run(base,matlab):
    out.mkdir(exist_ok=True,parents=True)
    records=[];repeat=[]
    for b in json.loads(spec.read_text())['batches']:
        model=Run(matlab/b['source'],'A',0)
        expected={(r['series'],r['signal']):r['first_sha256'] for r in csv.DictReader((dest/'Signal-Repeat.csv').open(encoding='utf-8-sig'))}
        for row in model.verify():assert expected[model.key,row[1]]==row[3]
        for c in b['cases']:validate_inputs(model,c)
        for hz in b['hz']:
            for trial in range(1,b['repeat']+1):
                d=base/b['group']/f'{hz}-{trial}'
                marker=d/'done.json'
                if not marker.exists():
                    if d.exists():raise RuntimeError('Incomplete run: '+str(d))
                    prepare(d,b,hz)
                    capture(exe,d,round(hz*b['stop_s']))
                info={'batch':b,'exe':digest(exe)}
                for c in b['cases']:
                    uid=c['id']
                    x=signals(d,c,hz,b['stop_s'])
                    info[uid]=hashlib.sha256(x.tobytes()).hexdigest()
                    repeat.append([model.key,uid,hz,trial,info[uid]])
                    if trial==2:continue
                    records.extend(compared(model.key,c,hz,x,model.read(c['cell'],3)))
                    labels='end_s,native_soma_au,reference_soma_au,native_negative_au,native_positive_au'
                    labels+=''.join(',input_'+str(k+1) for k in range(c['Nsyn']))
                    with (out/f"{b['group']}-{uid}-{hz}.csv.gz").open('wb') as fh:
                        with gzip.GzipFile(filename='',fileobj=fh,mode='wb',mtime=0) as z:
                            np.savetxt(z,x,fmt='%.17g',delimiter=',',header=labels,comments='')
                if marker.exists():assert info==json.loads(marker.read_text())
                else:marker.write_text(json.dumps(info))
                if trial==1:first=info
                else:assert first==info
            print(model.key,hz,[(r[1],round(r[6],7),round(r[10],7)) for r in records[-8:]],flush=True)
    table('Results/N02-dendrites/Comparison',header,records)
    table('Results/N02-dendrites/Repeat','series case Hz trial sha256_numeric',repeat)

if __name__=='__main__':
    if sys.argv[1]=='design':design()
    else:run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
