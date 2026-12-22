"""Audit one G assignment at a time from recordings, including failures and graph re-use."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.cycle_allocate import HOSTS,variants,read,sha,write,require,code,CURRENT,PRIOR
from TimeLearner.limits.cycle_gate import properties,verify,guard_panel,report,panel
from TimeLearner.limits.cycle_fit import decision
from TimeLearner.limits.cycle_release import release
from TimeLearner.limits.cycle_test import source_key,flow_requested,stream_trial
from TimeLearner.limits.series_read import panel_metrics,flow_metrics
from TimeLearner.limits.areas import inspect_grid,table
from TimeLearner.limits.cycle_compare import compare
from TimeLearner.limits.check_history import categorize

REGISTER='d0d914019219d1dde078a49098ff46174da252bc92050bb9decf4e4a9887cfe3'


def train(k,s,a,v,proof,results):
    p=Path(k)
    t=s['target']
    gaps=[j-i for i,j in zip(t,t[1:])]
    short=min(gaps)
    require((short<=60)==(int(k[1:3])%2==0),'wrong interval group')
    state=proof['state']
    r=dict(source=k,task=s['name'],arm=a,method=a[0],rule=a[1],version=int(a[2]),variant=v,
           node=s['nodes'][a],t2=t[1],t3=t[2],intervals=' '.join(map(str,gaps)),
           shortest=short,stratum='short' if short<=60 else 'long',
           state=state,admitted=int(state=='model'),controlled=0,solved=0,
           binding=sha(Path(k+'.frozen')),binary=proof.get('binary'),windows=proof.get('windows'))
    if state in ('blocked','blocked_scope'):
        require(not p.exists(),'unexpected project')
        return r
    u=read(p/'project/usage.json')
    r.update(cpu=u['cpu'],wall=u['wall'],rss_kib=u['rss_kib'])
    if state not in ('model','gap'):
        return r
    f=verify(p)
    e=json.loads(properties(p/'project')['PacketEvidence'])
    low,high=f['measurement']['low'],f['measurement']['high']
    r.update(search=e.get('presentations',0),physical=e.get('presentations',0)+f['windows'],
             skipped=f['skipped'],low=low,high=high,theta=f['threshold'],train_gap=high-low,
             train_margin_ppm=1e6*(high-low)/(high+low) if high+low>0 else None,
             weak=f['weak'],limiter=f['limiter'],selected=e.get('selected'),signal=f['signal'],
             model=f['model'],graph=proof.get('graph'),origin=proof.get('origin'),
             request=json.dumps(e.get('request'),sort_keys=True))
    for i,stage in enumerate(e.get('passes',[])):
        results['search'].append(dict(source=k,step=i,chosen=int(e.get('selected')==i),
            purpose=stage.get('purpose'),score=stage.get('score'),request=json.dumps(stage.get('request'),sort_keys=True)))
    return r


def replay(k,mode,pkt,binary):
    if mode=='grid':
        g,probes=inspect_grid(Path(k),verify(Path(k)))
        raw=read(Path('grid')/k/'summary.json')
        require(g['hit']<=g['positive'] and g['false']<=g['negative'],'grid counts')
        return dict(**g,gap=raw['high']-raw['low'],grid_miss=g['positive']-g['hit'],
                    grid_solved=int(g['hit']==g['positive'] and not g['false'])),probes
    opt=argparse.Namespace(source=Path(k),output=Path(mode+'-'+k),binary_sha=binary,jobs=1,
                           exe=None,loader=[],modes=['mixed'],seconds=20,seed=pkt['seed'])
    with redirect_stdout(io.StringIO()):
        rows=panel(opt,pkt['inputs']) if mode=='panel' else stream_trial.measure(opt)
        report(opt,rows)
    if mode=='panel':
        return panel_metrics(rows),rows
    return {},flow_metrics(k,rows)


def matching(k,src,node,summary):
    # The same events are classified twice. Flags describe temporal overlap,
    # and are neither exclusive nor evidence of causal attribution.
    folder=Path('flow-'+src)
    policy=summary['policy']
    details=read(folder/'mixed'/(policy+'.json'))
    fired=dict(details['actual']['pairs'])
    observations=categorize(folder,k,policy)
    counts={tag:sum(x['kind']==tag for x in observations) for tag in ('hit','miss','extra')}
    require(all(summary[tag]==value for tag,value in counts.items()),'inconsistent matching')
    require(sum(x.get('repeat',False) for x in observations)==summary['repeat'] and
            sum(x.get('grey',False) for x in observations)==summary['extra_on_grey'],'wrong flags')
    for x in observations:
        require(x['design']==summary['design'],'different stream input')
        e=x['event']
        r=dict(x,recorded=src,node=node,source=k)
        if x['kind']!='extra':
            r['surviving']=e in details['surviving']
            r['delay_ms']=(fired[e]-e)/20 if e in fired else None
        yield r


def inspect(task):
    path,s,a,packets,relay=task
    saved=Path.cwd()
    os.chdir(path)
    try:
        results=defaultdict(list)
        cache={}
        proofs={}
        for v in variants(a):
            k=s['name']+a+'-'+v
            proof=decision(s,a,v)
            proofs[k]=proof
            require(read(Path(k+'.frozen'))==proof,'changed freeze '+k)
            r=train(k,s,a,v,proof,results)
            results['attempts'].append(r)
            first=results['attempts'][0]
            for metric in ('physical','cpu','wall'):
                if r.get(metric) is not None:
                    r['total_'+metric]=r[metric]+(first[metric] if v not in ('previous','base') else 0)
            require((k in packets)==bool(r['admitted']),'wrong admission')
        for r in results['attempts']:
            k=r['source']
            if k in packets:
                require(r['binding']==packets[k]['seal'] and r['graph']==packets[k]['graph']
                        and code(guard_panel(s,a,packets[k]['packet']))==packets[k]['identity'],'unbound release')
            for mode,name in [('panel','presentations'),('grid','probes'),('flow','streams')]:
                def stamp(x):
                    return Path(x+'.'+mode+'.done')
                if not r['admitted'] or (mode=='flow' and not flow_requested(k)):
                    require(not stamp(k).exists(),'unexpected measurement')
                    continue
                d=read(stamp(k))
                src=d['source']
                require(src in proofs and src in packets and read(stamp(src))['source']==src and
                        source_key(k,packets[k],proofs[k])==source_key(src,packets[src],proofs[src]) and
                        all(d[x]==packets[k][x] for x in ('identity','seal','graph')),'wrong source '+k)
                if (src,mode) not in cache:
                    cache[src,mode]=replay(src,mode,packets[src]['packet'],proofs[src]['binary'])
                info,rows=cache[src,mode]
                test_node=relay.get(src,s['nodes'][a])
                r.update({mode+'_wall':d['wall'],mode+'_source':src,mode+'_node':test_node})
                if mode=='grid':
                    results['grid'].append(dict(source=k,recorded=src,node=test_node,**info))
                    r.update({name:info[name] for name in ('grid_miss','grid_solved','false','positive',
                                                          'negative','premature','margin_ppm','gap')})
                else:
                    require(all(row['graph']==r['graph'] for row in rows),'wrong physical graph')
                    r.update(info)
                if mode=='flow':
                    for row in rows:
                        results['matching'].extend(matching(k,src,test_node,row))
                results[name].extend(dict(row,source=k,recorded=src,node=test_node) for row in rows)
        return results
    finally:
        os.chdir(saved)


def complete_records(d,packets):
    # Disjoint waves may leave a later alias without its own completion
    # stamp. Reconstruction requires a native run with the full binding.
    bygraph=defaultdict(list)
    for k,r in sorted(packets.items()):
        lock=read(d/(k+'.frozen'))
        bygraph[source_key(k,r,lock)].append(k)
    for keys in bygraph.values():
        for mode in ('panel','grid','flow'):
            if mode=='flow' and not flow_requested(keys[0]):
                continue
            def path(k):
                return d/(k+'.'+mode+'.done')
            originals=[]
            for k in keys:
                if path(k).exists():
                    stamp=read(path(k))
                    require(stamp['source'] in keys and all(stamp[name]==packets[k][name]
                            for name in ('graph','identity','seal')),'unbound completion')
                    if stamp['source']==k:
                        require(stamp['wall']>0 and stamp['start']>0,'missing elapsed cost')
                        originals.append(k)
            require(len(originals)==1,'native run missing or repeated '+str((mode,keys)))
            for k in keys:
                if not path(k).exists():
                    row=packets[k]
                    write(path(k),dict(source=originals[0],identity=row['identity'],graph=row['graph'],
                                        seal=row['seal'],wall=0.))


def assignments(root,n):
    d=root/f'n{n}'
    protocol=root/'G20'
    tasks=read(d/'tasks.json')
    require(tasks==read(protocol/f'node{n}.json'),'unregistered assignment')
    claims={k:dict(seal=sha(f),proof=read(f))
            for s,a in tasks for v in variants(a) for k in [s['name']+a+'-'+v] for f in [d/(k+'.frozen')]}
    require(set(p.stem for p in d.glob('G*.frozen'))==set(claims),'extra models')
    with TemporaryDirectory() as tmp:
        part=Path(tmp)/'claims'
        allowed=Path(tmp)/'packets'
        write(part,claims)
        release(protocol,root/'protocol9',REGISTER,n,part,allowed)
        packets=read(allowed)
        require(packets==read(d/'tests-z.json'),'different release')
    complete_records(d,packets)
    relay={}
    for file in sorted(d.glob('relay-*.json')):
        for k,r in read(file).items():
            require(r==packets[k] and k not in relay,'unregistered relay')
            relay[k]=int(file.name.split('-')[1])
            require(relay[k] in HOSTS and relay[k]!=n,'invalid second node')
    return [(d,s,a,{k:v for k,v in packets.items() if k.startswith(s['name']+a+'-')},relay)
            for s,a in tasks]


def cells(p,q,theta):
    import gzip
    result=dict(points=0,max_abs=0.,changed_maxima=0,changed_timing=0,changed_decisions=0)
    with gzip.open(p,'rt') as original,gzip.open(q,'rt') as repeat:
        for record in original:
            a,b=record.split(),next(repeat).split()
            require(a[:2]==b[:2] and len(a)==len(b)==6,'grid coordinates')
            x,y=[list(map(float,row[2:5])) for row in (a,b)]
            delta=max(abs(i-j) for i,j in zip(x,y))
            result['max_abs']=max(result['max_abs'],delta)
            result['changed_maxima']+=int(delta!=0)
            result['changed_timing']+=int(a[5]!=b[5])
            def first(u):
                return next((i for i,v in enumerate(u) if v>=theta),3)
            result['changed_decisions']+=int(first(x)!=first(y))
            result['points']+=1
        require(not repeat.read() and result['points']==72771,'grid coverage')
    return result


def repetition(root,data):
    import gzip
    from copy import deepcopy
    path=root/'repeat21'
    s,a=next((s,a) for s,a in read(root/'G20/node4.json') if s['name']+a=='G02AT3')
    other=deepcopy(s)
    other['nodes'][a]=12
    require(read(path/'tasks.json')==[[other,a]],'unregistered repeat')
    repeat=read(path/'tests-r.json')
    original=read(root/'n4/tests-z.json')
    require(set(repeat)=={'G02AT3-base','G02AT3-fixed'},'repeat population')
    old=Path.cwd()
    os.chdir(path)
    try:
        for k,r in sorted(repeat.items()):
            v=k.split('-')[1]
            proof=decision(other,a,v)
            f=Path(k+'.frozen')
            require(proof==read(f) and r==dict(original[k],seal=sha(f)),'repeat release')
            first=read(root/'n4'/f)
            fields=('state','arm','target','procedure','binary','model','graph','theta','signal','windows')
            require(all(proof[x]==first[x] for x in fields),'relearning differs')
            parent=next(x for x in data['attempts'] if x['source']==k)
            entry=dict(source=k,original=4,repeat=12,model=proof['model'],graph=proof['graph'],
                       theta=proof['theta'],training_signal=proof['signal'])
            for mode,name in [('panel','presentations'),('grid','probes'),('flow','streams')]:
                done=read(Path(k+'.'+mode+'.done'))
                require(done['source']==k and all(done[x]==r[x] for x in ('graph','identity','seal')),
                        'wrong replay graph')
                info,rows=replay(k,mode,r['packet'],proof['binary'])
                original_rows=[x for x in data[name] if x['source']==k]
                require(len(rows)==len(original_rows) and rows,'repeat length')
                src=parent[mode+'_source']
                require(parent[mode+'_node']==4,'replay must be cross-host')
                for first_row,new in zip(original_rows,rows):
                    require(all(first_row[x]==val for x,val in new.items() if x not in ('source','model') and
                                not (mode=='grid' and x=='error')),
                            'different '+mode+' measurements')
                if mode=='grid':
                    base=root/'n4/grid'
                    old_peaks=base/src/'peaks.gz'
                    on_repeat=Path('grid')/k
                    same=Path('same')/k
                    aux=read(base/src/'source.json')
                    ref=read(same/'source.json')
                    require(aux['exe']==ref['exe'] and ref['data']==sha(same/'peaks.gz') and
                            aux['model']==ref['model']==proof['model'] and
                            (base/src/'model.txt').read_bytes()==(same/'model.txt').read_bytes() and
                            gzip.decompress(old_peaks.read_bytes())==gzip.decompress((same/'peaks.gz').read_bytes()),
                            'changed grid under identical program')
                    delta=cells(old_peaks,on_repeat/'peaks.gz',proof['theta'])
                    require(delta['max_abs']<=1e-10 and not delta['changed_decisions'] and
                            not delta['changed_timing'],'grid response changed')
                    entry.update(**delta,original_grid=aux['exe'],repeat_grid=read(on_repeat/'source.json')['exe'],
                                 same_grid_bytes=True)
                    for row in rows:
                        case=row['case']
                        require(sha(base/('probe-'+src)/case/'Signals/trace.csv')==
                                sha(Path('grid')/('probe-'+k)/case/'Signals/trace.csv'),'probe recording')
                    entry['grid_cells']=72771
                if mode=='panel':
                    near=[row for row in rows if row['group']=='near']
                    entry['nearest']=min(row['d'] for row in near)
                    entry['near_count']=len(near)
                entry[mode+'_rows']=len(rows)
            data['replication'].append(entry)
    finally:
        os.chdir(old)


def audit(root,out,jobs):
    tasks=[item for n in HOSTS for item in assignments(root,n)]
    require(len(tasks)==56,'expected 56 initial assignments')
    data=defaultdict(list)
    with ProcessPoolExecutor(jobs) as pool:
        for i,block in enumerate(pool.map(inspect,tasks)):
            for name,rows in block.items():
                data[name].extend(rows)
            print('verified',i+1,flush=True)
    require(len(data['attempts'])==252 and len({r['source'] for r in data['attempts']})==252,
            'missing assignments')
    repetition(root,data)
    compare(data)
    out.mkdir()
    for name,rows in sorted(data.items()):
        if rows:
            table(out/(name+'.csv'),rows)
        print(name,len(rows))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--jobs',type=int,default=5,choices=range(1,17))
    a=p.parse_args()
    audit(a.root.resolve(),a.output.resolve(),a.jobs)
