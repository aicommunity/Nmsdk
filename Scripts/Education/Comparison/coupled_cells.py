"""Coupled N05 reference cells. No recorded motor or Renshaw input enters this calculation."""
from replay_cell import spec,edges,original,protocol,table,np,Path,sys,json,read_rows,out,label,windows,cells,digest
from frame_results import assess,write_spikes
import hashlib,subprocess,gzip,csv,collections

modes=['level','forward','both']
directory=label+'/Coupled'
def cases():
    plans=json.loads(protocol.read_text(encoding='utf-8'))['batches']
    groups={(r['group'],int(r['Hz'])):r['matlab_series'] for r in read_rows(out/'Inputs.csv')}
    assert len(plans)==len(groups)==30
    for b in plans:
        hz,=b['hz']
        name=b['group']
        key=groups[name,hz]
        yield b,name,hz,key,original(key)

def request(b,hz,matlab):
    n=round(b['stop_s']*hz)
    times=sorted(edges(matlab['Two-output Pulse Generator'],hz,n,0,'exact'))
    assert all(offset==site==0 and value==1-i%2 for i,(_,offset,site,value) in enumerate(times))
    ticks=[t for t,*_ in times]
    assert ticks[::2]==list(range(round(.15*hz),n,round(b['period_ms']*.001*hz)))
    assert ticks[1::2]==[t+hz//1000 for t in ticks[::2]]
    settings=[int(v) if type(v)==bool else v for uid in cells for v in spec(b,uid)]
    return ''.join(' '.join(map(str,[mode,hz,n,len(times),i,*settings,*ticks]))+'\n'
                   for i,mode in enumerate(modes)).encode('ascii')

def run(folder,exe):
    folder.mkdir(exist_ok=False)
    for b,name,hz,key,matlab in cases():
        data=request(b,hz,matlab)
        first=None
        for rep in range(b['repeat']):
            reply=subprocess.check_output([str(exe)],input=data)
            if rep==0:first=reply
            assert reply==first
            print(name,hz,rep+1,len(reply),flush=True)
        assert b['repeat']==2
        (folder/f'{name}-{hz}.txt').write_bytes(first)
        (folder/f'{name}-{hz}.sha').write_text(' '.join([digest(exe),sha(data),sha(first),sha(reply)]),encoding='ascii')

def sha(data):return hashlib.sha256(data).hexdigest()

def analyze(folder):
    baseline=collections.defaultdict(list)
    with gzip.open(out/'Spikes.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            if r['implementation']=='NArticleNeuron':
                baseline[r['group'],int(r['Hz']),r['cell']].append((float(r['on_s']),float(r['off_s'] or 'nan')))
    metrics='count1 count2 first1_ms first2_ms delta_first_ms frequency1_Hz frequency2_Hz error_pct paired_0p25ms max_indexed_ms rms_indexed_ms first_bad_index bad1_ms bad2_ms pass_events'
    checks=[];spikes=[];summary=[];comparison=[];controls=[];consistency=[];records={};convergence=[]
    for b,name,hz,key,matlab in cases():
        result=(folder/f'{name}-{hz}.txt').read_bytes()
        hashes=(folder/f'{name}-{hz}.sha').read_text().split()
        assert sha(request(b,hz,matlab))==hashes[1] and sha(result)==hashes[2]==hashes[3]
        checks.append([name,hz,key,*hashes])
        trains=collections.defaultdict(list)
        counts={}
        for line in result.decode('ascii').splitlines():
            mode,site,lev,t=line.split()
            assert mode in modes
            if site=='summary':
                counts[mode]=int(lev),int(t)
                continue
            train=trains[mode,cells[int(site)]]
            assert int(lev)==1-len(train)%2
            train.append(float(t))
        assert set(counts)==set(modes)
        for mode in modes:
            consistency.append([name,hz,mode,*counts[mode]])
            for uid,port in zip(cells,['Size3 Cell','Simple Cell']):
                t=np.array(trains[mode,uid])
                assert np.all(np.diff(t)>0.) and .15<t[0]<t[-1]<=14.5
                on=t[::2];off=t[1::2]
                for i,x in enumerate(on):spikes.append([name,hz,uid,mode,i+1,x,off[i] if i<len(off) else ''])
                if mode=='level':
                    prev=np.array(baseline[name,hz,uid])
                    assert len(prev)==len(on)
                    delta=np.max(abs(prev[:,0]-on))
                    prev_off=prev[np.isfinite(prev[:,1]),1]
                    assert delta<1e-12 and len(off)==len(prev_off)
                    assert np.allclose(np.ceil(off*hz-1e-9)/hz,prev_off,rtol=0.,atol=1e-12)
                    controls.append([name,hz,uid,len(on),delta,len(off),np.max(abs(prev_off-off))])
                elif not b['return_ksi'] and (mode=='both' or uid=='Motor'):
                    assert trains[mode,uid]==trains['forward' if mode=='both' else 'level',uid]
                if mode=='forward':
                    assert counts[mode]==(0,1)
                signal=matlab[port+('1' if b['return_ksi']==1 else '')]
                records[name,hz,uid,mode]=on
                for win,lo,hi in windows:
                    stats=assess(signal[0],on,lo,hi)
                    comparison.append([name,hz,uid,mode,win,*stats])
                summary.append([name,hz,uid,mode,len(on),len(off),np.mean(off-on[:len(off)])*1000,
                                np.mean(signal[1]-signal[0][:len(signal[1])])*1000,
                                np.min(np.diff(t))*1000])
    assert len(controls)==60 and len(comparison)==540
    assert len({c[3] for c in checks})==1
    for (name,hz,uid,mode),a in records.items():
        if hz==8000:convergence.append([name,uid,mode,*assess(records[name,32000,uid,mode],a,.15,14.5)])
    table(directory+'/Repeat','group Hz matlab exe_sha256 request_sha256 first_sha256 second_sha256',checks)
    table(directory+'/Control','group Hz cell rises max_rise_delta_s falls max_level_lag_s',controls)
    table(directory+'/Comparison','group Hz cell mode window '+metrics,comparison)
    table(directory+'/Convergence','group cell mode '+metrics,convergence)
    table(directory+'/Duration','group Hz cell mode rises falls mean_ms matlab_mean_ms min_edge_spacing_ms',summary)
    table(directory+'/Iterations','group Hz mode corrected_ticks max_iterations',consistency)
    write_spikes(spikes,out/'Coupled/Spikes.csv.gz')
    for hz in [8000,32000]:
        for mode in modes:
            part=[r for r in comparison if r[1]==hz and r[3]==mode and r[4]=='full']
            print(hz,mode,len(part),sum(r[-1] for r in part),sum(r[13] for r in part),sum(max(r[5:7]) for r in part))
    print(len(spikes),'spikes',len(checks),'pairs',len(controls),'controls')

def verify(exe):
    base=out/'Coupled'
    controls=[]
    for tag in ['Repeat','Refined-Repeat']:
        for row in read_rows(base/(tag+'.csv')):
            b,_,_,_,matlab=next(q for q in cases() if q[1]==row['group'] and q[2]==min(32000,int(row['Hz'])))
            data=request(b,int(row['Hz']),matlab)
            if tag!='Repeat':data,=[line for line in data.splitlines(keepends=True) if line.startswith(b'both ')]
            assert sha(data)==row['request_sha256']
            reply=sha(subprocess.check_output([str(exe)],input=data))
            assert reply==row['first_sha256']==row['second_sha256']
            controls.append([tag,row['group'],row['Hz'],digest(exe),sha(data),reply])
    assert len(controls)==40
    table(directory+'/Check','table group Hz exe_sha256 request_sha256 reply_sha256',controls)
    print(len(controls),'unchanged paired calculations')

if __name__=='__main__':
    if len(sys.argv)==2:analyze(Path(sys.argv[1]))
    elif len(sys.argv)==3 and sys.argv[1]=='--verify':verify(Path(sys.argv[2]).resolve())
    elif len(sys.argv)==3:run(Path(sys.argv[1]),Path(sys.argv[2]).resolve())
    else:raise SystemExit('coupled_cells.py <data> [<exe>] or --verify <exe>')
