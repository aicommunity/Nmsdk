"""Event and internal-state diagnostics for the 35 ms input. No output alignment."""
from open_response import (read_rows,folder,directory,inputs,rates,labels,group,out,assess,stats,
    table,gzip,csv,Path,sys,digest,sha,read_output,np)
from frame_results import write_spikes
from collections import defaultdict

def analyze(base):
    src=inputs();data={};samples={};spikes=[];summary=[];checks=[];shifts=[];bounds=[]
    earlier=defaultdict(list)
    with gzip.open(out/'Coupled/Kernel-Spikes.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            if r['group']==group:
                earlier[int(r['Hz']),r['cell']].append((float(r['on_s']),float(r['off_s'] or 'nan')))
    def compare(ref,q,mode,hz,uid):
        summary.append([ref,mode,hz,uid,*assess(q,data[mode,hz][uid][0],.15,14.5)])
    for row in read_rows(folder/'Repeat.csv'):
        mode=row['mode'];hz=int(row['Hz'])
        path=base/f'{mode}-{hz}.txt.gz'
        assert digest(path)==row['archive_sha256']
        with gzip.open(path) as f:raw=f.read()
        assert sha(raw)==row['first_sha256']==row['second_sha256']
        rec,edge,states=read_output(raw,hz)
        data[mode,hz]=rec
        samples[mode,hz]=states
        if mode=='identical':
            assert np.array_equal(states,samples['live',hz])
            assert all(np.array_equal(a,b) for uid in labels for a,b in zip(rec[uid],data['live',hz][uid]))
        for uid in labels:
            on,off=rec[uid]
            if mode=='live' and hz<=128000:
                prior=np.array(earlier[hz,uid])
                assert np.array_equal(on,prior[:,0]) and np.array_equal(off,prior[np.isfinite(prior[:,1]),1])
            checks.append([mode,hz,uid,len(on),len(off),np.min(np.diff(on)),np.mean(off-on[:len(off)])])
            for i,t in enumerate(on):spikes.append([group,hz,uid,mode,i+1,t,off[i] if i<len(off) else ''])
            if mode in ('live','ode11'):
                for source in src:compare(source,src[source][uid][0],mode,hz,uid)
                if hz!=rates[0]:compare(str(hz//2),data[mode,hz//2][uid][0],mode,hz,uid)
            elif mode in src:
                compare(mode,src[mode][uid][0],mode,hz,uid)
    assert len(samples)==28
    def state_deltas(ref,other,kind):
        a,b=samples[ref],samples[other]
        for i,k in enumerate(['input','rho','conductance','body','filter','level'],1):
            delta=abs(a[:,i]-b[:,i])
            threshold=[0.,1e-8,1e-15,5e-4,1e-6,0.][i-1]
            over=np.flatnonzero(delta>threshold)
            bounds.append([kind,*ref,*other,k,threshold,delta.max(),a[over[0],0] if len(over) else None,len(over)])
    for hz in rates:
        for uid in labels:compare('same-grid-live',data['live',hz][uid][0],'ode11',hz,uid)
        state_deltas(('live',hz),('ode11',hz),'replay')
        if hz!=rates[0]:
            for mode in ('live','ode11'):state_deltas((mode,hz//2),(mode,hz),'step')
    reference=('ode11',128000)
    for mode,hz in data:
        if not mode.startswith(('early','late')):continue
        motor=data[mode,hz]['Motor'];base_motor=data[reference]['Motor']
        assert np.array_equal(motor[0][1:],base_motor[0][1:]) and np.array_equal(motor[1],base_motor[1])
        delta=motor[0][0]-base_motor[0][0]
        assert np.sign(delta)==(-1 if mode.startswith('early') else 1)
        state_deltas(reference,(mode,hz),'one-edge')
        for lo,hi in [(.15,1.),(.15,5.),(.15,10.),(.15,14.5)]:
            shifts.append([mode,hz,delta,hi,*assess(data[reference]['Renshaw'][0],data[mode,hz]['Renshaw'][0],lo,hi)])
    for key in ['ode7','ode9','ode11']:
        for second in ['ode7','ode9','ode11']:
            if int(second[3:])>=int(key[3:]):continue
            for uid in labels:
                summary.append([key,second,0,uid,*assess(src[key][uid][0],src[second][uid][0],.15,14.5)])
    table(directory+'/Comparison','reference mode Hz cell '+stats,summary)
    table(directory+'/FirstEdge','mode Hz actual_shift_s end_s '+stats,shifts)
    table(directory+'/State-Deltas','kind source grid target grid2 field threshold max_diff first_over_ms samples_over',bounds)
    table(directory+'/Counts','mode Hz cell rises falls min_isi_s mean_width_s',checks)
    write_spikes(spikes,folder/'Spikes.csv.gz')
    print(len(spikes),'spikes',len(summary),'comparisons',len(shifts),'shifts')
    for r in summary:
        if r[3]=='Renshaw' and r[0]=='ode11':print(*r[:6],r[12],r[-1])
    for r in shifts:
        if r[3]==14.5:print(*r[:6],r[12],r[16])
if __name__=='__main__':analyze(Path(sys.argv[1]))
