"""Paired comparisons without fitting the phase of a recurring discharge."""
from oscillation import *
from pacemaker_results import relay_events

def read_signals(run,c):
    t,p=run.read('Two-output Pulse Generator')
    x,=events(t,p)
    assert abs(x-.15)<1e-10
    assert abs(t[np.flatnonzero(np.diff(p)<0)[0]+1]-x-.001)<1e-10
    step,y=run.read(c['cell'],1)
    tc,body=run.read(c['cell'],3)
    assert tc[0]==0 and tc[-1]==1 and np.array_equal(step,tc)
    return x,events(step,y)-x,tc-x,body/c['Ns']

def summarize(base):
    records=[];steps=[]
    b=json.loads(protocol.read_text())['batches'][0]
    for c in b['cases']:
        uid=c['id']
        for hz in b['hz']:
            with np.load(out/f"Pairs-{uid}-{hz}.npz") as data:
                key=inertia.checksum(data)
                repeat=list(csv.DictReader((out/'Repeat.csv').open(encoding='utf-8-sig')))
                assert [r['numeric_sha256'] for r in repeat if r['cell']==uid and int(r['Hz'])==hz]==[key,key]
                t=data['end_s']
                front,=events(t,data['input'])-1/hz
                assert abs(front-.15)<1e-12
                native,ref=relay_events(data,hz)
                for impl,ev,body,level in [('PulseLib',native,data['body_au'],data['level']),
                                         ('NArticleNeuron',ref,data['ref_body_au'],data['ref_level'])]:
                    ev=ev-front
                    assert ev.min()>=0 and np.all(np.diff(ev)>0)
                    sampled=events(t,level)-front
                    for folder,mode in [('baseline1','A'),('n02special','A_tol')]:
                        model=Run(base/folder/'012',mode,0)
                        x,mat,tm,ym=read_signals(model,c)
                        assert abs(x-front)<1e-10
                        row=compare(model.key,b['group'],c['cell'],x,hz,impl,mat,ev)
                        grid=t-front
                        mask=grid>=0
                        delta=body[mask]-np.interp(grid[mask],tm,ym)
                        peak=body[mask].max()-ym[tm>=0].max()
                        large=np.flatnonzero(abs(delta)>.0005)
                        common=min(len(ev),len(mat))
                        i=np.flatnonzero(abs(ev[:common]-mat[:common])>.00025)
                        passed=row[6]==row[7] and abs(row[10])<=.25 and abs(row[13])<=1 and abs(peak)<=.0005
                        records.append(row+[len(sampled),peak,max(abs(delta)),np.sqrt(np.mean(delta**2)),
                            grid[mask][large[0]]*1000 if large.size else None,int(i[0]+1) if i.size else None,passed])
                steps.append([uid,hz,len(native),len(ref),1000*(native[0]-ref[0]),np.max(abs(data['body_au']-data['ref_body_au'])),
                              np.sqrt(np.mean((data['body_au']-data['ref_body_au'])**2))])
    table('Results/Oscillation/Comparison',freq.header+' sampled_count peak_delta_au max_abs_au rms_au first_large_delta_ms first_mismatched_event pass',records)
    table('Results/Oscillation/BetweenCpp','id Hz native_count reference_count delta_first_ms max_abs_au rms_au',steps)
    for r in records:
        if r[0]=='012-A_tol-0' and r[4]==max(b['hz']):
            print(r[2],r[5],r[6:8],round(r[10],6),round(r[13],4),round(r[18],6),r[-1])

if __name__=='__main__':summarize(Path(sys.argv[1]))
