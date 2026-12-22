"""Paired effects of predeclared single dendrite changes, after model selection."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.areas import table
from TimeLearner.limits.labelled_reader import properties,verify,require,bounds,sha
from TimeLearner.limits.fixed_grid import encode
from TimeLearner.limits.protocol import classify,YES,NO
from TimeLearner.limits.verify_structure_stage import read


def review(d,exe,dest):
    name=d.name
    parent=d.parent/'before'/('chain'+name[1:] if name[0]=='L' else name+'DT3-base')
    f=verify(d)
    source=verify(parent)
    spec=read(d/'job.json')['calibration']
    require(set(spec)=={'version','plastic','rows','rule','shape_level'} and
            {k:v for k,v in spec.items() if k!='shape_level'}==read(parent/'job.json')['calibration'],
            'different controls or threshold policy')
    old=json.loads(properties(parent/'project')['PacketEvidence'])
    model=json.loads(properties(d/'project')['PacketEvidence'])
    epochs=model['passes']
    train=[r for r in f['observations'] if r['role']=='train']
    origin=model['stability']['parent']
    require(epochs[:len(old['passes'])]==old['passes'] and source['target']==f['target'] and
            old['selected']==origin,'old request or inputs')
    base=d.parent/'trials'/name
    if exe:
        base.mkdir(parents=True,exist_ok=True)
    records=[]
    for i,e in enumerate(epochs):
        if i!=origin and not e['purpose'].startswith('shape-'):
            continue
        q=e['request']
        b=bounds(train,e['observations'])
        row=dict(source=name,method=e['purpose'],chosen=int(i==model['selected']),
                 contacts=4+int('extra_contact' in q),sections=q['tip']+(q['site']-int(q['topology']=='fork')
                          if 'topology' in q else 0),spec=json.dumps(q,sort_keys=True),pass_index=i,
                 observed=b['high']-b['low'],score=e['score'],binary=f['binary'],
                 training_project=sha(d/'project/Parameters_00.xml'),
                 confirmed_signal=f['signal'] if i==model['selected'] and f['success'] else '')
        records.append(row)
        if b['low']>=b['high']:
            row.update(status='training_overlap')
            continue
        # These are diagnostics after the actual choice. Do not feed any
        # virtual threshold or alternate calibration back to the component.
        line=encode(dict(f,threshold=.99),dict(request=q))
        data=base/(str(i)+'.gz')
        info=base/(str(i)+'.json')
        if exe and not data.exists():
            result=subprocess.run([exe.resolve()],input=line.encode(),stdout=subprocess.PIPE,timeout=900,check=True)
            with gzip.open(data,'xb') as z:
                z.write(result.stdout)
            info.write_text(json.dumps(dict(model=line,exe=sha(exe),data=sha(data))))
        header=read(info)
        require(header['data']==sha(data) and header['model']==line and
                header['exe']=='bf9927a3dee17a5bd43d7f0adcf33e821f366b87513870b2c00de3f562e8c61c','map integrity')
        panel={tuple(r['ticks'][1:3]):k for k,r in enumerate(f['observations'])}
        obs=[None]*len(panel)
        peaks=[]
        with gzip.open(data,'rt') as z:
            for x in range(60,441):
                for y in range(x+40,481):
                    u,v,a,l,h,k=next(z).split()
                    require((int(u),int(v))==(x,y),'wrong grid')
                    a,l,h=map(float,(a,l,h))
                    if (x,y) in panel:
                        obs[panel[x,y]]=dict(early=a,late=l,tail=h)
                    label=classify(f['target'],(20,x,y,520),f['rule'])[1]
                    if label in (YES,NO):
                        peaks.append((label,a,l,h))
            require(not z.read(),'trailing grid')
        reference=f['observations'] if row['chosen'] else e['observations']
        require(len(reference)==(len(obs) if row['chosen'] else len(train)), 'wrong panel length')
        error=max(abs(o[k]-r[k]) for o,r in zip(obs,reference) for k in ('early','late','tail'))
        require(error<=1e-10,'counterfactual does not match physical training')
        full=bounds(f['observations'],obs)
        row.update(error=error)
        if full['low']>=full['high']:
            row.update(status='calibration_overlap')
            continue
        t=(full['low']+full['high'])*.5
        if row['chosen']:
            require(f['success'] and abs(f['threshold']-t)<=1e-10,'threshold changed')
            t=f['threshold']
        row.update(status='chosen' if row['chosen'] else 'diagnostic',threshold=t,
                   missed=sum(c==YES and not a<t<=l for c,a,l,h in peaks),
                   false=sum(c==NO and max(a,l,h)>=t for c,a,l,h in peaks),
                   early_false=sum(c==NO and a>=t for c,a,l,h in peaks))
        print(name,e['purpose'],row['missed'],row['false'],error,flush=True)
    table(dest,records)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('dest',type=Path)
    p.add_argument('--exe',type=Path)
    a=p.parse_args()
    review(a.folder,a.exe,a.dest)
