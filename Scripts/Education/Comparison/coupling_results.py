"""Compare measured signals. Distal port 3 and soma port 3 are different quantities."""
from coupling import *

def summarize(base):
    records=[];steps=[];inputs=[];ports=[]
    repeat=list(csv.DictReader((out/'Repeat.csv').open(encoding='utf-8-sig')))
    for b in json.loads(protocol.read_text())['batches']:
        multi=b['source']=='014'
        for folder,mode in [('baseline1','A'),('n02special','A_tol')]:
            model=Run(base/folder/b['source'],mode,0)
            for port in ([1,2] if multi else [1]):
                t,x=model.read('Two-output Pulse Generator',port)
                starts=t[1:][np.diff(x)>.5];ends=t[1:][np.diff(x)<-.5]
                expected=([.15] if port==1 else [.25]) if multi else [.2,.4,.6]
                if port==1:front=starts[0]
                assert len(starts)==len(ends) and np.allclose(starts[ends-starts>1.e-12],expected,atol=1.e-12,rtol=0.)
                for a,z in zip(starts,ends):
                    assert abs(z-a-.001)<1.e-12 or abs(z-a)<1.e-12
                    inputs.append([model.key,port,a,z,z-a,int(z-a>1e-12)])
            for c in b['cases']:
                uid=c['id'];cell=c['cell']
                t,v=model.read(cell,2 if multi else 1)
                mat=events(t,v)-front
                tm,ym=model.read(cell,3)
                assert tm[-1]==b['stop_s'] and np.array_equal(t,tm)
                for hz in b['hz']:
                    with np.load(out/f"{b['group']}-{uid}-{hz}.npz") as d:
                        key=inertia.checksum(d)
                        assert [r['numeric_sha256'] for r in repeat if r['cell']==uid and int(r['Hz'])==hz]==[key,key]
                        grid=d['end_s']
                        src,=events(grid,d['input'])[:1]-1/hz
                        assert abs(src-front)<1.e-12
                        a,r=relay_events(d,hz)
                        quantity='distal_au' if multi else 'body_au'
                        for impl,ev,k in [('PulseLib',a,''),('NArticleNeuron',r,'ref_')]:
                            row=compare(model.key,b['group'],cell,front,hz,impl,mat,ev-src)
                            y=d[k+quantity]
                            delta=np.interp(tm-front,np.r_[0,grid]-src,np.r_[0,y])-ym
                            peak=y.max()-ym.max()
                            bad=np.flatnonzero(abs(delta)>.0005)
                            passed=row[6]==row[7] and abs(row[10])<=.25 and abs(row[13])<=1 and abs(peak)<=.0005
                            records.append(row+[quantity,ym.max(),y.max(),peak,max(abs(delta)),np.sqrt(np.mean(delta**2)),
                                (tm[bad[0]]-front)*1000 if bad.size else None,passed])
                            if uid in ['Driver','Receiver']:
                                for port,col in [(4,c['Nd']+1),(5,0)]:
                                    ts,s=model.read(cell,port)
                                    ch=d[k+'channels'][:,col]
                                    err=np.interp(ts,np.r_[0,grid],np.r_[0,ch])-s
                                    ports.append([model.key,uid,hz,impl,port,max(abs(err)),np.sqrt(np.mean(err**2))])
                        if mode=='A_tol':
                            delta=d[quantity]-d['ref_'+quantity]
                            steps.append([uid,hz,len(a),len(r),max(abs(a-r))*1000 if len(a)==len(r) else None,
                                          max(abs(delta)),np.sqrt(np.mean(delta**2))])
    table('Results/Coupling/Comparison',freq.header+' quantity matlab_peak_au cpp_peak_au peak_delta_au max_abs_au rms_au first_large_delta_ms pass',records)
    table('Results/Coupling/ElectricPorts','series cell Hz implementation port max_abs_au rms_au',ports)
    table('Results/Coupling/Inputs','series port start_s end_s duration_s applied',inputs)
    table('Results/Coupling/BetweenCpp','id Hz native_count reference_count max_event_difference_ms max_abs_au rms_au',steps)
    aggregate=[]
    for mode in ['A','A_tol']:
        for hz in sorted({r[4] for r in records}):
            for group in ['Multistate','Electric']:
                rows=[r for r in records if r[4]==hz and r[1]==group and r[0].endswith('-'+mode+'-0')]
                if not rows:continue
                values=[max(abs(r[i]) for r in rows) for i in [10,13,14,20,21]]
                aggregate.append([mode,hz,group,len(rows),sum(r[-1] for r in rows),*values])
    table('Convergence/Coupling','mode Hz group n passed first_ms frequency_pct max_event_ms peak_au max_abs_au',aggregate)
    for r in aggregate:print(*r[:5],*[round(v,7) for v in r[5:]])
    assert all(r[-1] for r in records if r[4]==32000 and 'tol' in r[0])

if __name__=='__main__':summarize(Path(sys.argv[1]))
