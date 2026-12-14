"""Replay each measured intercellular drive into a single C++ reference cell."""
from frame_results import (original,signal,protocol,table,assess,np,Path,sys,json,read_rows,
                           out,label,windows,cells,digest)
import subprocess,gzip,hashlib

props=('ModelVariant UseGeneratorInertia GeneratorTimeConstant PositiveRestPotential NegativeRestPotential '
       'ThresholdOn ThresholdOff FeedbackResistance FeedbackCoefficient SynapseResistance MembraneResistance '
       'MembraneCapacity SecretionTC DissociationTC UseAveragePotential UsePresynapticInhibition '
       'InhibitionCoeff ZeroInitialChannels').split()

def spec(b,cell):
    c,=[q for q in b['cases'] if q['id']==cell]
    assert set(props)==set(c['properties']) and c['Nsyn']==1 and c['Mode']==0
    return [c['Ns'],c['Nd'],c['Gain'],*[c['properties'][k] for k in props],
            b['motor_ksi'] if cell=='Motor' else 0,b['return_ksi'] if cell=='Motor' else 0]

def edges(timing,hz,n,site,mode):
    result=[]
    for x,value in zip(timing,[1,0]):
        for t in x:
            step=t*hz
            if abs(step-round(step))<1e-7:step=round(step)
            if mode=='exact':
                tick=int(step)
                offset=(step-tick)/hz
            else:
                tick=int(np.ceil(step))-(mode=='right')
                offset=0.
            if tick<n:
                assert tick>=0
                result.append((tick,offset,site,value))
    return result

def parameters(key,settings,hz,n,times):
    def serialize(x):return str(int(x) if type(x)==bool else x)
    lines=[' '.join(map(serialize,[key,hz,n,len(times),*settings]))]
    for row in sorted(times):lines.append(' '.join(map(str,row)))
    return '\n'.join(lines)+'\n'

def replay(base,exe,verify=False):
    plans=json.loads(protocol.read_text(encoding='utf-8'))['batches']
    records=[];history=[];checks=[];raw_events=[]
    baseline=read_rows(out/'Inputs.csv')
    assert len(baseline)==len(plans)==30
    groups={(r['group'],int(r['Hz'])):r['matlab_series'] for r in baseline}
    build=digest(exe)
    for b in plans:
        hz,=b['hz']
        name=b['group'];k=b['return_ksi']
        n=round(b['stop_s']*hz)
        series=groups[name,hz]
        matlab=original(series)
        sim={uid:matlab[block+('1' if k==1 else '')] for uid,block in zip(cells,['Size3 Cell','Simple Cell'])}
        generator=edges(matlab['Two-output Pulse Generator'],hz,n,0,'exact')
        assert all(off==0. for _,off,_,_ in generator)
        with np.load(base/name/f'{hz}.npz') as raw:
            grid=(np.arange(n)+1)/hz
            levels={uid:signal(grid,raw[uid+'.Signal'][:,0]) for uid in cells}
            reference={}
            for uid in cells:
                samples=raw[uid+'.Output']
                idx=np.flatnonzero(samples[:,1])
                reference[uid]=idx/hz+samples[idx,2]
        requests={}
        for uid,other in [('Motor','Renshaw'),('Renshaw','Motor')]:
            motor=uid=='Motor'
            ext=generator if motor else []
            site=int(motor)
            # Calculation order inside UNet is Motor, Renshaw. The return
            # sees the previous level, the forward link sees the current one.
            aligned='left' if motor else 'right'
            for mode in ['actual','exact','left','right']:
                key=uid+'_'+mode
                incoming=levels[other] if mode=='actual' else sim[other]
                rule=aligned if mode=='actual' else mode
                drive=[] if motor and not k else edges(incoming,hz,n,site,rule)
                requests[key]=parameters(key,spec(b,uid),hz,n,ext+drive)
        payload=''.join(requests.values()).encode('ascii')
        response=subprocess.check_output([str(exe)],input=payload)
        checks.append([name,hz,build,hashlib.sha256(payload).hexdigest(),hashlib.sha256(response).hexdigest()])
        if verify:continue
        outputs={}
        for line in response.decode('ascii').splitlines():
            key,numbers=line.split(' ',1)
            assert key not in outputs and key in requests
            outputs[key]=np.fromstring(numbers,sep=' ')
        assert set(outputs)==set(requests)
        for uid in cells:
            ref=reference[uid]
            live=outputs[uid+'_actual']
            assert len(live)==len(ref) and np.max(np.abs(live-ref))<1e-12,(name,hz,uid,len(live),len(ref))
            if uid=='Motor' and not k:
                for mode in ['exact','left','right']:assert np.array_equal(live,outputs[uid+'_'+mode])
            history.append([name,hz,uid,len(ref),np.max(np.abs(live-ref))])
            for mode in ['actual','exact','left','right']:
                response=outputs[uid+'_'+mode]
                for i,t in enumerate(response):raw_events.append((name,hz,uid,mode,i+1,t))
                for window,lo,hi in windows:
                    metrics=assess(sim[uid][0],response,lo,hi)
                    records.append([name,hz,uid,mode,window,*metrics])
        print(name,hz,flush=True)
    if verify:
        prior=read_rows(out/'Replay-Source.csv')
        assert len(checks)==len(prior)==30
        for (name,hz,_,a,b),r in zip(checks,prior):
            assert [name,str(hz),a,b]==[r[k] for k in ('group','Hz','request_sha256','reply_sha256')]
        table(label+'/Coupled/Replay-Check','group Hz exe_sha256 request_sha256 reply_sha256',checks)
        print(len(checks),'unchanged single-cell requests and responses')
        return
    table(label+'/Replay-Control','group Hz cell count max_difference_s',history)
    table(label+'/Replay-Source','group Hz exe_sha256 request_sha256 reply_sha256',checks)
    table(label+'/Replay','group Hz cell mode window count1 count2 first1_ms first2_ms delta_first_ms frequency1_Hz frequency2_Hz error_pct paired_0p25ms max_indexed_ms rms_indexed_ms first_bad_index bad1_ms bad2_ms pass_events',records)
    with (out/'Replay-Spikes.csv.gz').open('wb') as stream,gzip.GzipFile(filename='',mode='wb',fileobj=stream,mtime=0) as writer:
        writer.write(b'group,Hz,cell,mode,index,on_s\n')
        for row in raw_events:writer.write((','.join(map(str,row))+'\n').encode())
    print(len(checks),'batches,',len(history),'UNet controls,',len(records),'measurements')

if __name__=='__main__':
    if sys.argv[3:] not in ([],['--verify']):raise SystemExit('replay_cell.py <data> <exe> [--verify]')
    replay(Path(sys.argv[1]),Path(sys.argv[2]).resolve(),bool(sys.argv[3:]))
