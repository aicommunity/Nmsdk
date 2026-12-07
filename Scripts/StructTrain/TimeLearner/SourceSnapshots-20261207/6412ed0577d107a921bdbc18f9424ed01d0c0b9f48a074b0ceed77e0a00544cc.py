from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
job='M40-two-verified-COn24-reader-caches-retirement-20261203-r1';D=T/(job+'-controls');D.mkdir()
worker=r'''from pathlib import Path
import os,sys,json,time,traceback,subprocess,shutil,hashlib,stat
sys.dont_write_bytecode=True;C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);O=B/'readbacks'/q['job_id'];O.mkdir();sys.path.insert(0,str(A));log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.external_archive import resolve
p=l=None;deleted=[]
def req(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def closed(row):
 old=row['owner'];proc=Path('/proc')/str(old['pid']);live=False
 try:live=old['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()and proc.joinpath('stat').read_text().rsplit(') ',1)[1].split()[19]==old['start_ticks']
 except(FileNotFoundError,ProcessLookupError):pass
 req(not live,'old_reader_owner_live')
 text=subprocess.check_output(['systemctl','--user','show',row['unit']+'.service','-p','LoadState','-p','ActiveState','-p','MainPID','-p','ControlGroup','-p','InvocationID'],text=True);state=dict(x.split('=',1)for x in text.splitlines()if'='in x)
 req(state['MainPID']=='0'and not state['ControlGroup']and state['ActiveState']in('failed','inactive'),'old_reader_group_not_closed')
 oldstate=dict(x.split('=',1)for x in row['unit_state'].splitlines()if'='in x)
 req(state['LoadState']=='not-found'or state['InvocationID']==oldstate['InvocationID'],'old_reader_invocation_changed')
 return dict(owner_identity_live=False,state=state)
def inventory(target,members):
 req(target.resolve(strict=True)==target and target.parent.parent==B/'readbacks'and target.name=='restored','cache_absolute_scope_changed');files={}
 for folder,dirs,names in os.walk(target,followlinks=False):
  req(not any((Path(folder)/n).is_symlink()for n in dirs),'cache_directory_alias')
  for n in names:
   path=Path(folder)/n;st=path.lstat();req(stat.S_ISREG(st.st_mode),'cache_special_file');name=path.relative_to(target).as_posix();rec=file_record(path);req(name in members and rec['size']==members[name]['bytes']and rec['sha256']==members[name]['sha256'],'cache_bytes_differ:'+name);files[name]=dict(bytes=rec['size'],sha256=rec['sha256'])
 req(set(files)==set(members),'cache_namespace_different');return files
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'cache_worker_changed');req(shutil.disk_usage(B).free>=8*1024**3+4*1024**2,'cache_metadata_disk_admission')
 rows=q['rows'];req([r['name']for r in rows]==['M40-ClassicRs-COn-24-independent-primary-reader-20261201-r4','M40-ClassicRs-COn-24-independent-primary-reader-20261201-r5'],'only_two_fixed_cache_targets_allowed')
 roots=[B/'readbacks'/r['name']for r in rows];targets=[r/'restored'for r in roots]
 p=Reservations.open_existing(B/'resource-reservations.sqlite3');l=p.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in [(A,'read'),(C,'read'),(O,'write'),*((r,'write')for r in roots)]],ttl_seconds=1800,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=4*1024**2));write('reservation.json',l)
 write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 arc=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');cat=arc/'experiments/2026-12-01/ClassicRs-COn-actual-frozen-Test-20261201.json';req(file_record(cat)['sha256']=='9995809605ffa667d4dca0411015e92e165e4eb897885c6e9ddd9c38edcc1bf1','source_catalogue_changed');catalogue=json.loads(cat.read_bytes());bundlepath=resolve(catalogue['bundle'],arc);primary=resolve(catalogue['primary'],arc);bundle=json.loads(bundlepath.read_bytes());req(bundle['expanded_bytes']==156594193 and len(bundle['members'])==1420 and file_record(primary)['sha256']==bundle['archive_sha256'],'source_complete_archive_not_verified')
 proofs=[]
 for row,root,target in zip(rows,roots,targets):
  req(json.loads((root/'owner.json').read_bytes())==row['owner'],'reader_owner_record_changed');close=closed(row);local=root/'packet/bundle.json';req(file_record(local)['sha256']==file_record(bundlepath)['sha256'],'cache_bundle_differs_from_canonical_archive');first=inventory(target,bundle['members']);write(row['name']+'-verified-members.json',first);second=inventory(target,bundle['members']);req(first==second,'cache_two_complete_reads_changed');proofs.append(dict(target=str(target),logical_files=len(first),logical_bytes=sum(v['bytes']for v in first.values()),two_complete_stable_reads=True,closure=close))
 req(Reservations.read_snapshot(B/'resource-reservations.sqlite3')['reserved']['slots']==1,'other_Main_owner_appeared');before=shutil.disk_usage(B).free;write('readonly-deletion-preimage.json',dict(targets=proofs,source_catalogue=file_record(cat),canonical_bundle=file_record(bundlepath),canonical_primary=file_record(primary),all_primary_bytes_retained=True,deletions_performed=False))
 for row,target in zip(rows,targets):
  closed(row);req(target.resolve(strict=True)==target and target.is_relative_to(B/'readbacks')and target.name=='restored','final_delete_target_changed');shutil.rmtree(target);req(not target.exists(),'cache_target_still_exists');deleted.append(str(target));write('deleted-'+str(len(deleted))+'.json',dict(target=str(target),source_archive_untouched=True))
 req(file_record(primary)['sha256']==bundle['archive_sha256']and file_record(cat)['sha256']=='9995809605ffa667d4dca0411015e92e165e4eb897885c6e9ddd9c38edcc1bf1','canonical_archive_changed_after_cache_retirement');after=shutil.disk_usage(B).free
 write('terminal.json',dict(execution='completed',validity='verified_duplicate_cache_only',deleted_targets=deleted,source_archives_retained=True,old_reader_reports_and_controls_retained=True,logical_files_removed=2840,logical_bytes_removed=313188386,free_before=before,free_after=after,observed_freed_bytes=after-before,canonical_bundle=file_record(bundlepath),canonical_primary=file_record(primary),new_Native_calls=0,new_Train=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),deleted_targets=deleted,no_automatic_retry=True));raise
finally:
 if l is not None:p.release(l['token'],note='Two exact independently archived duplicate reader caches retired; all primary objects retained')
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_bytes(worker.encode());q=dict(job_id=job,unit='timelearner-'+job.lower(),base='/media/user/Data/TimeLearnerRefactor',actor='/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203',worker_sha256=hashlib.sha256(worker.encode()).hexdigest(),rows=json.loads((T/'tl-M40-two-cache-fixed-scope-20261203.json').read_bytes()));(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
r=control_dispatch('17',q['base'],job,D,memory=1024**3,wall=1900,cpu_quota_percent=100);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
