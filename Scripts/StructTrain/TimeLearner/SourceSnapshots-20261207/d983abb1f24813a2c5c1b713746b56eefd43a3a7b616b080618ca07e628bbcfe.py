from pathlib import Path
import ctypes,datetime,gc,hashlib,json,os,shutil,subprocess,sys,time,traceback,uuid
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);sys.path.insert(0,str(A));log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.windows_closed_frequency_recognition import _group_closed
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.prepared_physical_repeat import source_for_study
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
from Scripts.StructTrain.TimeLearner.frozen_matrix_results import summarize
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
try:
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256'];api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearnerMatrixArchive-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=64;limits.job_memory=4*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));h=k.OpenProcess(0x101000,False,os.getpid())
 try:write(C/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
 finally:k.CloseHandle(h)
 S=B/'controls'/q['source_matrix'];source_owner=load(S/'owner.json');start=time.monotonic()
 while live(api,k,source_owner):
  assert time.monotonic()-start<q['maximum_wait_seconds']and not(C/'cancel.request').exists();time.sleep(15)
 assert not(S/'failure.json').exists();end=load(S/'terminal.json');assert end['execution']=='completed'and end['completed_cases']==33;decl=load(S/'request.json');assert len(decl['studies'])==33;expected=[x['name']for x in decl['studies']if x['study']['protocol']=='cadence'];assert len(expected)==32 and len(set(expected))==32
 O=B/'jobs'/q['job_id'];assert not O.exists();O.mkdir();before=_source_snapshot(A,q['actor_commit']);repeat_controls=Path(q['verified_repeat_controls']);observed=source_for_study(repeat_controls);rows=[];roots={};controls={};terminals={}
 for item in decl['studies']:
  name=item['name'];root=B/'jobs'/(q['source_matrix']+'-'+name);control=B/'controls'/root.name;t=load(root/'terminal.json');saved=load(S/(name+'-closed.json'));assert t==saved['terminal']and t['study']==item['study']and t['execution']=='completed'and t['validity']=='valid'and t['frozen_model_verified'];rows.append((name,dict(t,phase=name)));roots[name]=root;controls[name]=control;terminals[name]=t
  for p in root.rglob('owned-process.json'):
   owner=load(p);assert _group_closed(api,k,owner)  # Fresh named Job closure is authoritative for owned descendants; no inference from reused PIDs.
 summary=summarize(rows,expected,extra_phases=('new-foils',));assert summary['all_declared_conditions_valid'];pairs=[]
 with trial_response_comparison(observed['model'],physical_data=True)as compare:
  for cadence in ['long','short']:
   for rotation in range(8):
    reset=roots[f'cadence-{cadence}-r{rotation}-reset'];preserve=roots[f'cadence-{cadence}-r{rotation}-preserve'];jobs=[load(p/'native/job.json')for p in [reset,preserve]];assert all(j['trials'][0]['reset_policy']=='reset_per_trial'for j in jobs);assert jobs[0]['trials'][0]['duration']==jobs[1]['trials'][0]['duration'];comparison=compare(load(reset/'native/trial-0.json'),load(preserve/'native/trial-0.json'));assert comparison['response_preserved'];pairs.append(dict(cadence=cadence,rotation=rotation,comparison=comparison));gc.collect()
 result=dict(matrix=summary,new_foils=terminals['new-foils'],paired_same_cadence_first_trials=pairs,all16_first_trials_preserved=True,source_model_revision=end['stages'][0]['terminal']['model_revision'],independent_positive_holdout=False,new_native_model_calls=0,source_training_certificate_transferred=False,scientific_verdict=None);write(O/'matrix-result.json',result);files={}
 def tree(prefix,root):
  root=Path(root).resolve(strict=True)
  for folder,dirs,names in os.walk(root):
   dirs[:]=[x for x in dirs if x!='.git']
   for name in names:
    if name=='.git':continue
    p=Path(folder)/name;assert not p.is_symlink()and not p.is_junction();files[prefix+'/'+p.relative_to(root).as_posix()]=p
 for name,root in roots.items():
  tree('conditions/'+name,root);tree('condition-controls/'+name,controls[name]);loaded=load(root/'process/loaded-files.json')
  for rec in loaded:
   p=Path(rec['path']);assert file_record(p)==rec;files['actual-loaded-files/'+rec['sha256']+'/'+p.name]=p
 tree('matrix-declaration',S);tree('archive-declaration',C);tree('verified-repeat-controls',repeat_controls);tree('verified-repeat-primary',observed['output']);tree('verified-repeat-inputs',Path(observed['model_path']).parent);tree('analysis-source',A);runtime=load(controls['new-foils']/'runtime.json');SDK=Path(load(controls['new-foils']/'worker-spec.json')['sdk_source'])if(controls['new-foils']/'worker-spec.json').is_file()else Path(q['sdk']);assert source_closure(SDK)==runtime['source_closure'];tree('SDK-source',SDK);files['runtime-manifest.json']=controls['new-foils']/'runtime.json';files['matrix-result.json']=O/'matrix-result.json'
 for role in ['compiler','app_ini','executable']:
  rec=runtime[role];p=Path(rec['path']);r=file_record(p);assert all(r[z]==rec[z]for z in('size','sha256'));files['runtime-build/'+role+'-'+p.name]=p
 git_roots=[('matrix',S),('archive',C),('repeat',repeat_controls)]+[('case-'+name,root)for name,root in controls.items()]
 for name,root in git_roots:
  p=O/(name+'-controls.bundle');subprocess.run(['git','-C',str(root),'bundle','create',str(p),'HEAD'],check=True,capture_output=True,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW);files['control-Git/'+p.name]=p
 expanded=sum(p.stat().st_size for p in files.values());assert expanded<=32*1024**3 and shutil.disk_usage(B).free>=36*1024**3;bundle=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);archive=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'];needed=(O/'bundle/primary.tar.xz').stat().st_size+(O/'bundle/bundle.json').stat().st_size;assert needed<=2*1024**3
 while shutil.disk_usage(archive).free<16*1024**3+needed:
  assert time.monotonic()-start<q['maximum_wait_seconds']and not(C/'cancel.request').exists();time.sleep(30)
 primary=store(O/'bundle/primary.tar.xz',archive);reference=store(O/'bundle/bundle.json',archive);assert _source_snapshot(A,q['actor_commit'])==before;receipt=dict(kind='timelearner_frozen_Classic_Ns_Gen_33_conditions_primary',schema_version=1,bundle=reference,primary=primary,members=len(files),expanded_bytes=bundle['expanded_bytes'],cadence_conditions=32,new_foil_conditions=1,paired_same_cadence_first_trials=16,all_primary_Native_owned_groups_closed=True,actual_loaded_bytes_retained=True,source_training_certificate_transferred=False,original_Train_history_not_reaudited=True,per_case_and_repeat_Git_bundles_retained=True,independent_restore_and_full_case_audits_pending=True,new_native_model_calls=0,scientific_verdict=None);friendly=archive/'experiments/2026-11-30/ClassicNsGen-cap32-32-cadence-and-new-foils-Win14-primary-20261130.json';write(friendly,receipt);assert load(friendly)==receipt;write(C/'terminal.json',dict(execution='completed',result=file_record(O/'matrix-result.json'),catalogue=file_record(friendly),receipt=receipt,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(C/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),new_native_model_calls=0,no_Native_retry=True));traceback.print_exc();raise
