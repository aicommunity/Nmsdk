"""Identify the cost of the same model selection rules on previously assigned tasks."""
from pathlib import Path
import json
import sys
import csv
from .cohort_work import assign, source, METHODS, TASKS, read, hash_file
from .packet_family_study import require, digest, sealed
from .fixed_layout import layout
from .compare_c16 import groups
from .whole_cost import fields


def metrics(q):
    c=q['counts']
    used={k:v for k,v in c.items() if k not in ('transmitter','stem')}
    return dict(calls=sum(n for n,_,_ in used.values()),
                samples=sum(s for _,s,_ in used.values()),
                section_ticks=sum(u for _,_,u in used.values()),
                sensitive=sum(v[0] for k,v in used.items() if k in ('transfer_one','transfer_two','tangent')),
                stem=c.get('stem',[0])[0],stem_samples=c.get('stem',[0,0])[1])


def physical(q):
    if q.get('resistance')==344000000:
        end,sites=layout(q)
        return dict(end=end,sites=sorted(sites),ohms=q['resistance'])
    if 'unit_links' in q:
        return {k:q[k] for k in ('unit_links','synapse_ohms','turn_on','gain')}
    return {k:q.get(k,d) for k,d in [('site',None),('length',None),('tip',0),('middle_contacts',2),
            ('resistance',None),('shared_resistance',86000000),('distal_scale',1),('middle_scale',1)]}


def case(base,k,m,out,reference):
    root=source(base,k)
    study=sealed(root)
    policy=m.endswith('-policy')
    expected=None
    path=root/m
    if policy and k!='C32':
        expected=reference[k]['with_stem' if m[0]=='A' else 'structural_first']
        path=base/'D430'/k/m
        if not (path/'training.json').is_file():
            path=base/expected['source'] if expected and expected.get('source') else None
    d=metrics(out)
    fit=out.get('fit',{})
    d.update(choice=fit.get('policy_source'),status='refused',fp=None)
    accepted='error' not in out and fit.get('separated',True)
    if fit:d['parameters']=fields(m,fit)
    if expected:
        require(accepted,'prediction for '+k+m)
        d['forecast']=expected['threshold']
    if path is None:
        require(k in ('C18','C25') and m=='D-policy' and expected and 'missing' in expected,'unresolved')
        a=fit['request']
        t=read(base/'D424/forecast.json')[k]
        require(abs(expected['threshold']-float(t['accepted']))<1e-12,'forecast')
        if k=='C18':
            require(t['placement']==[a['length'],a['site'],a['tip_quarters'],a['middle_quarters']],'two shifts')
        else:
            require(a['branch_counts']==[0,4,4,4] and a['resistance']==344000000,'grouped')
        d.update(status='forecast_only')
        return d
    record=read(path/'training.json')
    d.update(origin=str(path.relative_to(base)),training=hash_file(path/'training.json'))
    require(study==sealed(path.parent),'assignment')
    if record['error']:
        require(not (path/'result.json').exists() and not accepted,'refused')
        if 'error' in out:require(out['error']==record['error'],'refusal stage')
        else:
            require(record['error']=='packet_training_gap' and record['windows']==2 and
                    physical(fit['request'])==physical(record['evidence']['request']),'failed project')
        return d
    require(accepted and record['windows']==51,'not admitted')
    model=json.loads(record['model'])
    require(physical(fit['request'])==physical(model['request']),'different proposal '+k+m)
    require(abs(fit['stability']['high']-model['late_max'])<1e-10,'late peak')
    h=(max(fit['stability']['low'],model['early_max'],model['foil_max'])+model['late_max'])/2
    require(abs(h-model['threshold'])<1e-10 and model['threshold']==record['proof']['threshold'],'threshold')
    if expected:require(abs(expected['threshold']-h)<1e-10,'old comparison')
    d.update(status='admitted',threshold=model['threshold'])
    if not (path/'result.json').exists():
        require(path==base/'D430'/k/m and expected and 'source' in expected,'missing verification')
        path=base/expected['source']
        previous=read(path/'training.json')
        saved=json.loads(previous['model'])
        proof=read(base/'D430/summary.json')['cases'][k][m]
        require(proof['source']==expected['source'] and proof['equal_train']==51 and proof['equal_cold']==1
                and proof['graph']==record['proof']['graph'] and expected['graph']==previous['proof']['graph']
                and sealed(path.parent)==study
                and physical(fit['request'])==physical(saved['request'])
                and previous['proof']['threshold']==model['threshold'],'reused calibration')
        d.update(matched=str(path.relative_to(base)),graph=proof['graph'],other_graph=expected['graph'],
                 matching_train=51,matching_cold=1)
        record=previous
    r=read(path/'result.json')
    rows=r['classified']
    groups(rows)
    require(r['complete'] and r['cold_equal'] and r['admission']==digest(record['proof']) and
            r['protocol']==study[0]['design'] and [x['ticks'] for x in rows]==[list(z.ticks) for z in study[1].test],
            'changed panel')
    target,=[x for x in rows if x['kind']=='target']
    fp=sum(bool(x['spikes']) for x in rows if x!=target)
    require(len(target['spikes'])==1 and target['spikes'][0]>=520 and fp==r['false_positives'],'verdict')
    d.update(fp=fp,onset=target['spikes'][0],record=hash_file(path/'result.json'))
    return d

def total(rows):
    a={k:sum(r[k] for r in rows) for k in ('calls','samples','section_ticks','sensitive','stem','stem_samples')}
    known=[r for r in rows if r['status']=='admitted']
    absent=sum(r['status']=='forecast_only' for r in rows)
    passed=sum(not r['fp'] for r in known)
    a.update(n=len(rows),available=len(known),refused=sum(r['status']=='refused' for r in rows),
             missing=absent,correct_range=[passed,passed+absent],fp=sum(r['fp'] for r in known),
             synapses=sum(r['parameters']['synapses'] for r in known),
             changed=sum(r['parameters']['non_nominal'] for r in known))
    return a


def compare(base,tmp):
    root=base/'D447'
    full=read(root/'output.json')['D444']
    jobs=assign(base)
    require(read(root/'inputs.json')==jobs and set(full)==set(jobs['D444']),'inputs')
    for f in (root/'D444').glob('*.h'):
        require(hash_file(f)==hash_file(base/'D444/fit'/f.name),'source')
    old=read(base/'D445/output.json')['C32']
    ref=read(base/'D429/summary.json')['known']
    matrix={}
    for k in TASKS:
        matrix[k]={}
        for m in METHODS:
            key=m if k=='C32' else m+'-'+k
            out=old[m] if k=='C32' else full[key]
            require(out['method']==key,'job name')
            matrix[k][m]=case(base,k,m,out,ref)
    summary={m:total([x[m] for x in matrix.values()]) for m in METHODS}
    parts={}
    for m in ['D-policy','A-policy']:
        for k in sorted({str(x[m]['choice']) for x in matrix.values()}):
            group={name:x for name,x in matrix.items() if str(x[m]['choice'])==k}
            parts[m+' '+k]=dict(tasks=list(group),data={i:total([x[i] for x in group.values()])
                                                        for i in METHODS if i[0]==m[0]})
    with (tmp/'cohort.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        labels=['status','origin','fp','onset','threshold','choice','calls','sensitive','samples',
                'section_ticks','stem','stem_samples']
        writer.writerow(['task','method',*labels])
        for name,group in matrix.items():
            for m,row in group.items():writer.writerow([name,m,*[row.get(k) for k in labels]])
    return dict(matrix=matrix,summary=summary,parts=parts)


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),indent=2,sort_keys=True,allow_nan=False))
