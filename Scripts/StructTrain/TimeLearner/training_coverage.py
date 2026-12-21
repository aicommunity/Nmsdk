"""Print the two training-only paths on previously assigned tasks."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
from .packet_family_study import require, read


def coverage(root,tmp):
    def one(name):
        base=root.parent/('S25/S25-N' if name=='S25-N' else name)
        x=read(base/'D-full/D-full-train.json')
        y=read(base/'A-S/A-S-train.json')
        require(x['target']==y['target'] and x['calibration']==y['calibration'] and x['robust']
                and len(x['calibration'])==16 and all(not j['inputs'] and j['train']
                and not j['model'] for j in [x,y]),'not a training project')
        data=''.join(' '.join(map(str,row))+'\n' for row in [x['target'],*x['calibration']])
        lines=subprocess.check_output([tmp/'training_coverage'],input=data,text=True,timeout=240).splitlines()
        result={}
        for m,line in zip('DA',lines,strict=True):
            stage,split,steps,collision,props,gap,status,*params=line.split()
            r=dict(stage=int(stage),split=int(split),steps=int(steps),collision=int(collision),
                   proposals=int(props),gap=None if gap=='-' else float(gap))
            if status in ('training_gap','calibration_gap','error'):
                r['error']=' '.join(params) if status=='error' else status
            else:
                r.update(threshold=float(status),settings=list(map(float,params)))
            result[m]=r
        return name,result
    with ThreadPoolExecutor(max_workers=3) as pool:
        return dict(pool.map(one,['S25-N',*['C'+str(i) for i in range(16,28)]]))


if __name__=='__main__':
    print(json.dumps(coverage(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
