"""Only after a filesystem commit failure. Re-export a completed network without training."""
from pathlib import Path
import shutil
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.series_fit import verify,record,read,sha,write,command,require,expected
from TimeLearner.packet_project_worker import properties


def check(name):
    old=Path(name)
    new=Path('export-'+name)
    task=read(old/'job.json')
    copy=read(new/'job.json')
    state=properties(old/'project')
    usage=read(new/'project/usage.json')
    require(state['PacketExportError']=='packet_export_commit' and
            copy==dict(task,train=False,model=state['PacketModel']) and not copy['inputs']
            and usage['task']==sha(new/'job.json') and usage['binary']==task['binary'] and not usage['code']
            and usage['parameters']==sha(new/'project/Parameters_00.xml') and
            read(new/'source.json')['trained_on']==sha(old/'job.json'),'unrelated recovery')
    after=properties(new/'project')
    require(after['PacketPhase']=='Done' and not after['PacketExportError']
            and after['PacketModel']==state['PacketModel'],'cold export mismatch')
    return new/'project/network'


def export(name,exe):
    s,a=next((x,k) for x,k in read(Path('tasks.json')) if x['name']+k==name)
    original=Path(name)
    old=original/'project'
    new=Path('export-'+name)
    require(not (old/'network').exists() and not Path(name+'.frozen').exists() and
            properties(old)['PacketExportError']=='packet_export_commit' and
            read(original/'job.json')==expected(s,a) and verify(original)['success'],'invalid recovery')
    if not new.exists():
        with open(new.name+'.log','xb') as log:
            subprocess.run(command(s,a,exe,new)+['--cold',name],stdout=log,stderr=subprocess.STDOUT,check=True)
    source=check(name)
    shutil.copytree(source,old/'network')
    lock=record(original,s,a)
    require({k:sha(source/k) for k in lock['graph']}==lock['graph'],'export copy changed')
    write(Path(name+'.frozen'),lock)
    print('re-export without training',name,lock['model'])


if __name__=='__main__':
    export(sys.argv[1],Path(sys.argv[2]))
