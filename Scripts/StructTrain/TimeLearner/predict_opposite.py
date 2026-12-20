"""Training-only diagnostic, recorded before opening C22. Never passed to NeuroModeler."""
from pathlib import Path
import subprocess
import sys
import json
from .packet_family_study import require,read,sha,write


def forecast(folder,tool):
    methods=['D-RC','D-restore','A-S','A-route']
    proposal=read(folder/'prediction.json')
    lines=[]
    for m in methods:
        q=proposal[m]
        t=read(folder/m/(m+'-train.json'))
        require(t['train'] and not t['inputs'] and not t['model'],'training rows')
        params=[*t['target'],q['accepted'],q['settings']]
        if m.startswith('A-'):
            params.append(q.get('stem','2.1598832842500046 0.019279869369902336'))
        lines.append(' '.join(map(str,params)))
    out=subprocess.check_output([tool],input='\n'.join(lines)+'\n',text=True,timeout=240)
    require(len(out.splitlines())==len(methods),'prediction length')
    result={}
    for m,s in zip(methods,out.splitlines()):
        y,a,b,f,g,l=map(float,s.split())
        require(abs(y-float(proposal[m]['training'].split()[1]))<1e-12,'target peak')
        result[m]=dict(target=y,level=l,aligned=[a,b],opposite=[f,g],alarm=[f>=l,g>=l])
    return result


if __name__=='__main__':
    folder,tool=map(Path,sys.argv[1:])
    require(not list(folder.glob('*/result.json')) and
            not list(folder.glob('*/*-part*.json')),'post-release')
    import time
    dest=folder/'diagnostic'
    dest.mkdir()
    x=forecast(folder,tool)
    write(dest/'forecast.json',dict(time=time.time(),predictions=x,source=sha(Path(__file__))))
    print(json.dumps(x))
