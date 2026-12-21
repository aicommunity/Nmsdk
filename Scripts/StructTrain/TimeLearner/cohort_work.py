"""D447 and A374. Assign the original unrestricted targets only and count frozen proposals."""
import json
from pathlib import Path
import sys
import hashlib

METHODS={'A-S':1, 'A-RC':2, 'A-policy':19, 'D-full':0, 'D-policy':19}
TASKS=['S25-N']+['C'+str(i) for i in range(16,33) if i!=28]


def read(f):
    return json.loads(f.read_bytes())


def hash_file(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def source(base,k):
    return base/('S25/S25-N' if k=='S25-N' else k)


def assign(base):
    jobs={}
    cohorts=read(base/'C32/first_attempts.json')['designs']
    assert len(set(cohorts.values()))==17 and set(cohorts)==set(TASKS)
    for k in TASKS:
        root=source(base,k)
        plan=read(root/'experiment.json')
        assert cohorts[k]==plan['design']
        job=root/'A-S/A-S-train.json'
        inputs=read(job)
        assert not inputs['model'] and not inputs['inputs'] and inputs['train']
        t=inputs['target']
        assert t[0]==20 and t[-1]==520 and len(t)==4
        if k=='C32':
            saved=read(base/'D445/inputs.json')[k]
            assert all(saved[m]['target']==t and saved[m]['baseline']==n for m,n in METHODS.items())
            continue
        for m,n in METHODS.items():
            jobs[m+'-'+k]=dict(target=t,baseline=n,source=hash_file(job),design=cohorts[k])
    return {'D444':jobs}


if __name__=='__main__':
    print(json.dumps(assign(Path(sys.argv[1])),indent=2,sort_keys=True,allow_nan=False))
