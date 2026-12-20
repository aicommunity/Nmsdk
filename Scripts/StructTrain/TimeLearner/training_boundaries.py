"""Training-only, retrospective comparison. No inference about held-out error rates."""
from pathlib import Path
import subprocess
import sys
import json
from .packet_family_study import require, read
from .compare_packet_restricted import table


def readout(folder,tools,mode):
    text=(folder/'targets.in').read_text()
    out=subprocess.check_output([tools/'training_boundaries',mode],input=text,text=True,timeout=1200)
    require(out==(folder/(mode+'.txt')).read_text(),'equation transfer')
    data={}
    for s in out.splitlines():
        k,*v=s.split()
        if k=='target':
            key=tuple(map(int,v))
            require(key not in data,'duplicate')
            data[key]={}
        else:data[key][k]=v
    return data


def check(folder,tools):
    a=readout(folder,tools,'A')
    d=readout(folder,tools,'D')
    refs=read(folder/'targets.json')
    require(len(refs)==len(a)==len(d)==11,'different targets')
    fields=['D-S','D-RC','D-fixed','D-restore','A-S','A-RC','A-joint','A-route']
    rows=[]
    tally={k:[0,0] for k in fields}
    for name in ['C13','C14','C15','S25-N',*['C'+str(n) for n in range(16,23)]]:
        x=refs[name]
        t=tuple(x[1:3])
        task=read(folder/(name+'-train.json'))
        require(task['target']==x and not task['inputs'] and not task['model'] and task['train'],
                'wrong task')
        saved=read(folder/(name+'.json'))
        gaps={}
        for m,q in saved.items():
            value=None
            if 'training' in q:
                low,high,_=map(float,q['training'].split())
                value=high-low
            gaps[m]=value
        for m in ['D-fixed','D-restore']:
            gaps[m]=float(d[t][m][0]) if m in d[t] else None
        gaps['A-joint']=float(a[t]['A-joint'][0])
        collision=int(a[t]['condition'][0])
        gaps['A-route']=float(a[t]['A-route'][0]) if collision else gaps['A-joint']
        for k in fields:
            v=gaps[k]
            if v is not None:
                tally[k][1]+=1
                tally[k][0]+=int(v>8.e-10)
        rows.append([name,*t,*[gaps[k] for k in fields],collision,int(a[t]['condition'][1]),
                     ' '.join(d[t].get('refused',[]))])
    table(rows,tools/'boundaries.csv',['case','second','third',*fields,'collision','joint_edits','D_error'])
    values=subprocess.check_output([tools/'diagnose_c21'],input=' '.join(map(str,refs['S25-N']))+'\n',
                                   text=True,timeout=240)
    require(values==(folder/'S25-N.txt').read_text(),'S25-N trace')
    return {k:dict(attempted=len(refs),measured=v[1],separated=v[0],
                   missing_fit=len(refs)-v[1]) for k,v in tally.items()}


if __name__=='__main__':
    print(json.dumps(check(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
