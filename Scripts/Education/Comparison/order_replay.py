"""Replay mode-zero projects without rewriting the original scientific runs."""
from campaign import root,table,Path,np,sys,csv,exe,hashlib
import n01,n02_dendrites as dend,pacemaker as pace,coupling,inertia

out=root/'Results/Order'

def redirect(name,h,rows):
    assert name.startswith(('Results/','Convergence/'))
    table('Results/Order/'+name.removeprefix('Results/'),h,rows)

def replay(base,matlab):
    n01.folder=out/'N01'
    dend.out=out/'N02-dendrites'
    n01.table=dend.table=redirect
    n01.run(base/'N01',matlab/'baseline1',[])
    dend.run(base/'N02',matlab/'baseline1')
    for model in (pace,coupling):
        name=model.out.name
        inertia.run(base/name,model.protocol,out/name,model.prepare,model.traces)

if __name__=='__main__' and sys.argv[1]!='report':
    replay(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())

def signals(p):
    if p.suffix=='.npz':
        with np.load(p) as data:
            return {k:data[k] for k in data}
    import gzip
    with gzip.open(p,'rt') as f:
        names=f.readline().strip().split(',')
        data=np.loadtxt(f,delimiter=',',ndmin=2)
    assert len(names)==data.shape[1]
    return dict(zip(names,data.T))

def report(matlab):
    import coupling_results as cr
    import pacemaker_results as pr
    import json
    from matlab_results import Run,events,compare
    cr.table=redirect
    cr.out=out/'Coupling'
    cr.summarize(matlab)
    metrics=[]
    for mode,folder in [('A','baseline1'),('A_tol','n02special')]:
        model=Run(matlab/folder/'013',mode,0)
        for b in json.loads(pace.protocol.read_text())['batches']:
            for c in b['cases']:
                mat=events(*model.read(c['cell'],2))
                for hz in b['hz']:
                    data=signals(out/'Pacemaker'/f"{b['group']}-{c['id']}-{hz}.npz")
                    for impl,v in zip(('PulseLib','NArticleNeuron'),pr.relay_events(data,hz)):
                        r=compare(model.key,b['group'],c['cell'],0,hz,impl,mat,v)
                        metrics.append(r+[r[6]==r[7] and abs(r[10])<=.25 and abs(r[13])<=1])
    redirect('Results/Pacemaker/Comparison',pace.freq.header.replace('matlab_front_s','origin_s')+' timing_pass',metrics)
    checks=[];delta=[]
    def rows(path):
        with path.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
    for group,n in [('N01',14),('N02-dendrites',16),('Pacemaker',27),('Coupling',15)]:
        old=root/'Results'/group
        new=out/group
        paths=sorted([*new.glob('*.csv.gz'),*new.glob('*.npz')])
        assert len(paths)==n and len(rows(new/'Repeat.csv'))==2*n,(group,len(paths))
        for p in paths:
            src=old/p.name
            a=signals(src)
            b=signals(p)
            assert a.keys()==b.keys()
            differs=[]
            for key,x in a.items():
                y=b[key]
                assert x.shape==y.shape and np.isfinite(x).all() and np.isfinite(y).all()
                if np.array_equal(x,y):continue
                if group=='N01':
                    assert key.startswith('native_') or ('_ref_' not in key and key.startswith(('Soma','Dendrite'))),key
                elif group=='N02-dendrites':assert key.startswith('native_'),key
                else:assert key not in ('input','second','end_s') and not key.startswith('ref_'),key
                differs.append(key)
                d=x-y
                delta.append([group,p.name,key,np.nonzero(x!=y)[0][0],np.max(abs(d)),np.sqrt(np.mean(d*d))])
            checks.append([group,p.name,len(a),len(differs),len(next(iter(a.values()))),
                           hashlib.sha256(src.read_bytes()).hexdigest(),hashlib.sha256(p.read_bytes()).hexdigest()])
        prev=rows(old/'Comparison.csv')
        curr=rows(new/'Comparison.csv')
        assert len(prev)==len(curr)
        for x,y in zip(prev,curr):
            assert all(x[k]==y[k] for k in x if k in ['series','cell','case','implementation','cpp_Hz'] or k.startswith('matlab_'))
            if x['implementation']=='NArticleNeuron':assert x==y,(x,y)
        print(group,n,'changed series',sum(r[3]>0 for r in checks if r[0]==group),
              'changed comparisons',sum(x!=y for x,y in zip(prev,curr)))
    redirect('Results/Replays','group file signals changed_native_signals samples old_sha256 new_sha256',checks)
    redirect('Results/Changed-Signals','group file signal first_tick max_abs rms',delta)

if __name__=='__main__' and sys.argv[1]=='report':
    report(Path(sys.argv[2]).resolve())
