"""Launch only the qualified, genuinely fenced reader-recovery successor."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
OWN=C/'closed-reader319-source-01';REVIEW=D/'Reviews/closed-reader319-source-01';SOURCE=REVIEW/'source'
FENCE=C/'closed-reader319-fence-01';PRIOR=C/'peer-main-queue299-authority-n15-02/result.json'
LEGACY=C/'technical-queue272-source-qualification-01/source';SCIENCE=C/'qualified-science234-source-01'
OLD299=D/'Reviews/closed-queue299-source-02/source'
RECOVERED=D/'Reviews/retained-reader312-reanalysis-01/derived-group-result.json'
RECOVERED_OWNER=C/'retained-reader312-owner-01/result.json'


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as stream:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def reference(path):return dict(path=str(path),**record(path))


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def checked(directory):
    assert Path(directory).resolve()==SOURCE.resolve()
    own=read(OWN/'source.json');proof=read(REVIEW/'verification.json');owner=read(C/'closed-reader319-source-owner-01/result.json')
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
    assert owner['verification']==reference(REVIEW/'verification.json')
    assert proof['finished'] and proof['complete'] and proof['producer_root']==own['root_commit']
    assert proof['tests']==dict(tests_run=18,failures=0,errors=0,skipped=0)
    assert proof['source_files_record']==reference(REVIEW/'source-files.json')
    expected=read(REVIEW/'source-files.json')
    assert {path.relative_to(SOURCE).as_posix():record(path) for path in SOURCE.rglob('*') if path.is_file()}==expected
    assert {path.relative_to(LEGACY).as_posix():record(path) for path in LEGACY.rglob('*') if path.is_file()}==read(LEGACY.parent/'source-files.json')
    assert record(SOURCE/'windows_metadata_fence.py')==record(LEGACY/'windows_metadata_fence.py')
    old299=read(C/'closed-queue299-source-02/source.json')
    for row in old299['files']:
        assert record(OLD299/Path(row['workspace_path']).name)=={key:row[key] for key in ('bytes','sha256')}
    for row in own['files']:assert expected[row['name']]=={key:row[key] for key in ('bytes','sha256')}
    return own,proof


def inputs(prior):
    import peer_main_closed_reader_successor as policy
    plan=read(Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-queue-v1\plan.json'))
    completed={}
    for row in prior['groups']:
        if row['phase']=='complete':
            value=row['finalizer'];assert record(value['path'])=={key:value[key] for key in ('bytes','sha256')}
            completed[row['group_ordinal']]=read(value['path'])
    assert record(RECOVERED)==dict(bytes=33360,sha256='b40c875d3ac1fc2eff97d58718fc3ba283c1fd5781e3f686f3bd9b24573ce470')
    assert record(RECOVERED_OWNER)==dict(bytes=1223,sha256='0a552bad623aacf17dd813153213c7a50ada7b9441d5ee65d46059c292fd19bb')
    owner=read(RECOVERED_OWNER);assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
    recovered=read(RECOVERED);policy.ready(plan,prior,completed,recovered,owner['owned_job'])
    return plan,completed,recovered,owner['owned_job']


def admit_runtime(directory):
    own,_=checked(directory)
    import peer_main_closed_reader_successor as policy
    fence=read(FENCE/'result.json');policy.validate_fence(fence,reference(PRIOR))
    assert record(FENCE/'queue299-predecessor.json')==record(PRIOR)
    for name in ('tickets_inventory','claims_inventory'):
        value=fence[name];assert record(value['path'])=={key:value[key] for key in ('bytes','sha256')}
        assert all(record(path)==expected for path,expected in read(value['path']).items())
    old_owner=read(C/'closed-queue299-runtime-owner-02/result.json');job=old_owner['owned_job']
    assert old_owner['finished'] and job['all_processes_closed'] and job['returncode']==9002 and not job['descendants_terminated']
    assert job['process_times']['creation_filetime']==policy.CREATION
    return own,fence


def adopt_runtime(directory):
    own,fence=admit_runtime(directory)
    import peer_main_closed_reader_successor as policy
    prior=read(PRIOR);plan,completed,recovered,job=inputs(prior)
    return policy.adopt(plan,prior,completed,recovered,job,producer=own['root_commit'],prior_record=reference(PRIOR),
        fence=fence,fence_record=reference(FENCE/'result.json'),recovered_record=reference(RECOVERED))


def main():
    assert not sys.argv[1:];sys.dont_write_bytecode=True
    sys.path[:0]=[str(SOURCE),str(OLD299),str(LEGACY),str(SCIENCE),str(SDK)]
    own,_=admit_runtime(SOURCE)
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
    from closed_queue_recovery import atomic
    output=C/'closed-reader319-runtime-owner-01';assert not output.exists();output.mkdir()
    remaining=1796528843.414+14*86400-time.time();assert remaining>0
    state=dict(kind='axone_closed_reader319_runtime_owner',finished=False,complete=False,models_executed_by_owner=False,producer_root=own['root_commit'])
    atomic(output/'result.json',state)
    try:
        with exclusive_dispatch(C/'closed-reader319-launch.lock'):
            with OwnedWorker(python=sys.executable,entry=SOURCE/'Run-Server15PeerMainClosedReaderQueue.py',
                arguments=['--output',str(C/'peer-main-queue319-authority-n15-01')],output=D/'Reviews/closed-reader319-authority-job-01',
                memory_bytes=12*1024**3,maximum_processes=64,maximum_wall_seconds=min(int(remaining)+1800,7*86400)) as worker:
                state['owned_process']=read(D/'Reviews/closed-reader319-authority-job-01/owned-process.json');atomic(output/'result.json',state)
                job=worker.wait()
        state['owned_job']=job
        state['complete']=natural(job) and read(C/'peer-main-queue319-authority-n15-01/result.json')['complete'] is True
    except Exception:
        import traceback
        state['error']=traceback.format_exc()
    state['finished']=True;atomic(output/'result.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
