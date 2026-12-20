"""A284: isolate path representation on matched, fixed-parameter projects."""
from pathlib import Path
import json
import sys
import gzip
import hashlib
from .compare_c16 import windows
from .packet_project_reader import ROW
from .packet_family_study import require, read
from .first_attempts import NAMES


def check(root,stop):
    out={}
    for task in NAMES[:NAMES.index(stop)+1]:
        folder=root/'S25'/task if task=='S25-N' else root/task
        methods=('A-S','A-full')
        left,right=[read(folder/m/'training.json') for m in methods]
        if left['error'] or right['error']:
            out[task]=dict(refused=[left['error'],right['error']])
            continue
        x,y=[json.loads(r['model'])['request'] for r in (left,right)]
        match=(x['unit_links']==y['delays'] and x['synapse_ohms']==[86000000]*4 and
               all(x[k]==y[k] for k in ('gain','turn_on','center')))
        if not match:
            out[task]=dict(same_structure=False)
            continue
        levels=[json.loads(r['model'])['threshold'] for r in (left,right)]
        different=[]
        maximum=[0.]*5
        for phase in ('train','part0','part1','part2','cold'):
            projects=[folder/m/(m+'-'+phase) for m in methods]
            for p in projects:
                meta,=read(p/'usage.json')['raw']
                with gzip.open(p/'raw'/(meta['name']+'.gz'),'rb') as f:
                    require(hashlib.sha256(f.read()).hexdigest()==meta['sha'],'raw checksum')
            count=0
            for i,(a,b) in enumerate(zip(*(windows(p) for p in projects),strict=True)):
                count+=1
                if a==b:continue
                different.append([phase,i])
                for s,t in zip(ROW.iter_unpack(a),ROW.iter_unpack(b),strict=True):
                    for j in range(5):maximum[j]=max(maximum[j],abs(s[j]-t[j]))
            require(count==(51 if phase=='train' else 1 if phase=='cold' else 11),'wrong length')
        out[task]=dict(paths=x['unit_links'],levels=levels,different_count=len(different),
                       first_difference=different[:1],max_delta=maximum,windows=85)
    return out


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]),sys.argv[2]),sort_keys=True,allow_nan=False,indent=2))
