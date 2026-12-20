from .common_temporal_allocation import verify_seal
from .packet_project_reader import read
from pathlib import Path
import subprocess
import json
import sys


def control(folder,exe):
    seal=folder/'C15/sealed'
    c=read(seal/'commitment.json')
    assert c['design']=='0351111996e6102d4e1978bfbf3fd16bf814436a22706092fc42fd7b5274c837'
    d,h=verify_seal(seal,c)
    text=''.join(' '.join(map(str,p.ticks))+'\n' for p in (*d.calibration[1:],*d.test))
    output=subprocess.check_output([exe],input=text,text=True).splitlines()
    upper,training,lower,threshold=map(float,output[0].split())
    assert len(output)==34 and lower<threshold<upper
    observed=[]
    for p,line in zip(d.test,output[1:]):
        x,y,value,tick=line.split()
        assert p.ticks[1:3]==(int(x),int(y))
        observed.append(dict(ticks=p.ticks,target=p==d.target,peak=float(value),tick=int(tick)))
    negatives=[r for r in observed if not r['target']]
    target,=[r for r in observed if r['target']]
    return dict(observed=observed,upper=upper,training=training,lower=lower,threshold=threshold,
                onset=target['tick'],target_percent=100*(upper-threshold)/threshold,
                minimum_percent=100*(1-max(r['peak'] for r in negatives)/threshold),
                fp=sum(r['tick']>=0 for r in negatives))
if __name__=='__main__':
    print(json.dumps(control(Path(sys.argv[1]),sys.argv[2]),sort_keys=True,allow_nan=False))
