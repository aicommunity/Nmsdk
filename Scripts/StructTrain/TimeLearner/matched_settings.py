"""Audit previously tested settings, never score an unmatched configuration."""
import json
from pathlib import Path
import sys
from .packet_family_study import require, read, sealed, digest, sha


def folder(name,kind,stage):
    base='S25/S25-N' if name=='S25-N' else name
    if kind=='A':
        return {'C16':'C16R/A-sync','C17':'C17R/A-joint','C22':'C22/A-route',
                'C24':'C24/A-route','C25':'C25R/A-coupled'}.get(name,base+'/A-S')
    if stage==0:return base+'/D-full'
    if stage==12:return {'C16':'C16R2/D-direct','C26':'C26R/D-direct','C20':'C20R/D-pair'}[name]
    require(stage==9,'unknown stage')
    if name=='C25':return name+'/D-S'
    if name=='C23':return name+'/D-split'
    return 'D341/'+name+'/D-split'


def parameters(kind,t,settings):
    if kind=='A':
        return (t['unit_links']==settings and t['synapse_ohms']==[86000000]*4
                and t['gain']==2.1598832842500046 and t['turn_on']==.019279869369902336)
    banks=t.get('branch_counts',[0]*4)
    if any(banks):
        return (settings[:3]==[t['site'],t['length'],t['tip']] and banks==settings[8:]
                and t['resistance']==settings[4]==settings[5]==344000000
                and t['middle_scale']==t['distal_scale']==settings[6]==settings[7]==1)
    return settings==[t['site'],t['length'],t.get('tip',0),t.get('middle_contacts',2),
                      t['resistance'],t.get('shared_resistance',86000000),t['middle_scale'],
                      t['distal_scale'],*banks]


def compare(root,tmp,partial=False):
    proof={}
    for name,p in read(tmp/'coverage.json').items():
        task='S25/S25-N' if name=='S25-N' else name
        study=sealed(root.parent/task)
        item={}
        for kind,s in p.items():
            if 'error' in s:continue
            base=folder(name,kind,s['stage'])
            f=root.parent/base
            if partial and not (f/'result.json').exists():continue
            fit=read(f/'training.json')
            require(study==sealed(f.parent),'changed allocation')
            model=json.loads(fit['model'])
            q=model['request']
            same=(parameters(kind,q,s['settings']) and abs(model['threshold']-s['threshold'])<1e-12
                  and q.get('center',q.get('ticks'))==list(study[1].target.ticks))
            r=dict(path=base,match=same,repeat=(str(f.parent.relative_to(root.parent))!=task))
            item[kind]=r
            if not same:continue
            data=read(f/'result.json')
            require(data['cold_equal'] and data['complete'] and data['admission']==digest(fit['proof'])
                    and data['graph']==fit['proof']['graph'] and data['protocol']==study[0]['design']
                    and [z['ticks'] for z in data['classified']]==[list(x.ticks) for x in study[1].test],
                    'record '+base)
            r.update(target=data['target']['spikes'],fp=data['false_positives'],record=sha(f/'result.json'))
        if all(item.get(k,{}).get('match') and len(item[k]['target'])==1 for k in 'DA'):
            item['difference_ms']=(item['A']['target'][0]-item['D']['target'][0])/20
        proof[name]=item
    return proof


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
