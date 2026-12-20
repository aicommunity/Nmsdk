"""C21 first attempt. Verify the predeclared selection, open controls and native traces."""
import json
import subprocess
import sys
from pathlib import Path
from .allocate_c21 import BINARY, verify, forecast, selection
from .compare_c16 import pair_ticks, windows, check_replay
from .compare_c17 import check_prediction
from .compare_c18 import axon, pairwise
from .compare_packet_families import native
from .compare_packet_restricted import freeze_lines, table
from .packet_family_study import require, observation, read, sealed, sha


def linear_bound(folder):
    """Primal and dual certificate of the D332 *local linear* upper bound."""
    lines=[x.split() for x in (folder/'D.txt').read_text().splitlines()]
    v=[list(map(float,x[2:])) for x in lines if x[0]=='linear']
    state=list(map(float,lines[0][1:]))
    m,d,r=state[5:8]
    limits=[(1000*(.98-m),1000*(1.02-m)),(1000*(.96-d),1000*(1.04-d)),
            (max(-20,1000*(r/86e6-1)),30)]
    a=[[10*(b-z) for b in t] for z,t in zip(v[0],zip(*v[1:]))]
    ref=(folder/'D-solve.txt').read_text().splitlines()
    x=list(map(float,ref[2].split()[1:]))
    dot=lambda p,q:sum(i*j for i,j in zip(p,q))
    require(len(x)==3 and all(lo<=z<=hi for z,(lo,hi) in zip(x,limits)) and
            min(z+dot(y,x) for z,y in zip(v[0][:-1],a[:-1]))>=-1e-14,'primal infeasible')
    # c = -u*a[1] - w*a[4] + k*(0,0,1). All multipliers must be nonnegative.
    p,q,c=a[1],a[4],a[-1]
    det=p[0]*q[1]-p[1]*q[0]
    u=(c[1]*q[0]-c[0]*q[1])/det
    w=(c[0]*p[1]-c[1]*p[0])/det
    k=c[2]+u*p[2]+w*q[2]
    bound=v[0][-1]+u*v[0][1]+w*v[0][4]+k*limits[2][1]
    value=v[0][-1]+dot(c,x)
    require(min(u,w,k)>=0 and bound<0 and abs(bound-value)<1.e-14 and
            abs(float(ref[1].split()[-1])-value)<1.e-14,'unverified D332 upper bound')
    return dict(initial=v[0][-1],best=value,upper=bound)


def open_checks(root,tmp):
    folder=root/'open'
    old=root.parent/'C20R'
    for tag in ('A','D'):
        text=(folder/(tag+'.in')).read_text()
        out=subprocess.check_output([tmp/('check_a273' if tag=='A' else 'check_d332')],
                                    input=text,text=True,timeout=240)
        require(out==(folder/(tag+'.txt')).read_text(),'open replay '+tag)
    prev=read(old/'summary.json')
    require(list(map(int,(folder/'D.in').read_text().split()))==prev['target'],'D332 target')
    info={'D332':linear_bound(folder)}
    targets=[]
    for name,file in [('C17','regression/C17R-A-joint.json'),('C20','A-edges/training.json'),
                      ('C14R','regression/C14R-A-if.json')]:
        prior=json.loads(read(old/file)['model'])
        p=folder/('A-'+name)/('A-'+name+'-train')
        task=read(p.with_suffix('.json'))
        targets.append(task['target'])
        require(task['target']==prior['request']['center'] and not task['inputs'] and
                task['train'] and not task['model'] and len(task['calibration'])==16,'open control')
        rows=[task['target'],*task['calibration']]
        txt=''.join(' '.join(map(str,row))+'\n' for row in rows)
        out=subprocess.check_output([tmp/'check_c21_fit','A-route'],input=txt,text=True,timeout=240)
        require(out==(p.parent/'before.txt').read_text(),'open control prediction')
        ref=dict(z.split(' ',1) for z in out.splitlines())
        a=prior['request']
        require(list(map(int,ref['settings'].split()[1:5]))==a['unit_links'] and
                list(map(float,ref['stem'].split()))==[a['gain'],a['turn_on']] and
                abs(float(ref['accepted'])-prior['threshold'])<1e-12,'prior settings')
        info[name]=dict(collision=int(ref['collision'].split()[0]),paths=a['unit_links'],
                        threshold=prior['threshold'],training_windows=0)
        if name=='C14R':continue
        obs,model,_,_=observation(p,p.with_suffix('.json'))
        cost=read(p/'usage.json')
        require(model['baseline']==task['baseline']==7 and task['binary']==BINARY and
                len(obs)==51 and cost['wall']<=task['limit']+2 and model['request']==a and
                model['threshold']==prior['threshold'] and model['collision']==info[name]['collision'],
                'native routing regression '+name)
        info[name].update(training_windows=51,cpu=cost['cpu'],wall=cost['wall'])
    require(targets==[list(map(int,t.split())) for t in (folder/'A.in').read_text().splitlines()],
            'A273 targets')
    return info


def training_difference(root,m,n):
    x=windows(root/m/(m+'-train'))
    y=windows(root/n/(n+'-train'))
    changes=[a!=b for a,b in zip(x,y)]
    require(len(changes)==51,'training length')
    return sum(changes)


def output(tmp,series,results,records,free,rows):
    cols=('training_windows train_wall train_cpu error observed onsets latency_ms fp threshold '
          'training_gap threshold_gap target_percent minimum_percent cpu').split()
    table([[series[m],m,*[v['pair']['gap'] if k=='training_gap' and 'pair' in v
           else v.get(k) for k in cols]] for m,v in results.items()],
          tmp/'comparison.csv',['source','method',*cols])
    table([[json.dumps(q['ticks']),q['kind'],*[json.dumps(records[m][i]['spikes'])
            if records[m] else 'refused' for m in results],
            *[free[m][i] for m in free]] for i,q in enumerate(rows)],
          tmp/'pairs.csv',['ticks','group',*results,*[m+' free peak' for m in free]])


def compare(root,tmp):
    c,d,h=sealed(root)
    distance=verify(root,root.parent/'C20R')
    pred=forecast(root,tmp)
    require(pred==read(root/'prediction.json'),'forecast')
    methods,ref=selection(pred)
    exp=read(root/'experiment.json')
    require(read(root/'selection.json')==dict(native=methods,reference=ref) and
            exp['methods']==methods and exp['binary']==BINARY and
            all(c[k]==exp[k] for k in ('design','sealed')) and
            not (root/'guard/plan.json').exists(),'experiment')
    prior=open_checks(root,tmp)
    results,records,free,changes={},{},{},{}
    for m in methods:
        r,rows=native(root,m)
        results[m]=r
        records[m]=rows
        check_prediction(pred[m],r)
        r['admitted']=bool(rows)
        if not rows:
            if 'pair' in r:r['peak_ticks']=pair_ticks(root/m/(m+'-train'),r['pair'])
            continue
        require(m.startswith('A-') and [z['ticks'] for z in rows]==[x.ticks for x in d.test],
                'test identity')
        free[m]=axon(root,tmp,m,r,rows,d)
        if m=='A-route':
            text=freeze_lines(root,m,r,rows)
            obs=[list(map(int,t.split()[4:8])) for t in text.splitlines()[1:]]
            require(obs==r['timing']['test'],'recorded starts')
            check_replay(rows,subprocess.check_output([tmp/'replay_packet_restricted'],
                         input=text,text=True,timeout=240))
            r['timing']['measured_test']=True
        if m!='A-S':
            q=pairwise(root,records,'A-S',m)
            q['different_training_traces']=training_difference(root,'A-S',m)
            changes['A-S to '+m]=q
    output(tmp,dict.fromkeys(methods,'C21'),results,records,free,records['A-S'])
    return dict(known_target=False,design=c['design'],sealed=c['sealed'],target=d.target.ticks,
                previous_inputs=len(h),distance=distance,open_controls=prior,results=results,
                changes=changes,controls=ref)


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
