"""Replay both N02 frequency MDLs at their recorded input periods and positions."""
import gzip
from campaign import assemble,exe,table,root,sys,load,save,read,np,Path,xml,setp,hashlib,json,deepcopy
from buffered import capture
from matlab_results import events,compare,dest,digest
import historical

description=root/'Experiments/N02-frequency.json'
out=root/'Results/N02-frequency'
def design():
    batches=[]
    bysize=json.loads(historical.spec.read_text())['batches'][-1]['cases']
    for model,port,f,duration,items in [
        (7,1,50,1,[(1,1,'Small'),(2,1,'Large 2'),(1,4,'Small1'),(2,4,'Large 2-1')]),
        (7,2,10,1,[(1,1,'Small2'),(2,1,'Large 1'),(1,4,'Small3'),(2,4,'Large 2-2')]),
        (8,1,20,.5,[(1,1,'Small'),(2,1,'Large 2'),(3,1,'Size3 Cell'),(4,1,'Size4 Cell')]),
        (8,2,500,1,[(1,1,'Small2'),(2,1,'Large 1'),(3,1,'Size3 Cell1'),(4,1,'Size4 Cell1')])]:
        cases=[]
        for n,site,cell in items:
            c=deepcopy(bysize[n-1])
            assert c['Ns']==n and c['Nd']==3 and c['clipped']
            c['properties']['ZeroInitialChannels']=True
            c.update(site=site,cell=cell,id=f'L{n}P{site}',stimulus=dict(start=0.,width=.001,frequency=f))
            cases.append(c)
        batches.append(dict(group='FF'+str(f),source=f'{model:03d}',port=port,cases=cases,duration=duration,hz=[8000,32000],repeat=2))
    description.write_text(json.dumps(dict(batches=batches,source='NeuroMatlab 38938b6 N02, FFCharacteristic and FFCharacteristicBySize, Series 007/008. Library masks of Long Dendite Cell and Size2 through Size4; feedback of the standard N02 size cases.',
        origin='Actual MDL pulse fronts and widths, named cell and input port. No parameter fitting. Site 4 drives the soma, retaining all three passive upstream segments.',
        initial='Ionic integrators and generator at zero. Time in seconds, potential dimensionless.',
        method='PulseLib sequential Euler, NArticleNeuron RK4. Compare measured edges in [0,1) seconds. Save output levels and input.'),indent=2)+'\n',encoding='utf8')
def prepare(folder,b,hz):
    assemble(folder,b['group'],hz,b['cases'],'C2')
    tree=read(folder/'Model_00.xml')
    comp=tree.find('Model/Components')
    links=tree.find('Model/Links')
    for c in b['cases']:
        uid=c['id']
        if c['site']!=1:
            el=xml.SubElement(comp.find(uid+'/Parameters'),'SynapseSites',Type='simplevector',Size='1',elemType='int',PType='257',IoType='33')
            el.text=str(c['site'])
            src=links.find("elem[Item='PGenerator']")
            target,=[q for q in src.findall('Connector') if q.text=='N'+uid+'.Dendrite1_3.ExcSynapse1']
            target.text='N'+uid+'.Soma1.ExcSynapse1'
    if b['duration']<1:
        gen=comp.find('PGenerator')
        start=deepcopy(gen)
        start.tag='StartPattern'
        setp(start,Frequency=.05,Coord='2 35 0')
        comp.insert(0,start)
        gen.set('Class','NPulseGeneratorTransit')
        # PatternDuration follows Rdk's integer-microsecond clock. The
        # integration grid advances by exactly 1/hz, also at 32 kHz.
        span=round(b['duration']*hz)*(1000000//hz)*1e-6
        # NPulseGeneratorTransit resets its runtime Frequency to zero.
        # Only PatternFrequency specifies the actual burst frequency.
        setp(gen,Frequency=0.,UseTransitSignal=False,UsePatternOutput=True,PatternDuration=span,
             PatternFrequency=float(b['cases'][0]['stimulus']['frequency']))
        link=xml.SubElement(links,'elem',Type='ULink')
        xml.SubElement(link,'Item',Type='ULinkSide',Name='Output',Index='-1').text='StartPattern'
        xml.SubElement(link,'Connector',Type='ULinkSide',Name='Input',Index='-1').text='PGenerator'
    links.set('Size',str(len(links)))
    comp.set('Size',str(len(comp)))
    save(folder/'Model_00.xml',tree)
    tree.tag='SaveProperties'
    tree.find('Model').remove(links)
    save(folder/'Parameters_00.xml',tree)

header='series group cell matlab_front_s cpp_Hz implementation matlab_count cpp_count matlab_first_ms cpp_first_ms delta_first_ms matlab_ISI_Hz cpp_ISI_Hz delta_frequency_pct max_event_delta_ms matlab_events_ms cpp_events_ms'
def run(base,matlab):
    spec=json.loads(description.read_text())
    out.mkdir(exist_ok=True,parents=True)
    records=[];repeat=[]
    import csv
    hashes={(r['series'],r['signal']):r['first_sha256'] for r in csv.DictReader((dest/'Signal-Repeat.csv').open(encoding='utf-8-sig'))}
    for b in spec['batches']:
        mid=b['source'];series=mid+'-A-0'
        names=list(csv.DictReader((dest/'Ports'/mid/'ports.csv').open(encoding='utf-8-sig')))
        def signal(label,port=1):
            k,=[p['key'] for p in names if int(p['port'])==port and p['block'].partition('/')[2].strip()==label]
            file=matlab/mid/'A_0_1'/(k+'.csv')
            assert hashlib.sha256(file.read_bytes()).hexdigest()==hashes[series,k]
            return np.loadtxt(file,delimiter=',').T
        ts,u=signal('Two-output Pulse Generator',b['port'])
        on=events(ts,u);off=events(ts,-u,-.5)
        assert np.allclose(off-on,.001,rtol=0,atol=1.e-10)
        for hz in b['hz']:
            for trial in [1,2]:
                d=base/b['group']/f'{hz}-{trial}'
                marker=d/'done.json'
                if not marker.exists():
                    if d.exists():raise RuntimeError('Incomplete run: '+str(d))
                    prepare(d,b,hz)
                    capture(exe,d,hz)
                pulse=load(d,'PGenerator.Output')
                t=(pulse[:,0]+1)/hz
                actual=events(t,pulse[:,2])-1/hz
                assert len(t)==hz and len(actual)==len(on) and np.allclose(actual,on,rtol=0,atol=1.e-10),(actual,on)
                assert np.allclose(events(t,-pulse[:,2],-.5)-1/hz,off,rtol=0,atol=1.e-10)
                info={'batch':b,'exe':digest(exe)}
                for c in b['cases']:
                    uid=c['id']
                    level=load(d,'N'+uid+'.LTZone.Output')[:,2]
                    value=load(d,'N'+uid+'.LTZone.OutputPotential')[:,2]
                    ref=load(d,uid+'.Output')[:,2:5]
                    x=np.column_stack([t,pulse[:,2],value,level,ref])
                    assert np.isfinite(x).all()
                    info[uid]=hashlib.sha256(x.tobytes()).hexdigest()
                    repeat.append([b['group'],uid,hz,trial,info[uid]])
                    if trial==2:continue
                    me=events(*signal(c['cell']))
                    flag=ref[:,1]>0
                    for impl,v in [('PulseLib',events(t,level)),('NArticleNeuron',t[flag]-1/hz+ref[flag,2])]:
                        records.append(compare(series,b['group'],c['cell'],on[0],hz,impl,me[me<1],v[v<1]))
                    with (out/f"{b['group']}-{uid}-{hz}.csv.gz").open('wb') as fh:
                        with gzip.GzipFile(filename='',fileobj=fh,mode='wb',mtime=0) as z:
                            np.savetxt(z,x,fmt='%.17g',delimiter=',',header='end_s,input,native_filter_au,native_level,reference_body_au,event,offset_s',comments='')
                if marker.exists():assert info==json.loads(marker.read_text())
                else:marker.write_text(json.dumps(info))
                if trial==1:first=info
                else:assert info==first
            print(b['group'],hz,[(r[6],r[7],s[7]) for r,s in zip(records[-8::2],records[-7::2])],flush=True)
    table('Results/N02-frequency/Comparison',header,records)
    table('Results/N02-frequency/Repeat','group case Hz trial sha256_numeric',repeat)

if __name__=='__main__':
    if sys.argv[1]=='design':design()
    else:run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
