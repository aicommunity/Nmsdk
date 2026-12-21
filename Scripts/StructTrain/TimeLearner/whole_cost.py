"""First-try cost, including failed training. Never count replays as observations."""
from pathlib import Path
from collections import Counter
import json
import sys
from .compare_c16 import groups
from .compare_packet_restricted import table
from .packet_family_study import require, read, digest
from .first_attempts import BASE, MORE, NAMES


def fields(m,fit):
    if not fit:return dict(form='no proposal')
    c=fit['request']
    stage=fit.get('selected_baseline',fit.get('baseline',0))
    if m=='A-policy':stage=fit['policy_source']
    changes=dict(edits=fit.get('edits'),first_edits=fit.get('structural_edits'),
                 refinement_proposals=fit['stability']['proposals'],mode=stage)
    if m=='D-eighths':
        tip,mid=c['tip_eighths'],c['middle_eighths']
        require(c['resistance']==688000000 and abs(tip)<=8 and abs(mid)<=8,'group sizes')
        return dict(form='close groups',synapses=24,sites=3+int(0<abs(tip)<8)+int(0<abs(mid)<8),
                    non_nominal=0,cable_end=c['length']+int(tip>0)-int(tip==-8),**changes)
    if m.startswith('D-'):
        if m in ('D-fixed','D-displaced') or (m=='D-policy' and fit['policy_source']==18):
            from .fixed_layout import layout
            end,contacts=layout(c)
            return dict(form='fixed groups',synapses=len(contacts),sites=len(set(contacts)),
                        non_nominal=0,cable_end=end,**changes)
        parts=c.get('branch_counts')
        if parts:
            require(sum(parts)==12 and c['resistance']==344000000,'structural mode')
            return dict(form='split',synapses=12,sites=4,non_nominal=0,cable_end=c['tip'],**changes)
        params=[c['resistance']!=86000000,c.get('shared_resistance',86000000)!=86000000,
                c['middle_scale']!=1,c['distal_scale']!=1]
        extension=bool(c.get('tip',0))
        return dict(form='branch',cable_end=c.get('tip',c['length']),
                    sites=3+int(extension),synapses=2+c.get('middle_contacts',2)+int(extension),
                    non_nominal=sum(params),**changes)
    paths=c.get('unit_links',c.get('delays'))
    require(len(paths)==4 and paths[3]==40,'fixed terminal path')
    stem=int(c['gain']!=2.1598832842500046)+int(c['turn_on']!=.019279869369902336)
    r=sum(x!=86000000 for x in c.get('synapse_ohms',[86000000]*4))
    return dict(form='chains' if 'unit_links' in c else 'delays',synapses=4,
                links=sum(paths) if 'unit_links' in c else None,stem=stem,resistors=r,
                non_nominal=stem+r,**changes)


def series(root,tmp,stop):
    tasks=NAMES[:NAMES.index(stop)+1]
    cohort={}
    for task in tasks:
        folder=root/'S25'/task if task=='S25-N' else root/task
        exp=read(folder/'experiment.json')
        decl=(read(folder/'declaration.json') if (folder/'declaration.json').exists()
              else read(folder/'sealed/allocation.json')['declaration'])
        require(decl['name']==task and not decl['known_target']
                and not decl.get('require_middle',False) and not decl.get('close_pair',False)
                and set(BASE).issubset(exp['methods']),'original first attempts only')
        common=None
        for m in BASE+MORE:
            if m not in exp['methods']:continue
            base=folder/m
            fit=read(base/'training.json')
            job=read(base/(m+'-train.json'))
            require(job['binary']==exp['binary'] and not job['model'] and not job['inputs']
                    and job['train'] and fit['variant']==m,'fresh training')
            fail=fit['error']
            params=fit['evidence'] if fail else json.loads(fit['model'])
            item=dict(task=task,m=m,error=fail,windows=fit['windows'],cpu_us=round(fit['cpu']*1e6),
                      threshold=None if fail else params['threshold'],**fields(m,params))
            cohort.setdefault(m,[]).append(item)
            if fail:
                require(not (base/'result.json').exists(),'unauthorised score')
                continue
            r=read(base/'result.json')
            require(r['protocol']==exp['design'] and r['complete'] and r['cold_equal'] and
                    r['admission']==digest(fit['proof']) and len(r['costs'])==4,'admission')
            rows=r['classified']
            target,=[z for z in rows if z['kind']=='target']
            panel=[t['ticks'] for t in rows]
            if common is None:common=panel
            require(panel==common and target['ticks']==job['target'],'identical panel')
            by=groups(rows)
            count=sum(by.values())
            require(count==r['false_positives'],'wrong totals')
            spikes=target['spikes']
            hit=len(spikes)==1 and spikes[0]>=520
            item.update(hit=hit,fp=count,complete=hit and count==0,**by)
            item['cpu_us']+=sum(round(t['cpu']*1e6) for t in r['costs'])
    cols=('task m mode form non_nominal stem resistors sites synapses links cable_end threshold '
          'first_edits edits refinement_proposals windows error hit fp second third both other complete cpu_us').split()
    table([[q.get(k) for k in cols] for rows in cohort.values() for q in rows],tmp/'whole_cost.csv',cols)
    summary={}
    for m,rows in cohort.items():
        judged=[x for x in rows if not x['error']]
        n=sum(x['complete'] for x in judged)
        total=sum(x['cpu_us'] for x in rows)
        summary[m]=dict(tasks=[x['task'] for x in rows],admitted=len(judged),correct=n,
                        fp=sum(x['fp'] for x in judged) if judged else None,
                        spent_cpu=total/1e6,refusal_cpu=sum(x['cpu_us'] for x in rows if x['error'])/1e6,
                        cpu_per_success=round(total/n/1e6,6) if n else None,
                        changes=dict(Counter(str(x['non_nominal']) for x in judged)))
    return summary


if __name__=='__main__':
    print(json.dumps(series(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]),sort_keys=True,allow_nan=False,indent=2))
