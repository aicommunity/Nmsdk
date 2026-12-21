"""D345 / A283. First attempts only, actual projects only. No imputed negatives."""
import json
from pathlib import Path
from statistics import median
import sys
from .packet_family_study import require, read, sha, digest
from .compare_packet_restricted import table

BASE=('D-S','D-RC','D-full','A-S','A-RC','A-full')
NAMES=('S25-N','C16','C17','C18','C19','C20','C21','C22','C23','C24','C25','C26','C27','C29','C30','C31','C32','C35')
MORE=('D-split','D-restore','A-route','A-joint','D-first','D-scale','A-coupled','D-staged','D-fixed','D-displaced','D-policy','A-policy')
COLUMNS='task method training_windows error target fp joint latency_ms train_cpu cycle_cpu model graph'.split()


def report(root,where,stop):
    rows={}
    decision={}
    builds={}
    registration={}
    for task in NAMES[:NAMES.index(stop)+1]:
        path=root/'S25'/task if task=='S25-N' else root/task
        config=read(path/'experiment.json')
        decl=read(path/'declaration.json') if (path/'declaration.json').exists() else read(path/'sealed/allocation.json')['declaration']
        require(decl['name']==task and not decl['known_target'] and not decl.get('require_middle',False)
                and not decl.get('close_pair',False) and config['binary']==decl['binary']
                and set(BASE).issubset(config['methods']),'not a full first attempt')
        builds[task]=config['binary']
        registration[task]=config['design']
        reference=None
        for m in BASE+MORE:
            if m not in config['methods']:continue
            base=path/m
            job=read(base/(m+'-train.json'))
            q=read(base/'training.json')
            require(q['variant']==m and job['train'] and not job['model'] and not job['inputs']
                    and job['binary']==config['binary'] and len(job['calibration'])==16,'fit identity')
            v=dict(task=task,method=m,training_windows=q['windows'],error=q['error'],train_cpu=q['cpu'])
            rows[task,m]=v
            if q['error']:
                require('released' not in q and not (base/'result.json').exists(),'failed model released')
                continue
            r=read(base/'result.json')
            require(q['windows']==51 and q['sha']==digest(q['proof'])==r['admission'] and
                    r['protocol']==config['design'] and r['complete'] and r['cold_equal'] and
                    len(r['classified'])==33 and len(r['costs'])==4,'incomplete panel')
            obs=r['classified']
            panel=[x['ticks'] for x in obs]
            if reference is None:reference=panel
            require(panel==reference and len(set(map(tuple,panel)))==33,'different order')
            tp,=[x for x in obs if x['kind']=='target']
            require(tp['ticks']==job['target'] and tp['spikes']==r['target']['spikes'],'target')
            neg=[x for x in obs if x['kind']!='target']
            fp=[x for x in neg if x['spikes']]
            require(len(neg)==32 and len(fp)==r['false_positives'],'negative count')
            hit=len(tp['spikes'])==1 and tp['spikes'][0]>=520
            decision[task,m]=[bool(x['spikes']) for x in neg]
            v.update(target=int(hit),fp=len(fp),joint=sum(x['kind']=='both' for x in fp),
                     latency_ms=(tp['spikes'][0]-520)/20 if hit else None,
                     cycle_cpu=sum(round(x*1e6) for x in [q['cpu'],*[cost['cpu'] for cost in r['costs']]])/1e6,
                     graph=r['graph'],model=sha(base/'training.json'))
    require(len(set(registration.values()))==len(registration),'repeat task')
    summary={}
    for m in BASE+MORE:
        allfits=[v for (k,a),v in rows.items() if a==m]
        if not allfits:continue
        judged=[v for v in allfits if not v['error']]
        summary[m]=dict(attempts=len(allfits),admitted=len(judged),
            with_target=sum(v['target'] for v in judged),
            correct_runs=sum(v['target'] and not v['fp'] for v in judged),
            fp=sum(v['fp'] for v in judged) if judged else None,
            joint=sum(v['joint'] for v in judged) if judged else None,
            negatives=32*len(judged),refused=[v['task'] for v in allfits if v['error']],
            median_latency_ms=median(v['latency_ms'] for v in judged) if judged and all(v['target'] for v in judged) else None,
            median_cycle_cpu=median(v['cycle_cpu'] for v in judged) if judged else None)
    pairs={}
    for a,b in [('D-S','D-RC'),('D-RC','D-full'),('D-full','A-full'),('A-S','A-RC'),
                ('A-S','A-full'),('A-S','A-route'),('D-split','D-RC'),('D-split','D-restore'),
                ('D-first','D-RC'),('D-first','D-full'),('D-first','A-route'),('D-scale','D-first'),('D-scale','D-RC'),('D-scale','A-route'),
                ('A-S','A-coupled'),('A-full','A-coupled'),('D-scale','A-coupled'),
                ('D-RC','D-staged'),('D-full','D-staged'),('D-staged','A-coupled'),('A-RC','A-full'),
                ('D-fixed','A-coupled'),('D-fixed','D-RC'),('D-fixed','D-staged'),
                ('D-S','D-fixed'),('D-fixed','D-full'),
                ('D-displaced','A-coupled'),('D-displaced','D-RC'),('D-displaced','D-staged'),
                ('D-S','D-displaced'),('D-displaced','D-full'),
                ('D-policy','A-policy'),('D-S','D-policy'),('D-RC','D-policy'),('D-full','D-policy'),
                ('A-S','A-policy'),('A-RC','A-policy'),('A-full','A-policy')]:
        both=[k for k in registration if (k,a) in rows and (k,b) in rows]
        if not both:continue
        sc=[k for k in both if (k,a) in decision and (k,b) in decision]
        diff=[(x,y) for k in sc for x,y in zip(decision[k,a],decision[k,b])]
        pairs[a+' to '+b]=dict(both_ran=both,both_scored=sc,
            only_left=[k for k in both if (k,a) in decision and (k,b) not in decision],
            only_right=[k for k in both if (k,b) in decision and (k,a) not in decision],
            removed=sum(x and not y for x,y in diff) if diff else None,
            added=sum(y and not x for x,y in diff) if diff else None,
            delta_cpu={k:round(rows[k,b]['cycle_cpu']-rows[k,a]['cycle_cpu'],6) for k in sc},
            delta_ms={k:round(rows[k,b]['latency_ms']-rows[k,a]['latency_ms'],2) for k in sc
                      if rows[k,a]['target'] and rows[k,b]['target']})
    table([[v.get(key) for key in COLUMNS] for v in rows.values()],where/'first_attempts.csv',COLUMNS)
    return dict(methods=summary,pairs=pairs,designs=registration,builds=builds)


if __name__=='__main__':
    print(json.dumps(report(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]),sort_keys=True,allow_nan=False,indent=2))
