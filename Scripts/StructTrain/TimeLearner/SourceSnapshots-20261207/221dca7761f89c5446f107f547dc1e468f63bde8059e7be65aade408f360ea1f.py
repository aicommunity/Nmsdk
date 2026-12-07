from pathlib import Path
import hashlib,json,os,shutil,sys,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,AR,S=map(Path,[q[k]for k in('base','actor','archive_root','retained_restoration')]);O=B/'readbacks'/q['job_id'];assert not O.exists();O.mkdir()
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
pool=disk=lease=dl=None;start=time.monotonic()
def req(v,r):
    if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
    req(time.monotonic()-start<1800 and not(C/'cancel.request').exists(),'SDK_code_check_cancel_or_wall')
    req(shutil.disk_usage(B).free>=24*1024**3 and _allocated_output_bytes(O)<=32*1024**2,'SDK_code_check_local_floor_or_output')
    req(shutil.disk_usage(AR).free>=8*1024**3,'SDK_code_check_archive_floor')
    if lease:pool.heartbeat(lease['token'],ttl_seconds=1200)
    if dl:disk.heartbeat(dl['token'],ttl_seconds=1200)
try:
    req(file_record(C/'worker.py')['sha256']==q['worker_sha256']and file_record(C/'Git-inventory.json')['sha256']==q['inventory_sha256'],'SDK_code_check_control_changed')
    inv=json.loads((C/'Git-inventory.json').read_bytes());req(inv['all_repositories_available']and len(inv['records'])==5307 and not inv['untracked_materialized_files'],'SDK_code_check_inventory_scope')
    before=_source_snapshot(A,q['actor_commit'])
    pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3')
    lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(O,'write'),(AR,'read'),(S,'read')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=32*1024**2))
    dl=disk.reserve(q['job_id'],[dict(path=str(AR),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=8*1024**2))
    write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
    original=AR/'experiments/2026-11-30/Jump12-BranchRs-COn-COff-cold-full-primary-20261130.json';req(file_record(original)==inv['source_catalogue'],'SDK_code_check_original_catalogue_changed')
    original_cat=json.loads(original.read_bytes());bundle=json.loads(resolve(original_cat['bundle'],AR).read_bytes());req(len(bundle['members'])==8909,'SDK_code_check_original_archive_scope')
    archived={n for n in bundle['members']if n.startswith('source-2/')};req(archived=={r['member']for r in inv['records']},'SDK_code_check_uncovered_materialized_file')
    results=[];mismatches=[]
    for i,r in enumerate(inv['records']):
        req(r['git_mode']in('100644','100755'),'SDK_code_check_special_git_mode')
        p=S/r['member'];req(p.is_file()and not p.is_symlink()and p.resolve().is_relative_to(S.resolve()),'SDK_code_check_file_escapes_restoration')
        before_stat=p.stat();size=before_stat.st_size;h1=hashlib.sha1(b'blob '+str(size).encode()+b'\0');h256=hashlib.sha256()
        with p.open('rb')as f:
            for block in iter(lambda:f.read(1024**2),b''):h1.update(block);h256.update(block)
        after_stat=p.stat();req((before_stat.st_size,before_stat.st_mtime_ns)==(after_stat.st_size,after_stat.st_mtime_ns),'SDK_code_check_file_changed_during_read')
        archive=bundle['members'][r['member']];observed=dict(bytes=size,sha256=h256.hexdigest());ok=(archive==observed==r['archive_record']and h1.hexdigest()==r['git_blob_sha1'])
        row=dict(member=r['member'],repository=r['repository'],source_commit=r['source_commit'],git_blob_sha1=r['git_blob_sha1'],observed_git_blob_sha1=h1.hexdigest(),observed=observed,matched=ok,code_like=r['code_like']);results.append(row)
        if not ok:mismatches.append(row)
        if i%128==0:guard()
    write('comparison.json',dict(records=results,mismatches=mismatches));req(not mismatches,'SDK_code_check_archived_source_differs_from_declared_commit')
    for i,r in enumerate(results):
        p=S/r['member'];actual=file_record(p);req(actual['size']==r['observed']['bytes']and actual['sha256']==r['observed']['sha256'],'SDK_code_check_original_changed_after_read')
        if i%128==0:guard()
    req(_source_snapshot(A,q['actor_commit'])==before,'SDK_code_check_actor_changed')
    report=dict(kind='timelearner_Branch_Rs_COn_COff_archived_SDK_code_Git_blob_acceptance',schema_version=1,
        original_catalogue=file_record(original),original_bundle=original_cat['bundle'],original_primary=original_cat['primary'],
        original_archive_members=8909,materialized_SDK_prefix='source-2/',materialized_files_compared=5307,
        source_repositories=inv['repositories'],all_archived_materialized_tracked_files_match_exact_Git_blobs=True,
        all_original_archive_size_SHA256_bindings_match=True,untracked_materialized_files=0,mismatches=0,
        code_like_files_compared=sum(r['code_like']for r in results),second_full_byte_read_unchanged=True,
        scope='Every materialized regular file of archived source-2 SDK, including source, scripts, build declarations and resources. Unmaterialized sparse entries are not claimed. Git executable modes retained as metadata; restored filesystem mode equivalence not asserted.',
        original_compilation_or_process_execution_not_recreated=True,training_or_recognition_results_unchanged=True,
        new_Native_calls=0,new_Train=False,scientific_verdict=None)
    write('report.json',report)
    files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json','producer/Git-inventory.json':C/'Git-inventory.json','reader/report.json':O/'report.json','reader/comparison.json':O/'comparison.json'}
    body=create_native_bundle(files,O/'reader-primary',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store(O/'reader-primary'/n,AR)for n in('bundle.json','primary.tar.xz')}
    cat=dict(report,bundle=objects['bundle.json'],primary=objects['primary.tar.xz'],members=len(body['members']),expanded_bytes=body['expanded_bytes'])
    write('catalogue.json',cat);ref=store(O/'catalogue.json',AR);named=AR/q['catalogue_relative_path'];named.parent.mkdir(parents=True,exist_ok=True);write_json_record(named,cat,output_root=AR);req(file_record(named)['sha256']==ref['sha256'],'SDK_code_check_named_catalogue_changed')
    write('terminal.json',dict(execution='completed',validity='all5307_materialized_SDK_files_match_original_Git_blobs',catalogue=ref,named_catalogue=file_record(named),verified_materialized_files=5307,code_like_files=report['code_like_files_compared'],source_repositories=8,mismatches=0,new_Native_calls=0,new_Train=False,scientific_verdict=None))
except BaseException as e:
    write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
    if dl:disk.release(dl['token'],note='Archived SDK code-to-Git comparison receipt publication ended.')
    if lease:pool.release(lease['token'],note='Read-only5307-file code-to-Git comparison ended; original restoration unchanged.')
