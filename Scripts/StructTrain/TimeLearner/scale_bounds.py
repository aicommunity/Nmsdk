"""D357. Read only the original training files with calibration inputs."""
from pathlib import Path
import json
import subprocess
import sys
from .packet_family_study import require, read, sha


def compare(base,tmp):
    data={}
    for line in (tmp/'bounds.txt').read_text().splitlines():
        key,*values=line.split()
        if key=='case':
            name,=values
            data[name]={}
        else:data[name][key]=values
    result={}
    for name,q in data.items():
        folder=base/'S25'/name if name in ('S25-N','C14R','C15') else base/name
        f=folder/'D-S/D-S-train.json'
        task=read(f)
        require(task['train'] and not task['model'] and not task['inputs'],'training only')
        result[name]=dict(source=sha(f))
        if 'guarded' not in q:
            result[name]['reason']='outside' if 'outside' in q else 'singular'
            continue
        x,y,_=map(float,q['solution'])
        require(abs(x)<=.02 and abs(y)<=.04,'bound')
        spec=read(folder/'prediction.json')['D-S']['settings'].split()
        require(spec[1:4]==q['nominal'][:3] and spec[5:7]==['86000000']*2 and
                spec[4]==q['geometry'][0],'unchanged branch')
        spec[7:]=[str(1+x),str(1+y)]
        target=task['target']
        row=[1,.99,*spec[1:]]
        series=[row,target,*task['calibration'],*([target]*16)]
        text=''.join(' '.join(map(str,p))+'\n' for p in series)
        v=subprocess.check_output([tmp/'packet_baselines','test'],input=text,text=True,timeout=240)
        peaks=[float(a.split()[1]) for a in v.splitlines()][:17]
        require(len(peaks)==17,'calibration')
        gap=float(q['guarded'][2])
        low=peaks[0]-gap
        lower=max(low,max(peaks[1:]))
        result[name].update(settings=spec,training_gap=gap,calibration_gap=peaks[0]-max(peaks[1:]),
                            admitted=peaks[0]-lower>8.e-10,high=peaks[0],low=low,
                            threshold=(lower+peaks[0])/2 if peaks[0]-lower>8.e-10 else None)
    return result


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
