"""Prediction using only the training inputs. No recognition rows."""
from pathlib import Path
import json
import sys
import subprocess
from concurrent.futures import ThreadPoolExecutor
from .packet_family_study import require, read


def predict(tools, text):
    p=subprocess.run([tools/'predict_fixed'],input=text,text=True,capture_output=True,timeout=240)
    require(p.returncode in (0,2),'forecast error')
    x=dict(line.split(' ',1) for line in p.stdout.splitlines())
    require((p.returncode==2)==('refused' in x),'forecast status')
    lo,hi,limiter,edits=x.pop('initial').split()
    x['first']=dict(training=' '.join((lo,hi,limiter)),edits=int(edits))
    if 'selected' in x:x['selected']=int(x['selected'])
    if 'layout' in x:x['layout']=list(map(int,x['layout'].split()))
    if 'translation' in x:
        a,b,c=map(int,x['translation'].split())
        x['translation']=[a,b,bool(c)]
    if 'unsplit' in x:
        a,b,c=map(int,x['unsplit'].split())
        x.update(unsplit=[a,b],trials=c)
    return x


def verify(base,tools):
    summary=read(base/'D419/summary.json')
    def one(name):
        p=base/('S25/S25-N' if name=='S25-N' else name)
        x=read(p/'D-S/D-S-train.json')
        require(x['train'] and not x['model'] and not x['inputs'] and len(x['calibration'])==16,'inputs')
        text=''.join(' '.join(map(str,row))+'\n' for row in [x['target'],*x['calibration']])
        q=predict(tools,text)
        prev=summary[name]['structural']
        require(('accepted' in q)==('threshold' in prev),'status '+name)
        if 'accepted' in q:
            require(abs(float(q['accepted'])-prev['threshold'])<1e-12 and
                    q['selected']==prev['stage'],'choice '+name)
        elif name in ['C20','C24']:
            require(q.get('refused')=='packet_fixed_geometry','ineligible')
        else:
            require(q.get('refused')=='training gap','refusal '+name)
        if 'training' in q:
            a,b,_=map(float,q['training'].split())
            v=prev.get('training',summary[name]['D-S']['training'])
            require(abs((b-a)-v)<1e-12,'margin '+name)
        return name,q
    with ThreadPoolExecutor(max_workers=3) as pool:
        return dict(pool.map(one,sorted(summary)))


if __name__=='__main__':
    print(json.dumps(verify(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
