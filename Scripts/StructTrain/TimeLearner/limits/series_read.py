"""Verify original L09 recordings. The training algorithm is never invoked by this reader."""
import argparse
from collections import defaultdict
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
from statistics import median
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.independent import read,sha,write,require,ARMS,BIN
from TimeLearner.limits.series_gate import binding
from TimeLearner.limits.series_export import check as verify_recovery
from TimeLearner.limits.series_test import checked,measurement
from TimeLearner.limits.series_controls import included,TESTS,measure
from TimeLearner.limits.labelled_reader import verify
from TimeLearner.limits.areas import inspect_grid,table
from TimeLearner.packet_project_worker import properties


def train_row(s,a,state):
    t=s['target']
    name=state['name']
    gaps=[j-i for i,j in zip(t,t[1:])]
    p=Path(name)
    u=read(p/'project/usage.json')
    r=dict(source=name,task=s['name'],arm=a,method=a[0],rule=a[1],version=int(a[2]),node=s['nodes'][a],
           t2=t[1],t3=t[2],intervals=' '.join(map(str,gaps)),shortest=min(gaps),
           group=str(gaps.index(min(gaps))+1) if min(gaps)<=60 else 'long',ties=gaps.count(min(gaps)),
           state=state['state'],admitted=int(state['state']=='model'),windows=state.get('windows'),
           cpu=u['cpu'],wall=u['wall'],rss_kib=u['rss_kib'],binding=sha(Path(name+'.frozen')))
    if state['state'] not in ('model','gap'):
        return r
    fit=verify(p)
    after=properties(p/'project')
    e=json.loads(after['PacketEvidence'])
    if after['PacketExportError']:
        new=verify_recovery(name)
        require(state['graph']=={k:sha(new/k) for k in state['graph']},'different recovered graph')
    r.update(edits=e['edits'],proposals=e['stability']['proposals'],search=e.get('presentations',0),
             physical=e.get('presentations',0)+fit['windows'],skipped=fit['skipped'],
             low=fit['measurement']['low'],high=fit['measurement']['high'],
             threshold=fit['threshold'],signal=fit['signal'],model=fit['model'],recovery=after['PacketExportError'])
    return r


def panel_metrics(rows):
    by=lambda k:[r for r in rows if r['group']==k]
    new=by('positive')
    repeat,=by('repeat')
    hits=[r['latency'] for r in new if r['latency']!='']
    near,remote=by('near'),by('remote')
    require(len(near)==len(remote)==16 and len({r['graph'] for r in rows})==1,'test strata or graph')
    return dict(controlled=1,solved=int(all(r['correct'] for r in rows)),repeat=repeat['correct'],
                repeat_delay=repeat['latency'],n_positive=len(new),miss=sum(r['missed'] for r in new),
                pos_error=sum(1-r['correct'] for r in new),n_negative=len(near+remote),
                false_near=sum(r['false'] for r in near),false_remote=sum(r['false'] for r in remote),
                fp=sum(r['false'] for r in near+remote),early_trials=sum(bool(r['early']) for r in rows),
                late_trials=sum(bool(r['late']) for r in rows),repeated_trials=sum(r['repeated'] for r in rows),
                median_delay=median(hits) if hits else None,graph=repeat['graph'])


def flow_metrics(name,rows):
    for r in rows:
        record=read(Path('flow-'+name)/'mixed'/(r['policy']+'.json'))
        grey=[x['end'] for x in record['truth'] if x['label']=='ungraded']
        count=sum(any(0<=spike-t<=500 for t in grey) for spike in record['actual']['extra'])
        r.update(extra_on_grey=count,extra_outside_grey=r['extra']-count)
    return rows


def inspect(s,a,packet,partial):
    name=s['name']+a
    data=defaultdict(list)
    if not Path(name+'.frozen').exists() and partial:
        return data
    frozen=binding(s,a)
    r=train_row(s,a,frozen)
    data['attempts'].append(r)
    r.update(controlled=0,solved=0)
    if not r['admitted']:
        require(packet is None,'unreleased model has control data')
        return data
    if packet is None and partial:
        return data
    p=checked(s,a,packet)
    for mode in ('panel','flow','grid'):
        done=Path(name+'.'+mode+'.done')
        if not done.exists() and partial:
            continue
        header=read(done)
        require(header['binary']==BIN and header['panel']==packet['sha'] and header['binding']==r['binding']
                and header['name']==name and header['mode']==mode,'invalid check record')
        r[mode+'_wall']=header['wall']
        if mode=='grid':
            grid,checks=inspect_grid(Path(name),verify(Path(name)))
            data['grid'].append(dict(source=name,**grid))
            data['probes'].extend(checks)
        else:
            with redirect_stdout(io.StringIO()):
                rows=measurement(name,mode,p)
            if mode=='panel':
                r.update(panel_metrics(rows))
                data['presentations'].extend(rows)
            else:
                data['streams'].extend(flow_metrics(name,rows))
    if r['controlled'] and data['streams']:
        require(all(y['graph']==r['graph'] for y in data['streams']),'stream network changed')
    if included(name):
        for tag in TESTS:
            path=Path(name+'.'+tag+'.done')
            if not path.exists() and partial:
                continue
            with redirect_stdout(io.StringIO()):
                rows=measure(name,tag)
            require(read(path)['model']==r['binding'] and read(path)['count']==len(rows),'wrong subgroup')
            data[tag].extend(rows)
    return data


def read_assignment(args):
    s,a,packet,partial=args
    return s['name']+a,inspect(s,a,packet,partial)


def node(files,out,partial,jobs=1):
    assignments=read(Path('tasks.json'))
    all_rows=defaultdict(list)
    released={}
    for f in files:
        tests=read(f)
        require(not set(tests).intersection(released),'twice released')
        released.update(tests)
    require(set(released)<={s['name']+a for s,a in assignments},'unassigned test')
    tasks=[(s,a,released.get(s['name']+a),partial)
           for s,a in sorted(assignments,key=lambda pair:pair[0]['name']+pair[1])]
    # Each worker reads its own recordings. Preserve task order across hosts.
    from contextlib import nullcontext
    from concurrent.futures import ProcessPoolExecutor
    with (ProcessPoolExecutor(jobs) if jobs>1 else nullcontext()) as pool:
        results=(pool.map if pool else map)(read_assignment,tasks)
        for name,block in results:
            for k,rows in block.items():
                all_rows[k].extend(rows)
            print(name,'checked',flush=True)
    out.mkdir()
    write(out/'results.json',all_rows)
    for k,records in all_rows.items():
        if records:
            table(out/(k+'.csv'),records)
    print({k:len(v) for k,v in all_rows.items()})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('releases',nargs='+',type=Path)
    p.add_argument('--partial',action='store_true')
    p.add_argument('--jobs',type=int,default=1,choices=range(1,17))
    a=p.parse_args()
    node(a.releases,a.out,a.partial,a.jobs)
