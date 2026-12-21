"""C33. Compare all admitted learners and count genuinely new stem sequences."""
import json
from pathlib import Path
import sys
from . import allocate_c33, diagonal_estimate
from .compare_c28 import compare_stage
from .compare_packet_restricted import freeze_lines
from .packet_family_study import require,read


def transformed(root,m,q):
    if not q['admitted']:return None
    data=read(root/m/'result.json')['classified']
    info=q['timing']
    lines=freeze_lines(root,m,q,data).splitlines()[1:]
    starts=[list(map(int,t.split()[4:8])) for t in lines]
    require(starts==info['test'],'stem recordings')
    seen=info['calibration']+info['controls']
    novel={}
    repeat=[]
    for row,t in zip(data,starts,strict=True):
        if row['kind']=='target':continue
        if t in seen:
            repeat.append(dict(input=row['ticks'],fronts=t,index=seen.index(t)))
            continue
        key=tuple(t)
        if key in novel:require(novel[key]==row['spikes'],'ambiguous response')
        novel[key]=row['spikes']
    return dict(repeated=repeat,novel_sequences=len(novel),
                novel_errors=sum(bool(s) for s in novel.values()),all_errors=q['fp'])


def compare(root,tmp):
    q=compare_stage(root,tmp,allocate_c33,'C33','C32')
    q['conditional']=True
    q['stem_exposure']=transformed(root,'A-policy',q['results']['A-policy'])
    q['diagonal']={m:diagonal_estimate.evaluate(root,m,tmp,True) for m in q['results']}
    return q


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
