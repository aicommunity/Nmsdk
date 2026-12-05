"""Resume the already prepared SDK after the exact pre-constructor limit refusal."""
import json,sys,traceback
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
config=json.loads((ctl/'bound-main-p6-203-run.json').read_bytes());root=config['root'];short=root[:8]
read=lambda p:json.loads(Path(p).read_bytes())
out=ctl/'bound-main-p6-203-run-02';assert not out.exists();out.mkdir()
state=dict(kind='axone_bound_main_p6_first_group_owner',schema_version=1,root_commit=root,finished=False,
           complete=False,phase='finite_prestart_refusal_readback',source_preparation_repeated=False,
           training_repeated=False,remaining_main_p6_groups_after_requested_scope=25)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def natural(job):
    assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0
    assert job['all_processes_closed'] and not job['descendants_terminated']
save()
try:
    prior=read(ctl/'bound-main-p6-203-run-01/result.json')
    assert prior['finished'] and not prior['complete'] and prior['root_commit']==root
    assert prior['error'].endswith('RuntimeError: owned_worker_process_limit\n')
    natural(prior['prepare_owned_job'])
    prepared=read(data/'Setup'/('prepare-bound-main-p6-'+short+'-01')/'initialization.json')
    assert prepared['completed'] and prepared['root_commit']==root
    for path in (ctl/'bound-main-p6-203-run-01/steps',
        Path(r'C:\Projects\nmsdk-axone-builds')/(short+'-main-p6-release-01'),
        data/'Runtime'/(short+'-main-p6-release-01'),data/'Reviews'/('bound-main-p6-full-run-'+short+'-01'),
        data/'NativeChecks'/('main-evaluation-admission-full-'+short+'-01')):assert not path.exists(),str(path)
    source=Path(r'C:\Projects\nmsdk-axone-sdks')/short;sys.path.insert(0,str(source))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    state['phase']='owned_build_admission_and_first_group';save()
    with OwnedWorker(python=sys.executable,entry=ctl/'bound-main-p6-203-steps02.py',arguments=[],
        output=data/'Reviews'/('bound-main-p6-first-run-'+short+'-02'),memory_bytes=32*1024**3,
        maximum_processes=64,maximum_wall_seconds=7*86400)as worker:job=worker.wait()
    state['sequence_owned_job']=job;save();natural(job)
    state['complete']=True
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
