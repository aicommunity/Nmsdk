"""Paired electrical and threshold interventions on one open frozen model at a time."""
import argparse
from collections import defaultdict
import gzip
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.areas import table
from TimeLearner.limits.labelled_reader import properties,verify,require,sha
from TimeLearner.limits.fixed_grid import encode
from TimeLearner.limits.protocol import YES,NO,classify
from TimeLearner.limits.threshold_groups import rule
from TimeLearner.limits.verify_structure_stage import read
from TimeLearner.packet_project_reader import observation
from TimeLearner.common_temporal_comparison import physical_events


def assess(fit, model, directory, exe, levels):
    if exe and not directory.exists():
        directory.mkdir()
        line=encode(fit,model)
        (directory/'model.txt').write_text(line)
        result=subprocess.run([exe.resolve()],input=line.encode(),stdout=subprocess.PIPE,timeout=900,check=True)
        with gzip.open(directory/'peaks.gz','xb') as f:
            f.write(result.stdout)
        (directory/'source.json').write_text(json.dumps(dict(exe=sha(exe),model=fit['model'],
                                              data=sha(directory/'peaks.gz'))))
    provenance=read(directory/'source.json')
    require(provenance['model']==fit['model'] and provenance['data']==sha(directory/'peaks.gz') and
            (directory/'model.txt').read_text()==encode(fit,model),'wrong graph')
    observed={tuple(x['ticks'][1:3]):x for x in fit['observations']}
    n,p=0.,1.
    counts={t:[0,0] for t in levels}
    with gzip.open(directory/'peaks.gz','rt') as f:
        for i in range(60,441):
            for j in range(i+40,481):
                x,y,a,b,c,k=next(f).split()
                before,after,tail=map(float,(a,b,c))
                require((int(x),int(y))==(i,j) and all(0<=v<1 for v in (before,after,tail)), 'bad grid')
                if (i,j) in observed:
                    o=observed.pop((i,j))
                    require(max(abs(z-o[key]) for key,z in zip(['early','late','tail'],
                            (before,after,tail)))<=1e-10,'wrong measurements')
                label=classify(fit['target'],(20,i,j,520),fit['rule'])[1]
                if label==YES:
                    n,p=max(n,before),min(p,after)
                elif label==NO:
                    n=max(n,before,after,tail)
                for t,count in counts.items():
                    count[0]+=int(label==YES and not before<t<=after)
                    count[1]+=int(label==NO and max(before,after,tail)>=t)
        require(not f.read() and not observed,'incomplete grid')
    return counts,n,p


def compare(name, dest, exe):
    dest.mkdir()
    folder=Path('parameter')
    base={'G04':'G04AT3-base','G11':'G11DT3-base','L09':'L09DT3'}[name]
    root=folder/'parents'/base
    records={}
    graphs=defaultdict(list)
    modes=['base','R','C','RC']
    if name!='L09':
        modes+=['fixed','joint','structure']
    for mode in modes:
        path=root if mode=='base' else folder/(name+mode)
        f=verify(path)
        require(f['success'],'no admitted graph')
        m=json.loads(properties(path/'project')['PacketModel'])
        if mode!='base':
            require(m['origin']==records['base'][0]['model'] and f['target']==records['base'][0]['target']
                    and m['passes'][0]['observations']==records['base'][1]['passes']
                    [records['base'][1]['selected']]['observations'],'different parent or training data')
        if mode in ('fixed','joint','structure'):
            prior=verify(folder/'old'/(base[:-4]+mode))
            require(all(f[k]==prior[k] for k in f if k not in ('name','binary','node','wall')),
                    'different from G')
        records[mode]=(f,m)
        graphs[json.dumps(m['request'],sort_keys=True)].append(mode)
    levels={f['threshold'] for f,m in records.values()}
    grids={}
    for variants in graphs.values():
        k=variants[0]
        f,m=records[k]
        grid=assess(f,m,folder/'maps'/(name+k),exe,levels)
        for v in variants:
            grids[v]=grid
    out=[]
    old=records['base'][0]['threshold']
    for mode,(f,m) in records.items():
        scores,n,p=grids[mode]
        t=f['threshold']
        selected=m['passes'][m['selected']]
        out.append(dict(target=name,mode=mode,choice=selected['purpose'],origin=records['base'][0]['model'],
                        model=f['model'],graph=json.dumps(m['request'],sort_keys=True),
                        node=f['node'],passes=len(m['passes']),presentations=m['presentations'],
                        windows=f['windows'],wall=f['wall'],threshold=t,train_score=selected['score'],
                        map_low=n,map_high=p,margin=min(t-n,p-t)/t,
                        original_miss=grids['base'][0][old][0],original_false=grids['base'][0][old][1],
                        old_threshold_miss=scores[old][0],old_threshold_false=scores[old][1],
                        nominal_miss=grids['base'][0][t][0],nominal_false=grids['base'][0][t][1],
                        missed=scores[t][0],false=scores[t][1]))
        print(name,mode,selected['purpose'],scores[old],grids['base'][0][t],scores[t],flush=True)
    table(dest/'effects.csv',out)


def threshold(name,dest):
    dest.mkdir()
    parent=Path('structural/before')/(name+'DT3-base')
    trial=Path('structural')/name
    shifted=trial.with_name(name+'group')
    cold=trial.with_name(name+'groupcold')
    out=[]
    for d in (parent,trial):
        f=verify(d)
        m=json.loads(properties(d/'project')['PacketModel'])
        b=f['measurement']
        correction=rule([r for r in f['observations'] if r['role']=='train'],b['low'],b['high'])
        new=correction['theta']
        scores,n,p=assess(f,m,d.parent/'maps'/d.name,None,{f['threshold'],new})
        out.append(dict(source=d.name,model=f['model'],original=f['threshold'],shifted=new,
                        state=correction['state'],before_miss=scores[f['threshold']][0],
                        before_false=scores[f['threshold']][1],after_miss=scores[new][0],
                        after_false=scores[new][1],low=n,high=p))
    g=verify(shifted)
    props=properties(shifted/'project')
    after=json.loads(props['PacketModel'])
    require(g['threshold']==new and m['passes']==after['passes'] and m['request']==after['request']
            and f['observations']==g['observations'],'structural changes in threshold comparison')
    job=read(cold/'job.json')
    require(not job['train'] and job['model']==props['PacketModel'] and job['binary']==g['binary'] and
            read(cold/'source.json')['trained_on']==sha(shifted/'job.json') and
            read(cold/'project/usage.json')['pid']!=read(shifted/'project/usage.json')['pid'],'reload')
    rows,recovered,_,_=observation(cold/'project',cold/'job.json')
    require(recovered==after and len(rows)==len(job['inputs']['windows']),'altered model')
    out[-1].update(confirmed=g['model'],cold=[(t,physical_events(r,t,new))
               for t,r in zip(job['inputs']['windows'],rows)])
    table(dest/'threshold.csv',out)
    print(out[-1])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('name')
    p.add_argument('dest',type=Path)
    p.add_argument('--exe',type=Path)
    p.add_argument('--threshold',action='store_true')
    a=p.parse_args()
    if a.threshold:
        threshold(a.name,a.dest)
    else:
        compare(a.name,a.dest,a.exe)
