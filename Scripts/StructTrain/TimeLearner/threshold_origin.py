"""D350 and A288. Remove the training floor from threshold calibration only.
All fits, inputs, pulse configurations and stored decisions stay frozen.
Equation-level first crossings do not predict the number of repeated spikes.
"""
from pathlib import Path
import json
import subprocess
import sys
from .packet_family_study import require, read, digest
from .first_attempts import NAMES
from .compare_c16 import groups
from .compare_packet_restricted import table


def replay(tmp,q,ref,level,rows,method=None):
    if method=='D-eighths':
        cmd=[tmp/'replay_eighths']
        params=[q['site'],q['length'],q['tip_eighths'],q['middle_eighths'],level]
    elif method in ('D-fixed','D-displaced') or (method=='D-policy' and q['resistance']==344000000):
        from .fixed_layout import arguments
        cmd=[tmp/'replay_fixed']
        params=arguments(q,level)
    elif 'branch_counts' in q:
        cmd=[tmp/'split_contacts','test']
        params=[ref['position'],level]
    elif q.get('synapse_ohms',[86000000]*4)!=[86000000]*4:
        cmd=[tmp/'packet_baselines','test']
        params=[0,level,*q['unit_links'],*q['synapse_ohms']]
    elif 'site' in q:
        cmd=[tmp/'packet_baselines','test']
        params=[1,level,q['site'],q['length'],q.get('tip',0),q.get('middle_contacts',2),
                q['resistance'],q.get('shared_resistance',86000000),q['middle_scale'],q['distal_scale']]
    else:
        require(q.get('synapse_ohms',[86000000]*4)==[86000000]*4,'nonuniform')
        cmd=[tmp/'replay_c18_axon']
        params=[*q.get('unit_links',q.get('delays')),q['gain'],q['turn_on'],level]
    lines=[params,*[z['ticks'] for z in rows]]
    raw=''.join(' '.join(map(str,line))+'\n' for line in lines)
    data=subprocess.check_output(cmd,input=raw,text=True,timeout=240)
    values=[(int(line.split()[0]),float(line.split()[1])) for line in data.splitlines()]
    require(len(values)==33,'short replay')
    return values


def compare(root,tmp,stop,single=False):
    entries=[]
    results={}
    for task in ([stop] if single else NAMES[:NAMES.index(stop)+1]):
        folder=root/'S25'/task if task=='S25-N' else root/task
        registered=read(folder/'experiment.json')
        variants=['D-RC','D-full','D-split','D-restore','D-first','D-scale','A-S','A-full','A-route','A-coupled']
        if task in ('C28','C29','C30','C31','C32','C33'):
            variants=registered['methods']
        for m in variants:
            if m not in registered['methods']:continue
            base=folder/m
            fit=read(base/'training.json')
            if fit['error']:continue
            r=read(base/'result.json')
            require(r['complete'] and r['cold_equal'] and r['admission']==digest(fit['proof'])
                    and r['protocol']==registered['design'],'admission')
            rows=r['classified']
            groups(rows)
            model=json.loads(fit['model'])
            s=model['stability']
            level=model['threshold']
            a=max(model['early_max'],model['foil_max'])
            b=max(a,s['low'])
            top=model['late_max']
            require(abs((b+top)/2-level)<1e-12 and b<top and b==fit['proof']['lower'],'calibration')
            secondary=(a+top)/2
            q=model['request']
            ref=read(folder/'prediction.json')[m]
            x=replay(tmp,q,ref,level,rows,m)
            y=replay(tmp,q,ref,secondary,rows,m)
            actual=groups(rows)
            added={k:0 for k in actual}
            missed=[]
            n=0
            for z,(first,peak),(second,other) in zip(rows,x,y,strict=True):
                require(first==(z['spikes'] or [-1])[0] and peak==other,'native decision')
                if not z['spikes']:require(abs(peak-z['peak'])<1e-10,'silent peak')
                if first>=0:require(0<=second<=first,'earlier crossing')
                if z['kind']=='target':
                    require(second>=520 and first>=520,'target')
                    delta=first-second
                    n+=1
                elif first<0 and second>=0:
                    added[z['kind']]+=1
                    missed.append(z['ticks'])
            require(n==1 and sum(actual.values())==r['false_positives'],'task')
            results[task+' '+m]=dict(level=level,without_training=secondary,
                training_binds=s['low']>a,calibration_max=a,training_max=s['low'],
                target_peak=top,fp=actual,new=added,additional=missed,earlier_by=delta)
            entries.append([task,m,level,secondary,int(s['low']>a),sum(actual.values()),
                            len(missed),*added.values(),delta])
    table(entries,tmp/'thresholds.csv',
          'task method level calibration_only training_binds recorded added second third both other earlier_ticks'.split())
    return results


if __name__=='__main__':
    print(json.dumps(compare(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],sys.argv[4:]==['--single']),sort_keys=True,allow_nan=False,indent=2))
