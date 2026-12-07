from pathlib import Path
import os, sys, json, subprocess, traceback, shutil
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent; q=json.loads((C/'request.json').read_bytes())
B,A,D=map(Path,[q[k]for k in ('base','actor','data')])
O=B/'readbacks'/q['job_id']; W=D/'workspaces/CLI-route-primary'/q['job_id']
assert not O.exists() and not W.exists(); O.mkdir(); W.mkdir(parents=True)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.archive_retirement import snapshot
from Scripts.StructTrain.TimeLearner.closed_native_collection import verify_closed_namespace
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store_data2,resolve
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
p=d=l=dl=None
def req(v,r):
    if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
try:
    req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'CLI_primary_worker_changed')
    before=_source_snapshot(A,q['actor_commit']); S=B/'readbacks'/q['source_job'];SC=B/'requests'/q['source_job']
    terminal=json.loads((S/'terminal.json').read_bytes()); req(terminal['execution']=='completed' and terminal['checks_count']==17 and terminal['new_Native_calls']==0,'CLI_primary_source_not_accepted')
    state=subprocess.check_output(['systemctl','--user','show','tl-'+q['source_job']+'.service','-p','MainPID','-p','ActiveState','-p','ControlGroup'],text=True)
    req('MainPID=0\n' in state and 'ActiveState=active\n' not in state,'CLI_primary_source_still_live')
    req(shutil.disk_usage(B).free>=int(1.5*1024**3)+8*1024**2 and shutil.disk_usage(D).free>=32*1024**3+64*1024**2,'CLI_primary_disk_admission')
    p=Reservations.open_existing(B/'resource-reservations.sqlite3');d=Reservations.open_existing(q['data_registry'])
    l=p.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in ((A,'read'),(C,'read'),(S,'read'),(SC,'read'),(O,'write'))],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=8*1024**2))
    dl=d.reserve(q['job_id'],[dict(path=str(v),access='write')for v in (W,D/'archive')],ttl_seconds=1200,demands=dict(disk_bytes=64*1024**2))
    write('reservations.json',dict(main=l,data2=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
    s=snapshot(S.parent,[S.name]);regular=s['regular'][S.name];req(not s['links'][S.name],'CLI_primary_source_alias')
    declarations=[dict(root=str(S),relative_path=n,expected_bytes=v['bytes'],expected_sha256=v['sha256'])for n,v in regular.items()]
    files={'source-results/'+n:S/n for n in regular}
    for folder,dirs,names in os.walk(SC):
        dirs[:]=[n for n in dirs if n!='.git']
        for n in names:
            path=Path(folder)/n;req(not path.is_symlink(),'CLI_primary_control_alias');files['source-controls/'+path.relative_to(SC).as_posix()]=path
    bundle=W/'original-controls.bundle';subprocess.run(['git','-C',str(SC),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True,timeout=45)
    files['Git-controls/original-controls.bundle']=bundle
    files['source-CLI/Scripts/StructTrain/TimeLearner/__main__.py']=A/'Scripts/StructTrain/TimeLearner/__main__.py'
    for n in ('request.json','worker.py','prior-archive-failure.json'):files['producer/'+n]=C/n
    write('source-closure.json',dict(original_controller_state=state,source_job=q['source_job'],kind='administrative_closed_metadata_controller_observation',contained_binding_attested=False,new_Native_calls=0))
    files['producer/source-closure.json']=O/'source-closure.json'
    req(sum(v.stat().st_size for v in files.values())<=8*1024**2,'CLI_primary_source_bound')
    result=create_native_bundle(files,W/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True)
    objects={n:store_data2(W/'primary'/n,D)for n in ('bundle.json','primary.tar.xz')}
    for ref in objects.values():resolve(ref,data_root=D)
    verify_closed_namespace(S,declarations,{});req(_source_snapshot(A,q['actor_commit'])==before,'CLI_primary_actor_changed')
    catalogue=dict(kind='timelearner_current_CLI_routes_primary',schema_version=1,source_job=q['source_job'],source_control_commit=q['source_control_commit'],accepted_root=terminal['accepted_root'],main_git_blob=terminal['main_git_blob'],main_sha256=terminal['main_sha256'],objects=objects,members=len(result['members']),expanded_bytes=result['expanded_bytes'],checks=17,new_Native_calls=0,new_Train=False,whole_stage9_accepted=False,scientific_verdict=None)
    write('catalogue.json',catalogue);ref=store_data2(O/'catalogue.json',D);resolve(ref,data_root=D)
    write('terminal.json',dict(execution='completed',validity='complete17_CLI_check_bytes_only',catalogue=ref,members=len(result['members']),new_Native_calls=0,new_Train=False,scientific_verdict=None))
except BaseException as e:
    write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
    if dl:d.release(dl['token'],note='Exact closed CLI metadata primary saved, no model calls.')
    if l:p.release(l['token'],note='Original source/results retained, no Native calls.')
