"""Prediction using only the training inputs. No recognition rows."""
from pathlib import Path
import json
import sys
import subprocess
from concurrent.futures import ThreadPoolExecutor
from .packet_family_study import require, read


def predict(tools, text):
    p=subprocess.run([tools/'predict_displaced'],input=text,text=True,capture_output=True,timeout=240)
    require(p.returncode in (0,2),'forecast error')
    x=dict(line.split(' ',1) for line in p.stdout.splitlines())
    require((p.returncode==2)==('refused' in x),'forecast status')
    lo,hi,limiter,edits=x.pop('initial').split()
    x['first']=dict(training=' '.join((lo,hi,limiter)),edits=int(edits))
    if 'selected' in x:x['selected']=int(x['selected'])
    if 'placement' in x:
        x['placement']=list(map(int,x['placement'].split()))
        x['estimates']=list(map(float,x['estimates'].split()))
    if 'layout' in x:x['layout']=list(map(int,x['layout'].split()))
    if 'translation' in x:
        a,b,c=map(int,x['translation'].split())
        x['translation']=[a,b,bool(c)]
    if 'unsplit' in x:
        a,b,c=map(int,x['unsplit'].split())
        x.update(unsplit=[a,b],trials=c)
    return x


def verify(base,tools):
    summary=read(base/'D423/summary.json')
    old=read(base/'D421/forecast.json')
    old['C30']=read(base/'C30/prediction.json')['D-fixed']
    def one(name):
        p=base/('S25/S25-N' if name=='S25-N' else name)
        x=read(p/'D-S/D-S-train.json')
        require(x['train'] and not x['model'] and not x['inputs'] and len(x['calibration'])==16,'inputs')
        text=''.join(' '.join(map(str,row))+'\n' for row in [x['target'],*x['calibration']])
        q=predict(tools,text)
        item=summary[name]
        require(q['first']==old[name]['first'] and x['target']==item['target'],'first stage')
        if 'D' not in item:
            require(q==old[name],'previous case '+name)
        else:
            d=item['D']
            lo,hi,j=map(float,q['training'].split())
            require(q['selected']==18 and q['placement']==[d['length'],d['site'],*d['steps']]
                    and max(abs(a-b) for a,b in zip(q['estimates'],d['estimates'],strict=True))<1e-10
                    and j==d['limiter'] and abs(hi-lo-d['training'])<1e-12,'displacement')
            if d['status']=='ok':
                require(abs(float(q['accepted'])-d['threshold'])<1e-12,'threshold')
            else:
                require(q['refused']=='training gap' and d['status']=='train','refused')
        return name,q
    with ThreadPoolExecutor(max_workers=3) as pool:
        return dict(pool.map(one,sorted(summary)))


if __name__=='__main__':
    print(json.dumps(verify(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
