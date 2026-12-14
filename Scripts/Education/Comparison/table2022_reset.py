"""Direct comparison of grid and subinterval resets in NPulseChannelIaFGrid."""
from table2022_results import *
from native import execute
folder=dest/'Reset'
rel=result+'/Reset'
rates=(*cfg['rates_Hz'],64000,128000)
batch=dict(batches[0],cases=[c for c in batches[0]['cases'] if c['Mode']==2])
assert len(batch['cases'])==1

def setup_reset(d,hz):
    setup(d,batch,hz)
    tree=read(d/'Model_00.xml')
    comp=tree.find('Model/Components')
    links=tree.find('Model/Links')
    for c in settings(batch):
        for prefix in 'MT':
            uid=prefix+c['id']
            if prefix=='M':setp(comp.find(uid+'/Components/Soma1/Components/ExcChannel'),UseContinuousReset=True)
            edge=xml.SubElement(links,'elem',Type='ULink')
            xml.SubElement(edge,'Item',Type='ULinkSide',Name='ResetEvents',Index='-1').text=uid+'.Soma1.ExcChannel'
            xml.SubElement(edge,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
    links.set('Size',str(len(links)))
    store_pair(tree,d)

def run(exe,work):
    folder.mkdir(exist_ok=True)
    records=[]
    version=hashlib.sha256(exe.read_bytes()).hexdigest()
    for hz in rates:
        for i in [1,2]:
            d=work/f'{hz}-{i}'
            setup_reset(d,hz)
            data=capture(exe,d,hz//5,in_memory=True)
            sha=digest(data)
            if i==1:
                np.savez_compressed(folder/f'{hz}.npz',**data)
                first=sha
            else:assert sha==first
            records.append([hz,i,version,sha,len(data)])
            print(hz,i,flush=True)
        table(rel+'/Runs','Hz trial exe_sha256 sha256 signals',records)

def summarize():
    mat=matlab()
    runs=rows(folder/'Runs.csv')
    comparisons=[];events_table=[];checks=[]
    c=batch['cases'][0]
    for hz in rates:
        with np.load(folder/f'{hz}.npz') as raw:data=dict(raw)
        logs=[r for r in runs if int(r['Hz'])==hz]
        assert [r['trial'] for r in logs]==['1','2'] and {r['sha256'] for r in logs}=={digest(data)}
        n=hz//5
        assert np.max(abs(data['clock'][:,0]-(np.arange(n)+1)/hz))<1e-10
        expected=np.zeros(n)
        expected[hz//10:hz//10+hz//1000]=1
        assert np.array_equal(data['PGenerator.Output'][:,0],expected)
        archive=dest/'Cpp' if hz in cfg['rates_Hz'] else dest/'Refinement'
        with np.load(archive/f'Fig5-{hz}.npz') as raw:old=dict(raw)
        for profile in ['C2','C3']:
            tag=profile+'_IaF'
            t=1000*(data['clock'][:,0]-.1)
            ref=data[tag+'.Output']
            fire=ref[:,1]>0
            signals={'MATLAB':sim_case(mat,'Fig5',c,profile),
                     'Article':(t,ref[:,0],t[fire]+1000*(ref[fire,2]-1/hz))}
            for p,k in [('T','Grid'),('M','Continuous')]:
                zone=p+tag+'.LTZone.'
                state=data[p+tag+'.Soma1.ExcChannel.ResetEvents']
                y=data[zone+'OutputPotential'][:,0]
                level=data[zone+'Output'][:,0]
                assert np.array_equal(state[:,3],y)
                assert np.array_equal(state[:,2],level) and level.max()==1
                hits=state[:,2]>0
                assert np.all(state[~hits,0]==-1) and np.all((state[hits,0]>=0)&(state[hits,0]<=1/hz))
                signals[k]=(t,y,t[hits]+1000*(state[hits,0]-1/hz))
            if tag+'.Output' in old:
                for key in (tag+'.Output','T'+tag+'.LTZone.OutputPotential','T'+tag+'.LTZone.Output'):
                    assert np.array_equal(old[key],data[key])
                    checks.append([profile,hz,key,len(t),hashlib.sha256(data[key].tobytes()).hexdigest()])
            for k,(time,y,e) in signals.items():
                for j,v in enumerate(e):events_table.append([profile,hz,k,j+1,v])
            for i,k in enumerate(signals):
                for j in list(signals)[i+1:]:
                    x,y=signals[k],signals[j]
                    pair=compare(measure('Fig5',x),measure('Fig5',y),x,y,hz)
                    comparisons.append([profile,hz,k,j,*pair,max(abs(x[2]-y[2])) if len(x[2])==len(y[2]) else None])
    assert len(checks)==36
    table(rel+'/Pairs','profile Hz left right pre_match delta_count delta_first_ms frequency_pct delta_peak_au delta_peak_ms maximum_au rms_au first_gap_ms response_pass waveform_pass max_event_ms',comparisons)
    table(rel+'/Events','profile Hz implementation index time_ms',events_table)
    table(rel+'/Legacy','profile Hz signal samples sha256',checks)
    for r in comparisons:
        if r[2]=='MATLAB' and r[3]=='Continuous':print(*r[:2],r[10],*r[-3:])

def reload(release,diagnostic,work):
    records=[]
    hz=32000
    setup_reset(work,hz)
    for i in [1,2,3]:
        execute(release,work,['-s','-t','0.001','-S','-x'],work/f'save{i}.log')
        for file in ('Model_00.xml','Parameters_00.xml'):
            comp=read(work/file).find('Model/Components')
            for c in settings(batch):
                for prefix in 'MT':
                    name=prefix+c['id']
                    p=comp.find(name+'/Components/Soma1/Components/ExcChannel/Parameters')
                    value=int(p.findtext('UseContinuousReset'))
                    assert value==int(prefix=='M') and int(p.findtext('UseMidpointCurrent'))==1
                    records.append([i,file,name,value,hashlib.sha256((work/file).read_bytes()).hexdigest()])
    data=capture(diagnostic,work,hz//5,in_memory=True)
    with np.load(folder/f'{hz}.npz') as raw:
        assert set(data)==set(raw.files)
        for key,v in data.items():assert np.array_equal(v,raw[key]),key
    table(rel+'/Reload','cycle file cell continuous xml_sha256',records)

if __name__=='__main__':
    args=[Path(v).resolve() for v in sys.argv[1:]]
    if len(args)==3:reload(*args)
    elif len(args)==2:run(*args)
    elif not args:summarize()
    else:raise ValueError('Provide diagnostic and work folder, or release, diagnostic and reload folder.')
