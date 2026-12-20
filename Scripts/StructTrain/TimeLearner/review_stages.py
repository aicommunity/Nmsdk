"""D348/A286. Compare stage costs in fitted quantities on the pre-existing open tasks."""
from pathlib import Path
import json
import subprocess
import sys
from .packet_family_study import require, read


def review(root,tmp):
    old=root/'C22/development/bounds25'
    req=read(root/'C23/development/requirements.json')
    answers={}
    a={}
    for task,record in req.items():
        if task=='C23':
            v=read(root/'C23/prediction.json')
        else:v=read(old/(task+'.json'))
        z=record['route']
        nominal=list(map(float,z['settings'].split()))[5:]==[86000000]*4
        require(nominal,'unplanned resistance fit')
        learned=list(map(float,v['A-RC']['settings'].split()))[5:]
        require(len(learned)==4,'synapses')
        a[task]=dict(route=record['a'],modified_resistors=sum(x!=86000000 for x in learned),
                     calibrated_RC='accepted' in v['A-RC'],calibrated_S='accepted' in v['A-S'],
                     changed_paths=v['A-S']['settings']!=z['settings'],stem=z['stem'],
                     route_paths=z['settings'],fit=z.get('accepted'))
        if record['d']!='D-RC':continue
        j=read(old/(task+'-train.json'))
        require(j['train'] and not j['inputs'] and not j['model'],'fit only')
        text=''.join(' '.join(map(str,row))+'\n' for row in [j['target'],*j['calibration']])
        proc=subprocess.run([tmp/'check_c21_fit','D-restore'],input=text,text=True,capture_output=True,timeout=240)
        require(proc.returncode in (0,2),'solver')
        q=dict(line.split(' ',1) for line in proc.stdout.splitlines())
        def detail(r):
            if 'accepted' not in r:return dict(error=r['refused'])
            xyz=list(map(float,r['settings'].split()))
            lo,hi,_=map(float,r['training'].split())
            return dict(settings=xyz,calibrated=float(r['accepted']),training_gap=hi-lo,
                 active=sum(x!=v for x,v in zip(xyz[5:],[86e6,86e6,1.,1.],strict=True)))
        answers[task]=dict(rc=detail(v['D-RC']),restore=detail(q),extra=q.get('search'))
    require(set(answers)=={'C14','C17','C18','C19'},'changed sample')
    return dict(axon=a,dendrite=answers)


if __name__=='__main__':
    print(json.dumps(review(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,allow_nan=False,indent=2))
