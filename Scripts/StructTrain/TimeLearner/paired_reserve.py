"""D374/A303. Relative threshold distances on previously scored, matched first attempts."""
from pathlib import Path
import json
import sys
from .packet_family_study import require, read, digest


def distances(folder,method,ref):
    exp=read(folder/'experiment.json')
    base=folder/method
    fit=read(base/'training.json')
    require(not fit['error'] and fit['windows']==51,'not admitted')
    r=read(base/'result.json')
    require(r['cold_equal'] and r['complete'] and r['admission']==digest(fit['proof'])
            and r['protocol']==exp['design'] and not r['false_positives'],'wrong result')
    model=json.loads(fit['model'])
    y=model['late_max']
    level=model['threshold']
    candidates=dict(early=model['early_max'],calibration=model['foil_max'],training=model['stability']['low'])
    low=max(candidates.values())
    require(abs((y+low)/2-level)<1e-12 and low<level<y,'threshold')
    rows=r['classified']
    require(len(rows)==33 and [x['ticks'] for x in rows]==ref and
            len(r['target']['spikes'])==1 and r['target']['spikes'][0]>=520,'different inputs or response')
    require(all(not x['spikes'] for x in rows if x['kind']!='target'),'reset')
    limiting=max((x for x in rows if x['kind']!='target'),key=lambda x:x['peak'])
    z=limiting['peak']
    return dict(target=(y-level)/y,negative=(level-z)/y,span=(y-z)/y,
                before=(level-r['target']['before'])/y,nearest=limiting['ticks'],
                imposed_by=[k for k,q in candidates.items() if q==low])


def matched(root):
    tasks=read(root/'C26/development/cohort.json')['pairs']['D-full vs A-full']['same_panel']
    require(tasks==['C18','C19','C22','C23'],'subset')
    result={}
    for task in tasks:
        folder=root/task
        ref=[row['ticks'] for row in read(folder/'A-full/result.json')['classified']]
        d={m:distances(folder,m,ref) for m in ['D-full','A-full','D-RC','A-S']}
        result[task]=dict(methods=d,larger={left+' over '+right:
                    {k:d[left][k]>d[right][k] for k in ('target','negative','span')}
                    for left,right in [('A-full','D-full'),('A-S','D-RC'),
                                       ('D-full','D-RC'),('A-full','A-S')]})
    return result


if __name__=='__main__':
    print(json.dumps(matched(Path(sys.argv[1])),allow_nan=False,sort_keys=True,indent=2))
