"""D430 / A357. Replay existing models and reject a mismatched family."""
from pathlib import Path
import json
import sys
from .policy430 import BINARY
from .compare_c16 import windows
from .packet_family_study import require, observation, properties, read, sha, write

CASES={'A-edges':4,'A-coupled':11,'D-mismatch':17,'D-staged':11,'D-displaced':4}
SOURCES={'A-edges':'C20R','A-coupled':'C25R','D-displaced':'D424/C30','D-staged':'C29'}


def job(root,key):
    old='D-displaced' if key=='D-mismatch' else key
    path=root.parent/SOURCES[old]/old
    saved=read(path/(old+'-cold.json'))
    require(not saved['train'] and saved['model']==read(path/'training.json')['model'],'untrained')
    return dict(saved,binary=BINARY,node=CASES[key],baseline=19 if key=='D-mismatch' else saved['baseline'])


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
                    not usage['raw'] and read(path/'initial.json')['PacketBaseline']=='19','mismatched family')
            result[k]=dict(error=r['PacketError'],windows=0,cpu=usage['cpu'])
            continue
        old=root.parent/SOURCES[k]/k/(k+'-cold')
        rows,model,_,graph=observation(path,task)
        x,m,_,g=observation(old,old.with_suffix('.json'))
        a,=windows(path)
        b,=windows(old)
        require(len(rows)==len(x)==1 and model==m and graph==g and a==b,'legacy output changed')
        result[k]=dict(equal=True,windows=1,bytes=len(a),cpu=usage['cpu'])
    return result


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),sort_keys=True,allow_nan=False,indent=2))
