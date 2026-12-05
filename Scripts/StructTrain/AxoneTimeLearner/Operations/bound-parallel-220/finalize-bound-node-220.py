"""Own the archive-only group reader and account its verified closed outputs."""
import argparse,contextlib,hashlib,importlib.util,io,json,os,socket,sys,traceback,uuid
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--node',choices=('n08','n14'),required=True);a=p.parse_args()
assert socket.gethostname().upper()=='AQUA3060'
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');source=ctl/'bound-parallel-220-readers-01'
out=ctl/('bound-parallel-220-owner-'+a.node+'-01');assert not out.exists();out.mkdir()
root='392fa9ee2ea403a2f21cb1dd7d27eb47986620a6';archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
sys.dont_write_bytecode=True;sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd'+os.pathsep+os.environ.get('PATH','')
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
def read(path):return json.loads(Path(path).read_bytes())
def record(path):
    raw=Path(path).read_bytes();return dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
spec=importlib.util.spec_from_file_location('bound_parallel_owner_seal',source/'Seal-Server15Attempt.py')
seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
state=dict(kind='axone_bound_parallel_independent_read_owner',node=a.node,finished=False,complete=False,models_executed=False)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    pool=DiskCapacity(ctl/'bound-runtime-control-primary-capacity-v1')
    label='bound-group-0af2f8e0-'+a.node+'-summary-01';output=data/'Experiments'/label
    assert not output.exists()
    reservation=pool.reserve(label,'bound_parallel_'+a.node+'_summary',root,16*1024**2,str(uuid.uuid4()),purpose='analysis')
    entry=source/'Finalize-Server15BoundNodeGroupControls.py'
    with OwnedWorker(python=sys.executable,entry=entry,arguments=['--node',a.node,'--data-root',str(data),'--output',str(output),
        '--archive-adapter',str(source/'Seal-Server15Attempt.py'),'--producer-root',root],
        output=data/'Reviews'/(label+'-job'),memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=2400)as worker:job=worker.wait()
    state['reader_owned_job']=job;save()
    assert job['all_processes_closed']
    pointer=data/'Seals'/label/'pointer.archive.json'
    with contextlib.redirect_stdout(io.StringIO()):
        seal.seal(argparse.Namespace(data_root=data,archive_id=archive,attempt=output,seal_id=label,role='analysis',maximum_bytes=2**30,maximum_files=2000))
        seal.verify(argparse.Namespace(data_root=data,archive_id=archive,verify_pointer=pointer,maximum_bytes=2**30,maximum_files=2000))
    pool.commit_analysis_closed(read(reservation)['token'],read(pointer),job)
    actual=read(output/'result.json');state['analysis_result']=record(output/'result.json');save()
    assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and not job['descendants_terminated']
    assert actual['analysis_complete'] and actual['parallel_workers']==10 and actual['parallel_windows']==90
    assert actual['common_native_overlap_seconds']>0 and actual['all_native_and_outer_jobs_closed']
    group_pointer=data/'Seals'/('bound-group-0af2f8e0-'+a.node+'-01')/'pointer.archive.json'
    metadata_ticket=data/'Reservations/MainDisk'/('bound-group-0af2f8e0-'+a.node+'-01.json')
    pool.commit_analysis_closed(read(metadata_ticket)['token'],read(group_pointer),job)
    state.update(complete=True,parallel_windows=90,serial_windows=9,samples_per_window=30001,
        common_native_overlap_seconds=actual['common_native_overlap_seconds'],summary_pointer=record(pointer),
        all_native_and_outer_jobs_closed=True,temporary_archive_drive_released=actual['temporary_archive_drive_released'])
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
