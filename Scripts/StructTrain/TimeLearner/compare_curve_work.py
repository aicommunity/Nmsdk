"""Cross check the instrumented run against the original NeuroModeler records."""
from pathlib import Path
import hashlib
import math
import json
import sys


def load(f):
    return json.loads(f.read_bytes())


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def compare(base,partial=False):
    root=base/'D445'
    output=load(root/'output.json')
    inputs=load(root/'inputs.json')
    assert set(output)==set(inputs)=={'C32','C33','D437','D444'}
    data={}
    for k,jobs in inputs.items():
        name=base/k
        for f in (root/k).glob('*.h'):
            assert sha(f)==sha(name/'fit'/f.name)
        if k=='D444':name=name/'C33'
        if k=='D437':name=name/'C32'
        assert set(output[k])==set(jobs)==set(load(name/'experiment.json')['methods'])
        data[k]={}
        for m,item in jobs.items():
            src=name/m/(m+'-train.json')
            job=load(src)
            assert job['train'] and not job['model'] and not job['inputs']
            assert item==dict(baseline=job['baseline'],target=job['target'],source=sha(src))
            q=output[k][m]
            assert m==q['method'] and q['counts']
            file=name/m/'training.json'
            if partial and not file.exists():continue
            record=load(file)
            if 'error' in q:
                assert q['error']==record['error'] and record['windows']==0
            else:
                stored=record['evidence'] if job['baseline'] else json.loads(record['model'])
                for field,value in q['fit'].items():
                    assert value==stored[field],(k,m,field)
                assert record['windows']==(51 if not record['error'] else 2)
            counter=q['counts']
            times=dict(calls=sum(n for a,(n,_,_) in counter.items() if a not in ('transmitter','stem')),
                       single=counter.get('single',[0])[0],tangent=counter.get('tangent',[0])[0],
                       stem=counter.get('stem',[0])[0],samples=sum(s for a,(_,s,_) in counter.items()
                                                                 if a not in ('transmitter','stem')),
                       section_ticks=sum(u for _,_,u in counter.values()))
            data[k][m]=dict(**times,source=sha(file),train_cpu=record['cpu'],error=record['error'])
            if not record['error']:
                r=name/m/'result.json'
                if partial and not r.exists():continue
                results=load(r)
                assert results['complete'] and results['cold_equal'] and len(results['costs'])==4
                data[k][m].update(result=sha(r),cycle_cpu=round(math.fsum([record['cpu'],*[p['cpu'] for p in results['costs']]]),6))
    return data


if __name__=='__main__':
    print(json.dumps(compare(Path(sys.argv[1])),indent=2,sort_keys=True,allow_nan=False))
