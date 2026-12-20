"""One predeclared structural decision per fixed target; both tasks are open."""
from pathlib import Path
import subprocess
import shutil
from .packet_family_study import require, read, sealed, sha, setup, write

METHODS={'C14R':['D-first','A-route'],'S25-N':['D-first']}


def forecast(parent,tmp):
    q=read(parent/'D-S/D-S-train.json')
    require(q['train'] and not q['model'] and not q['inputs'] and len(q['calibration'])==16,'fit only')
    rows=[q['target'],*q['calibration']]
    text=''.join(' '.join(map(str,row))+'\n' for row in rows)
    def predict(tool,arg):
        p=subprocess.run([tmp/tool,arg],input=text,text=True,capture_output=True,timeout=240)
        require(p.returncode in (0,2),'forecast')
        return dict(line.split(' ',1) for line in p.stdout.splitlines())
    v=subprocess.check_output([tmp/'bounds_d342'],input=text.splitlines()[0]+'\n',text=True).split()
    base=predict('packet_baselines','D-S')
    require(base['training']==read(parent/'prediction.json')['D-S']['training'],'original structural model')
    split=int(v[6])
    require(split==int(parent.name=='S25-N'),'known branch')
    first=predict('split_contacts','train') if split else base
    method=first if 'accepted' in first else predict('check_c21_fit','D-restore')
    result={'D-first':dict(method,first=dict(training=first['training'],edits=int(v[11])+split))}
    if parent.name=='C14R':
        result['A-route']=predict('check_c21_fit','A-route')
        require(int(result['A-route']['collision'].split()[0])!=0,'stem not adjusted')
    require(all('accepted' in p for p in result.values()),'no forecast admission')
    return result


def prepare(root,parent,binary,commits,tmp):
    c,d,_=sealed(parent)
    pred=forecast(parent,tmp)
    root.mkdir(mode=0o700)
    shutil.copytree(parent/'sealed',root/'sealed')
    write(root/'prediction.json',pred)
    write(root/'protocol.json',dict(known_target=True,binary=binary,commits=commits,
          design=c['design'],sealed=c['sealed'],parent=sha(parent.parent/'manifest.json'),
          forecast=sha(root/'prediction.json'),gate='one fit per arm, no tuning, previous S25 panel'))
    setup(root,binary,METHODS[parent.name])
