"""Resume a confirmed presentations project with teacher-provided training histories."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.development import execute
from TimeLearner.limits.labelled_reader import properties,verify,design,require,sha,history_panel


def continue_fit(a):
    f=verify(a.parent)
    require(f['success'] and f['family']==1 and f['binary']==sha(a.executable),'missing parent')
    job=json.loads((a.parent/'job.json').read_bytes())
    spec=job['calibration']
    state=properties(a.parent/'project')
    require(job['target']==[] and spec['version']==3 and job['train'],'presentation source')
    spec['continuation']=dict(mode=a.adjust,version=3,model=json.loads(state['PacketModel']),
             source=state['PacketCalibration'],penalty=1,fragments=history_panel(spec['rows']))
    job.update(baseline=2,node=a.node,limit=a.limit,export=True)
    design(job)
    a.target=f['target'][1:3]
    a.cold=None
    a.presentations=a.export=True
    template=Path(__file__).resolve().parents[4]/'Bin/Configs/SpikeSamples/StructTrain/Packet25'/('C3-'+f['method'])
    base=Path('/media/user/Data' if a.node==17 else '/home/user')/'Nmsdk-TimeLearner-Research'
    execute(a,job,base,template)
    g=verify(a.folder)
    print(g['success'],g['threshold'],g['measurement'],g['model'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('node',type=int,choices=[4,11,12,17])
    p.add_argument('executable',type=Path)
    p.add_argument('folder',type=Path)
    p.add_argument('parent',type=Path)
    p.add_argument('adjust',choices=['threshold','history','historyRC'])
    p.add_argument('--limit',type=int,default=1500)
    continue_fit(p.parse_args())
