"""Refine both cells of every network with unmatched spikes at 32 kHz."""
from coupled_cells import (out,directory,cases,request,sha,read_rows,assess,np,Path,sys,table,
    digest,subprocess,collections,gzip,csv,cells,write_spikes)

def load_prior(base,groups,past):
    with gzip.open(base/'Spikes.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            if r['implementation']=='both' and r['Hz']=='32000' and r['group'] in groups:
                past[r['group'],r['cell']].append(float(r['on_s']))

def refine(folder,exe,cut=False):
    tag="Cut" if cut else "Refined"
    folder.mkdir(exist_ok=False)
    base=out/'Coupled'
    unmatched=[r for r in read_rows(base/'Comparison.csv') if r['Hz']=='32000' and r['mode']=='both'
               and r['window']=='full' and not r['paired_0p25ms']==r['count1']==r['count2']]
    groups={r['group'] for r in unmatched}
    assert len(unmatched)==7 and len(groups)==5
    past=collections.defaultdict(list)
    if not cut:
        load_prior(base,groups,past)
    checks=[];spikes=[];summary=[]
    for b,name,grid,key,matlab in cases():

        if grid!=32000 or name not in groups:continue
        for hz in ([32000,64000,128000] if cut else [64000,128000]):
            data,=[q for q in request(b,hz,matlab).splitlines(keepends=True) if q.startswith(b'both ')]
            if cut:
                h=data.split()
                assert h[4]==b'2'
                h[4]=b'3'
                data=b' '.join(h)+b'\n'
            result=subprocess.check_output([str(exe)],input=data)
            rep=subprocess.check_output([str(exe)],input=data)
            assert result==rep
            (folder/f'{name}-{hz}.txt').write_bytes(result)
            checks.append([name,hz,key,digest(exe),sha(data),sha(result),sha(rep)])
            trains=[[],[]]
            for line in result.decode('ascii').splitlines():
                mode,site,lev,t=line.split()
                assert mode=='both'
                if site=='summary':continue
                train=trains[int(site)]
                assert int(lev)==1-len(train)%2
                train.append(float(t))
            for uid,port,train in zip(cells,['Size3 Cell','Simple Cell'],trains):
                assert min(np.diff(train))>1/hz
                on=np.array(train[::2]);off=train[1::2]
                for i,x in enumerate(on):spikes.append([name,hz,uid,'cut' if cut else 'both',i+1,x,off[i] if i<len(off) else ''])
                src=matlab[port+('1' if b['return_ksi']==1 else '')][0]
                pairs=[('Simulink',src)]
                if not cut or hz!=32000:pairs.append((str(hz//2),np.array(past[name,uid])))
                for method,baseline in pairs:
                    summary.append([name,hz,uid,method,*assess(baseline,on,.15,14.5)])
                past[name,uid]=on
            print(name,hz,flush=True)
    assert (len(checks),len(summary))==((15,50) if cut else (10,40))
    table(directory+'/'+tag+'-Repeat','group Hz matlab exe_sha256 request_sha256 first_sha256 second_sha256',checks)
    table(directory+'/'+tag,'group Hz cell reference count1 count2 first1_ms first2_ms delta_first_ms frequency1_Hz frequency2_Hz error_pct paired_0p25ms max_indexed_ms rms_indexed_ms first_bad_index bad1_ms bad2_ms pass_events',summary)
    write_spikes(spikes,base/(tag+'-Spikes.csv.gz'))

if __name__=='__main__':
    if sys.argv[3:] not in ([],['--cut']):raise SystemExit('coupled_refine.py <data> <exe> [--cut]')
    refine(Path(sys.argv[1]),Path(sys.argv[2]).resolve(),bool(sys.argv[3:]))
