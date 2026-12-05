"""Read four actual closed serial controls; preserve failures without replay."""
import json,os,socket,sys,time,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');EXCHANGE=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');SOURCE=CTL/'qualified-control233-source-02';out=CTL/'qualified-control233-serial-finalization-01'
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True;sys.path.insert(0,str(SDK))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
pending=[('b80d969b','n15'),('63e99adf','n15'),('b80d969b','n08'),('b80d969b','n14')]
state=dict(kind='axone_qualified_control_v2_serial_finalization_queue',finished=False,complete=False,models_executed=False,readings=[],failures=[])
def read(p):return json.loads(Path(p).read_bytes())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    deadline=time.monotonic()+6*3600
    while pending:
        for root,tag in pending[:]:
            path=DATA/'Experiments'/('qc-'+root+'-'+tag+'-group-01-serial-metadata-v2')/'result.json'
            try:closed=read(path)
            except(FileNotFoundError,json.JSONDecodeError):continue
            if not closed.get('finished')or closed.get('all_owned_worker_jobs_closed')is not True:continue
            final=CTL/('qualified-control233-'+root+'-'+tag+'-serial-reader-01')
            with OwnedWorker(python=sys.executable,entry=SOURCE/'Finalize-Server15QualifiedRuntimeControls.py',
                arguments=['--contract-directory',str(EXCHANGE/'Control/qualified-runtime-controls-v2'/root/tag),'--phase','serial','--output',str(final)],
                output=DATA/'Reviews'/('qualified233-'+root+'-'+tag+'-serial-finalizer-01'),memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=7200)as worker:job=worker.wait()
            row=dict(root=root,node=tag,owned_job=job,result=str(final/'result.json'));pending.remove((root,tag))
            if job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']:
                actual=read(final/'result.json');assert actual['complete'];state['readings'].append(row)
            else:row['error']='Closed reader/native failure; no automatic model replay';state['failures'].append(row)
            save()
        state['pending']=[dict(root=r,node=t)for r,t in pending];save()
        assert time.monotonic()<deadline,'Serial control observation deadline does not authorize restart'
        if pending:time.sleep(5)
    state['complete']=not state['failures']
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
