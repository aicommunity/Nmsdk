"""D421 / A348. Replay existing models and reject a mismatched family."""
from pathlib import Path
import json
import sys
BINARY='9b13fab4139bbb6ad946358b8bef2f296d265bcbb5421952932a23c3be2a0f17'
from .compare_c16 import windows
from .packet_family_study import require, observation, properties, read, sha, write

CASES={'A-joint':4,'A-coupled':11,'D-mismatch':17}


def job(root,key):
    old='D-translate' if key=='D-mismatch' else key
    path=root.parent/('D415/C29' if key=='D-mismatch' else 'C17R' if old=='A-joint' else 'C29')/old
    saved=read(path/(old+'-cold.json'))
    require(not saved['train'] and saved['model']==read(path/'training.json')['model'],'untrained')
    return dict(saved,binary=BINARY,node=CASES[key],baseline=17 if key=='D-mismatch' else saved['baseline'])


def issue(root):
    p=root/'compat'
    p.mkdir()
    for k in CASES:write(p/(k+'.json'),job(root,k))


def verify(root):
    result={}
    for k in CASES:
        path=root/'compat'/k
        task=path.with_suffix('.json')
        usage=read(path/'usage.json')
        require(read(task)==job(root,k) and usage['code']==0 and usage['binary']==BINARY and
                usage['node']==CASES[k] and usage['task']==sha(task) and
                usage['parameters']==sha(path/'Parameters_00.xml') and usage['initial']==sha(path/'initial.json')
                and usage['wall']<=read(task)['limit']+2,'project checks')
        if k=='D-mismatch':
            r=properties(path)
            require(r['PacketWindows']=='0' and r['PacketError']=='packet_model_mismatch' and
                    not usage['raw'] and read(path/'initial.json')['PacketBaseline']=='17','mismatched family')
            result[k]=dict(error=r['PacketError'],windows=0,cpu=usage['cpu'])
            continue
        old=root.parent/('C17R' if k=='A-joint' else 'C29')/k/(k+'-cold')
        rows,model,_,graph=observation(path,task)
        x,m,_,g=observation(old,old.with_suffix('.json'))
        a,=windows(path)
        b,=windows(old)
        require(len(rows)==len(x)==1 and model==m and a==b,'legacy output changed')
        result[k]=dict(equal=True,windows=1,bytes=len(a),cpu=usage['cpu'])
    return result


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),sort_keys=True,allow_nan=False,indent=2))
