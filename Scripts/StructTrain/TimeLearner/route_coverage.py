"""Audit which A-route fits have an exact recorded physical counterpart.
Only native A-route first attempts are counted as such. No synthetic scores.
"""
from pathlib import Path
import json
import sys
from .packet_family_study import require, read, digest
from .first_attempts import NAMES


def check(base):
    forecasts=read(base/'C23/development/requirements.json')
    refs={'C16':('C16R','A-sync'),'C17':('C17R','A-joint'),'C20':('C20R','A-edges'),
          'S25-N':('S25/S25-N','A-full'),'C18':('C18','A-joint'),'C19':('C19','A-joint')}
    answer={}
    for task in NAMES[:NAMES.index('C24')+1]:
        f=base/('S25/S25-N' if task=='S25-N' else task)
        forecast=(read(f/'prediction.json')['A-route'] if task=='C24' else forecasts[task]['route'])
        path,key=refs.get(task,(task,'A-route'))
        folder=base/path
        exp=read(folder/'experiment.json')
        source=read(f/'experiment.json')
        require(exp['sealed']==source['sealed'] and exp['design']==source['design'],'different panel')
        fit=read(folder/key/'training.json')
        score=read(folder/key/'result.json')
        require(not fit['error'] and score['admission']==digest(fit['proof']) and score['complete']
                and score['cold_equal'] and score['protocol']==exp['design'],'unverified project')
        model=json.loads(fit['model'])
        r=model['request']
        delays=list(map(int,forecast['settings'].split()[1:5]))
        require(r.get('unit_links',r.get('delays'))==delays and
                [r['gain'],r['turn_on']]==list(map(float,forecast['stem'].split())) and
                r.get('synapse_ohms',[86000000]*4)==[86000000]*4 and
                abs(model['threshold']-float(forecast['accepted']))<1e-12,'fit mismatch '+task)
        role=('numeric reference' if 'delays' in r else 'known target' if f!=folder
              else 'first A-route' if key=='A-route' else 'first A-joint')
        answer[task]=dict(role=role,method=key,folder=path,paths=delays,
              stem_changed=int(forecast['collision'].split()[0])!=0,
              threshold=model['threshold'],spikes=score['target']['spikes'],
              fp=score['false_positives'],graph=score['graph'])
    return answer


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1])),allow_nan=False,sort_keys=True,indent=2))
