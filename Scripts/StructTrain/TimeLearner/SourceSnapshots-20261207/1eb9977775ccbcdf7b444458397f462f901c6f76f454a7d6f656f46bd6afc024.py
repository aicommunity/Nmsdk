from pathlib import Path
import os,sys,json,subprocess,hashlib,traceback,shutil
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,D,AR=map(Path,[q[k]for k in ('base','actor','data','archive')]);O=B/'readbacks'/q['job_id'];W=D/'workspaces/CLI-route-readers'/q['job_id']
assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.external_archive import resolve,materialize,store_data2
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
p=d=l=dl=None
def req(v,r):
    if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
try:
    req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'CLI_reader_worker_changed');before=_source_snapshot(A,q['actor_commit'])
    req(shutil.disk_usage(B).free>=8*1024**3+8*1024**2 and shutil.disk_usage(D).free>=32*1024**3+16*1024**2,'CLI_reader_disk_admission')
    p=Reservations.open_existing(B/'resource-reservations.sqlite3');d=Reservations.open_existing(q['data_registry'])
    l=p.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in ((A,'read'),(C,'read'),(AR,'read'),(O,'write'))],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=8*1024**2))
    dl=d.reserve(q['job_id'],[dict(path=str(v),access='write')for v in (W,D/'archive')],ttl_seconds=1200,demands=dict(disk_bytes=16*1024**2))
    write('reservations.json',dict(main=l,data2=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
    cat=json.loads(resolve(q['catalogue'],AR,data_root=D).read_bytes());req(cat['kind']=='timelearner_current_CLI_routes_primary'and cat['members']==47 and cat['checks']==17,'CLI_reader_catalogue_scope')
    primary=W/'primary';primary.mkdir()
    for n in ('bundle.json','primary.tar.xz'):materialize(cat['objects'][n],primary/n,AR,data_root=D)
    restored=W/'restored';restoration=restore_native_bundle(primary/'bundle.json',restored)
    t=json.loads((restored/'source-results/terminal.json').read_bytes());req(t['checks_count']==17 and t['all_expected_statuses']and t['source_namespace_unchanged']and t['new_Native_calls']==0,'CLI_reader_original_result')
    req(hashlib.sha256((restored/'source-CLI/Scripts/StructTrain/TimeLearner/__main__.py').read_bytes()).hexdigest()==cat['main_sha256'],'CLI_reader_original_main')
    for item in t['checks']:
        for field in ('stdout','stderr'):
            record=item[field];r=file_record(restored/'source-results'/Path(record['path']).name)
            req((r['size'],r['sha256'])==(record['size'],record['sha256']),'CLI_reader_original_log:'+item['id'])
    gitdir=O/'Git-verifier';gitdir.mkdir();subprocess.run(['git','init','-q',str(gitdir)],check=True,capture_output=True)
    v=subprocess.run(['git','-C',str(gitdir),'bundle','verify',str(restored/'Git-controls/original-controls.bundle')],capture_output=True,timeout=45);req(v.returncode==0,'CLI_reader_original_control_bundle')
    req(_source_snapshot(A,q['actor_commit'])==before,'CLI_reader_actor_changed')
    receipt=dict(kind='timelearner_current_CLI_routes_independent_primary_reader',schema_version=1,execution='completed',catalogue=q['catalogue'],restoration=restoration,members=47,checks=17,all_original_output_bytes_verified=True,accepted_root=cat['accepted_root'],main_sha256=cat['main_sha256'],original_paths_required=False,new_CLI_checks=0,new_Native_calls=0,new_Train=False,whole_stage9_accepted=False,scientific_verdict=None)
    write('receipt.json',receipt);ref=store_data2(O/'receipt.json',D);resolve(ref,data_root=D);write('terminal.json',dict(execution='completed',receipt=ref,members=47,checks=17,new_Native_calls=0,scientific_verdict=None))
except BaseException as e:
    write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
    if dl:d.release(dl['token'],note='Independent current CLI source/log restoration ended.')
    if l:p.release(l['token'],note='No CLI/model checks repeated.')
