"""Frozen A and C responses on the prototype panel and a separate balanced sample."""
from matrix import *
from metrics import rows,physical
from run_matrix import build
from configs import manifest,inputs
import hashlib,math
classes={str(a['id']):a['class'] for a in manifest['dataset']}
assert classes['51']==classes['61']
classes['mean']=classes['51']
held=[x for c in (1,2,3) for x in sorted([k for k in classes if k not in keys and classes[k]==c],
      key=lambda k:hashlib.sha256(('iris-20261215-'+k).encode()).hexdigest())[:10]]
panel=keys+held
assert len(set(panel))==43
label='SynPanel'
root=work/label
def frozen(l,k,m):
    return work/'III'/f'{k}-A-1' if l=='Mixed' and m=='A' else folder(l,k,m,1)
def setup():
    runtime=root/'runtime'
    if not runtime.exists():shutil.copytree(work/'III/runtime',runtime)
    shutil.copyfile(build/'PanelValidation.exe',runtime/'APValidation.exe')
    (out/'panel-inputs.json').write_text(json.dumps({x:dict(group=classes[x],delays=inputs[x]) for x in panel},indent=2))
def job(args):
    l,k,m=args
    g=graphs(frozen(l,k,m))[1];ds=shape(g)
    src=root/'configs'/(l+k+m)
    src.mkdir(exist_ok=True,parents=True)
    for f in (base/l/k/'B').iterdir():
        if f.suffix not in ('.xml','.ini'):continue
        shutil.copyfile(f,src/f.name)
        if f.name in ['Parameters_00.xml','Model_00.xml']:
            xml=ET.parse(f)
            t=xml.find('.//Subject/Parameters')
            for n,a in [('DendriteLength','D'),('NumSynapse','S')]:
                t.find(n).text=' '.join(map(str,ds[a]))
            xml.write(src/f.name,encoding='utf-8')
    p=root/f'{l}{k}-{m}-1'
    # run_matrix copies XML/INI only. panel.ini contains plain numeric delays.
    (src/'panel.ini').write_text(''.join(' '.join(map(str,inputs[x]))+'\n' for x in panel))
    info=run(label,l+k,m,1,seconds=60,source=src,test=str(len(panel)))
    assert info['events'][-1].startswith('end,')
    assert all(identical(physical(g),physical(v)) for v in graphs(p).values())
    assert not trace(p)
    samples=rows(p/'wave.csv')
    assert len(samples)==len(panel)*2*1333
    response={}
    for i,x in enumerate(panel):
        block=samples[i*2666:i*2666+1333]
        active=samples[i*2666+1333:i*2666+2666]
        assert block[0][0]==2*i+1 and active[-1][0]==2*i+2
        for seq in [block,active]:
            starts=[next(a[1]/2000 for a in seq if a[j]>0) for j in range(10,15)]
            assert all(abs(t-.1-v)<.00101 for t,v in zip(starts,inputs[x])),(args,x,starts)
        response[x]=dict(peak=max(a[4] for a in block),spikes=[a[1]/2000 for j,a in enumerate(active) if a[3]>0 and (not j or active[j-1][3]<=0)])
    ref=peaks(frozen(l,k,m))
    # The absolute start tick differs from the training run. Keep both values for comparison.
    assert ref[1]['sum']>0 and response[k]['peak']>0
    (p/'scores.json').write_text(json.dumps(response))
    return response
def tasks():
    return [(l,k,m) for k in keys for l in labels for m in 'AC' if m=='A' or shape(graphs(frozen(l,k,'C'))[1])!=shape(graphs(frozen(l,k,'A'))[1])]
if __name__=='__main__':
    setup()
    jobs=tasks()
    if sys.argv[1]=='pilot':jobs=jobs[:1]
    with ThreadPoolExecutor(int(sys.argv[2])) as pool:
        for _ in pool.map(job,jobs):pass
