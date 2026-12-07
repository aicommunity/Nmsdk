from pathlib import Path,PureWindowsPath
import datetime,gc,hashlib,json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A));arc=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES,create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.frozen_matrix_results import summarize
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();before=_source_snapshot(A,q['actor_commit']);catalogue=arc/q['catalogue_relative'];cr=file_record(catalogue);assert cr['sha256']==q['catalogue_sha256'];cat=load(catalogue);assert cat['cadence_conditions']==32 and cat['new_foil_conditions']==1 and cat['expanded_bytes']<8*1024**3 and shutil.disk_usage(B).free>24*1024**3;pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(arc,'read'),(B/'readbacks'/q['previous_reader'],'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=8*1024**3));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));stop=threading.Event();errors=[];started=time.monotonic()
heartbeat_lock=threading.Lock()
def guard():
 if errors:raise RuntimeError('reader_watchdog_previously_failed:'+repr(errors))
 if time.monotonic()-started>=20000:raise RuntimeError('reader_wall_budget')
 if(C/'cancel.request').exists():raise RuntimeError('reader_cancel_requested')
 if shutil.disk_usage(B).free<16*1024**3:raise RuntimeError('reader_disk_floor')
 if _allocated_output_bytes(O)>8*1024**3:raise RuntimeError('reader_output_budget')
 with heartbeat_lock:pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:
   detail=dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),elapsed=time.monotonic()-started,free_bytes=shutil.disk_usage(B).free);errors.append(detail);write(O/'watchdog-failure.json',detail);import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 previous=B/'readbacks'/q['previous_reader'];assert load(previous/'failure.json')['no_Native_retry'];owner=load(previous/'owner.json');stat=Path('/proc')/str(owner['pid'])/'stat';assert not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks'])or stat.read_text().rsplit(')',1)[1].split()[0]in ['Z','X'];R=previous/'restored';bundle_metadata=load(resolve(cat['bundle'],arc));assert bundle_metadata==load(previous/'packet/bundle.json');seen=set()
 for folder,dirs,names in os.walk(R):
  assert all(not(Path(folder)/d).is_symlink()for d in dirs)
  for name in names:
   path=Path(folder)/name;rel=path.relative_to(R).as_posix();assert not path.is_symlink()and rel in bundle_metadata['members'];record=file_record(path);expected=bundle_metadata['members'][rel];assert record['size']==expected['bytes']and record['sha256']==expected['sha256'];seen.add(rel)
 assert seen==set(bundle_metadata['members'])and len(seen)==cat['members'];restoration=dict(kind='timelearner_reused_closed_restoration_fresh_full_byte_verification',archive_members_verified=len(seen),original_bundle=file_record(previous/'packet/bundle.json'),source_restoration=file_record(previous/'restoration.json'),restored_directory=str(R),all_member_bytes_reverified=True,no_Native_calls=True);write(O/'restoration.json',restoration)
 def git(root,*args):return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.STDOUT,timeout=90)
 declaration=load(R/'matrix-declaration/request.json');bindings=[];git_area=O/'verified-control-Git';git_area.mkdir();roles=[('matrix',R/'matrix-declaration'),('archive',R/'archive-declaration'),('repeat',R/'verified-repeat-controls')]+[('case-'+x['name'],R/'condition-controls'/x['name'])for x in declaration['studies']]
 for role,physical in roles:
  packet=R/'control-Git'/(role+'-controls.bundle');repo=git_area/role;repo.mkdir();git(repo,'init','-q');git(repo,'bundle','verify',str(packet));git(repo,'fetch','--no-recurse-submodules','--quiet',str(packet),'HEAD');head=git(repo,'rev-parse','FETCH_HEAD').decode().strip();git(repo,'update-ref','refs/heads/verified',head)
  if role.startswith('case-'):assert head==load(R/'matrix-declaration'/(role[5:]+'-prepared.json'))['commit']
  tracked=git(repo,'ls-tree','-r','--name-only',head).decode().splitlines()
  for rel in tracked:assert (physical/rel).read_bytes()==git(repo,'show',head+':'+rel)
  bindings.append(dict(role=role,commit=head,tracked_bytes_verified=len(tracked),bundle=file_record(packet)));guard()
 assert len(bindings)==36;write(O/'control-Git-closure.json',dict(complete=True,controls=bindings,previous_source_bytes_unchanged=True));decl=load(R/'matrix-declaration/request.json');assert len(decl['studies'])==33;expected=[x['name']for x in decl['studies']if x['study']['protocol']=='cadence'];assert len(set(expected))==32;runtime=load(R/'runtime-manifest.json');rows=[];data_rows=[];audits=[];model=None;observations=0
 for index,item in enumerate(decl['studies']):
  name=item['name'];root=R/'conditions'/name;N=root/'native';job=load(N/'job.json');current_model=job['source_model_data'];audit=audit_execution('physical-model-evaluate',N,job,(current_model,));metrics=audit['metrics'];saved=load(root/'terminal.json');assert audit['frozen_model_verified']and metrics['validity']=='valid'and metrics['pooled_counts']==saved['counts']and len(metrics['trials'])==saved['trials']and saved['study']==item['study'];model=current_model if model is None else model;assert current_model==model
  loaded=load(root/'process/loaded-files.json')
  for rec in loaded:
   p=R/'actual-loaded-files'/rec['sha256']/PureWindowsPath(rec['path']).name;r=file_record(p);assert r['size']==rec['size']and r['sha256']==rec['sha256']
  write(O/(name+'-audit.json'),audit);audits.append(O/(name+'-audit.json'));rows.append((name,dict(phase=name,execution='completed',validity='valid',counts=metrics['pooled_counts'])));data_rows.append(dict(name=name,source_terminal=file_record(root/'terminal.json'),model_revision=metrics['model_revision'],threshold=metrics['effective_threshold'],trials=len(metrics['trials']),counts=metrics['pooled_counts'],all_actual_loaded_bytes_retained=True,loaded_files=len(loaded),native_execution_reattested=False));observations+=len(metrics['trials']);(O/'progress.json').write_text(json.dumps(dict(phase='independent-full-physical-audits',completed=index+1,declared=33))+'\n');del audit,job,metrics,current_model;gc.collect();guard()
 summary=summarize(rows,expected,extra_phases=('new-foils',));assert summary['all_declared_conditions_valid'];pairs=[]
 with trial_response_comparison(model,physical_data=True)as compare:
  for cadence in ['long','short']:
   for rotation in range(8):
    a=R/'conditions'/f'cadence-{cadence}-r{rotation}-reset/native';b=R/'conditions'/f'cadence-{cadence}-r{rotation}-preserve/native';check=compare(load(a/'trial-0.json'),load(b/'trial-0.json'));assert check['response_preserved'];pairs.append(dict(cadence=cadence,rotation=rotation,result=check));gc.collect()
 assert file_record(catalogue)==cr and _source_snapshot(A,q['actor_commit'])==before;report=dict(cases=data_rows,matrix=summary,paired_same_cadence_first_trials=pairs,observations_reaudited=observations,archive_members_verified=restoration['archive_members_verified'],original_runtime_and_native_ownership_not_reattested=True,all_actual_loaded_bytes_retained=True,all_per_condition_control_Git_bundles_verification_pending=False,restored_directory=str(R),temporal_gallery_pending=True,new_native_model_calls=0,scientific_verdict=None);write(O/'report.json',report);files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py','report.json':O/'report.json','restoration.json':O/'restoration.json'}
 for p in audits:files['audits/'+p.name]=p
 files['control-Git-closure.json']=O/'control-Git-closure.json'
 bundle=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);receipt=dict(kind='timelearner_Win14_Ns_Gen_cap32_33_condition_independent_primary_reader',schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=bundle['expanded_bytes'],source_catalogue=cr,conditions=33,observations_reaudited=observations,paired_first_trials=16,original_native_ownership_reattested=False,control_Git_closure_pending=False,new_native_model_calls=0,scientific_verdict=None);friendly=arc/'experiments/2026-11-30/Win14-NsGen-cap32-33conditions-independent-reader4-20261130-r2.json';write(friendly,receipt);prior=None
 for attempt in range(6):
  try:
   fr=file_record(friendly)
   if prior==fr:break
   prior=fr
  except(OSError,RuntimeError):prior=None
  time.sleep(2)
 else:raise RuntimeError('owned_catalogue_not_settled')
 write(O/'terminal.json',dict(execution='completed',catalogue=fr,receipt=receipt,observations_reaudited=observations,all33_data_audits=True,paired_first_trials=16,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),watchdog_errors=errors,traceback=traceback.format_exc(),new_native_model_calls=0,no_Native_retry=True));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Closed independent frozen observation reader; no Native processes launched.')
