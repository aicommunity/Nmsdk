"""Observe and independently read the three first closed scientific P6 groups."""
import json,socket,sys,time,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');EXCHANGE=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');SOURCE=CTL/'qualified-science234-source-01';out=CTL/'qualified-science235-first-finalization-01'
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True;sys.path.insert(0,str(SDK))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
pending=[(1,'n14'),(2,'n08'),(3,'n15')]
state=dict(kind='axone_first_scientific_groups_independent_reading',finished=False,complete=False,models_executed=False,readings=[],failures=[])
def read(p):return json.loads(Path(p).read_bytes())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    deadline=time.monotonic()+96*3600
    while pending:
        for group,tag in pending[:]:
            name='peer-main-b80d969b-g'+str(group).zfill(2)+'-'+tag+'-01';path=DATA/'Experiments'/name/'result.json'
            try:closed=read(path)
            except(FileNotFoundError,json.JSONDecodeError):continue
            if not closed.get('finished')or closed.get('all_owned_worker_jobs_closed')is not True:continue
            final=CTL/('qualified-science235-g'+str(group).zfill(2)+'-finalizer-01')
            with OwnedWorker(python=sys.executable,entry=SOURCE/'Finalize-Server15PeerMainGroup.py',
                arguments=['--contract-directory',str(EXCHANGE/'Control'/name),'--output',str(final)],
                output=DATA/'Reviews'/(final.name+'-job'),memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=145800)as worker:job=worker.wait()
            row=dict(group_ordinal=group,node_tag=tag,owned_job=job,result=str(final/'result.json'));pending.remove((group,tag))
            if job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']:
                actual=read(final/'result.json');assert actual['complete'];state['readings'].append(row)
            else:row['error']='Closed reader/native failure; no automatic model replay';state['failures'].append(row)
            save()
        state['pending']=[dict(group=g,node=t)for g,t in pending];save()
        assert time.monotonic()<deadline,'Observation deadline does not authorize restart'
        if pending:time.sleep(5)
    state['complete']=not state['failures']
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
