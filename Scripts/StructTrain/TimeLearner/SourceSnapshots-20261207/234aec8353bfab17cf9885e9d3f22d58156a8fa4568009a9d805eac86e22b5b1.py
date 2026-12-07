from pathlib import Path
import json,os,shutil,subprocess,sys,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,AR=map(Path,[q[k]for k in('base','actor','archive_root')]);O=B/'readbacks'/q['job_id']
assert not O.exists();O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1)
sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,create_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
pool=disk=lease=dl=None
def req(v,r):
    if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def same(actual,expected):return actual['size']==expected['size']and actual['sha256']==expected['sha256']
try:
    req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'independent_byte_worker_changed')
    before=_source_snapshot(A,q['actor_commit'])
    req(shutil.disk_usage(B).free>=24*1024**3+256*1024**2 and shutil.disk_usage(AR).free>=8*1024**3+8*1024**2,'independent_byte_disk_admission')
    pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3')
    old_console=Path(q['retained_original_Console'])
    lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(O,'write'),(AR,'read'),(old_console.parent,'read')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=768*1024**2,disk_bytes=256*1024**2))
    dl=disk.reserve(q['job_id'],[dict(path=str(AR),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=8*1024**2))
    write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
    catpath=AR/q['catalogue_relative_path'];req(file_record(catpath)['sha256']==q['catalogue_sha256'],'independent_byte_catalogue_changed')
    cat=json.loads(catpath.read_bytes());req(cat['members']==44 and cat['unique_actual_loaded_records']==28 and cat['new_loaded_file_members']==27 and cat['already_present_in_original_archive']==1,'independent_byte_source_scope')
    packet=O/'packet';packet.mkdir();shutil.copyfile(resolve(cat['bundle'],AR),packet/'bundle.json');shutil.copyfile(resolve(cat['primary'],AR),packet/'primary.tar.xz')
    restored=O/'restored';restoration=restore_native_bundle(packet/'bundle.json',restored,compatibility=RETAIN_ALIASES)
    req(restoration['archive_members_verified']==44,'independent_byte_missing_supplement_member')
    write('restoration.json',restoration)
    proof=json.loads((restored/'producer/byte-coverage.json').read_bytes());source=json.loads((restored/'source/bundle.json').read_bytes())
    req(len(source['members'])==8909 and source['archive_sha256']==cat['original_source_primary']['sha256'],'independent_byte_original_source_changed')
    old_cat=AR/'experiments/2026-11-30/Jump12-BranchRs-COn-COff-cold-full-primary-20261130.json'
    req(file_record(old_cat)==cat['original_source_catalogue'],'independent_byte_original_catalogue_changed')
    captures={};unique={}
    for role in ['C-On','C-Off']:
        for phase in ['preflight','train']:
            name=role+'-'+phase;path=restored/'captures'/name/'loaded-files.json';records=json.loads(path.read_bytes());req(len(records)==28,'independent_byte_capture_dimension')
            original_member='source-0/'+role+'/'+phase+'/process/loaded-files.json';actual=file_record(path)
            req(source['members'][original_member]==dict(bytes=actual['size'],sha256=actual['sha256']),'independent_byte_capture_not_original')
            captures[name]=len(records)
            for record in records:
                if record['path']in unique:req(unique[record['path']]==record,'independent_byte_conflicting_capture')
                unique[record['path']]=record
    req(len(unique)==28 and sum(captures.values())==112,'independent_byte_capture_cardinality')
    verified=[]
    for row in proof['added']:
        actual=file_record(restored/row['supplement_member']);expected=row['record']
        req(same(actual,expected) and unique[expected['path']]==expected,'independent_byte_added_record_mismatch')
        verified.append(dict(source_path=expected['path'],expected=expected,restored=actual,origin='new_supplement'))
    req(len(verified)==27 and len(proof['already_in_original'])==1,'independent_byte_record_partition')
    for row in proof['already_in_original']:
        expected=row['record'];actual=file_record(old_console)
        req(unique[expected['path']]==expected and same(actual,expected),'independent_byte_retained_Console_changed')
        req(all(source['members'][n]==dict(bytes=expected['size'],sha256=expected['sha256'])for n in row['original_members']),'independent_byte_Console_source_link_changed')
        verified.append(dict(source_path=expected['path'],expected=expected,retained_original_restore=actual,original_source_members=row['original_members'],origin='previously_restored_original_primary'))
    req({r['source_path']for r in verified}==set(unique),'independent_byte_uncovered_loaded_record')
    req(all(r['state']['all_processes_closed']for r in proof['original_groups_reobserved_closed']),'independent_byte_source_closure_receipt')
    report=dict(kind='timelearner_Branch_Rs_COn_COff_loaded_bytes_independent_acceptance',schema_version=1,
        source_catalogue=file_record(catpath),source_bundle=cat['bundle'],source_primary=cat['primary'],restoration=restoration,
        original_primary=cat['original_source_primary'],original_source_members=8909,capture_bindings=captures,
        unique_loaded_records=28,verified_loaded_records=verified,all112_original_capture_bindings_covered=True,
        original_executable_independently_rehashed_from_retained_full_restore=True,
        original_Train_loaded_byte_archive_gap_closed=True,original_training_outcome_unchanged=True,
        original_process_execution_not_recreated=True,Train_runtime_validity_not_automatically_upgraded=True,
        source_code_manifest_and_commit_closure_not_reviewed_by_this_byte_only_check=True,
        source_groups_not_reinspected_on_wrong_host=True,new_Native_calls=0,new_Train=False,scientific_verdict=None)
    write('report.json',report)
    req(_source_snapshot(A,q['actor_commit'])==before,'independent_byte_actor_changed')
    G=O/'producer.bundle';subprocess.run(['git','-C',str(C),'bundle','create',str(G),'HEAD'],check=True,capture_output=True,timeout=30)
    body=create_native_bundle({'reader/report.json':O/'report.json','reader/restoration.json':O/'restoration.json','producer/request.json':C/'request.json','producer/worker.py':C/'worker.py','producer/control.bundle':G},O/'reader-primary',dictionary_bytes=8*1024**2,deduplicate_content=True)
    objects={n:store(O/'reader-primary'/n,AR)for n in('bundle.json','primary.tar.xz')}
    catalogue=dict(kind='timelearner_Branch_Rs_COn_COff_loaded_byte_supplement_independent_reader',schema_version=1,bundle=objects['bundle.json'],primary=objects['primary.tar.xz'],members=len(body['members']),expanded_bytes=body['expanded_bytes'],source_catalogue=file_record(catpath),all112_original_capture_bindings_covered=True,unique_loaded_records=28,original_Train_loaded_byte_archive_gap_closed=True,source_code_manifest_and_commit_closure_not_reviewed=True,new_Native_calls=0,new_Train=False,scientific_verdict=None)
    write('catalogue.json',catalogue);ref=store(O/'catalogue.json',AR)
    named=AR/q['output_catalogue_relative_path'];named.parent.mkdir(parents=True,exist_ok=True);write_json_record(named,catalogue,output_root=AR);req(file_record(named)['sha256']==ref['sha256'],'independent_byte_named_bytes_changed')
    write('terminal.json',dict(execution='completed',validity='independent_original_loaded_byte_archive_coverage',catalogue=ref,named_catalogue=file_record(named),verified_supplement_members=44,original_capture_bindings=112,unique_loaded_records=28,original_Train_loaded_byte_archive_gap_closed=True,source_code_manifest_and_commit_closure_not_reviewed=True,new_Native_calls=0,new_Train=False,scientific_verdict=None))
except BaseException as e:
    write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
    if dl:disk.release(dl['token'],note='Independent byte-coverage receipt publication ended.')
    if lease:pool.release(lease['token'],note='Independent44-member/28-loaded-record verification ended; no Native call.')
