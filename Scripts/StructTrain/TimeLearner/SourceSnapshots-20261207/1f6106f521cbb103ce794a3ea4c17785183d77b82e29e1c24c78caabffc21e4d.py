from pathlib import Path
import os,sys,json,time,subprocess,hashlib,threading,traceback,shutil
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,S,SC,arc=map(Path,[q[k]for k in ['base','actor','source_directory','source_controls','archive']]);O=B/'readbacks'/q['job_id'];sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
def load(p):return json.loads(Path(p).read_bytes())
def need(v,why):
 if not v:raise RuntimeError(why)
def write(p,v,root=None):return write_json_record(p,v,output_root=O if root is None else root)['file']
def tree(files,prefix,root):
 root=Path(root).resolve(strict=True)
 for directory,dirs,names in os.walk(root,followlinks=False):
  dirs[:]=sorted(d for d in dirs if d!='.git');need(not any((Path(directory)/d).is_symlink()for d in dirs),'source_directory_alias')
  for name in sorted(names):
   if name=='.git':continue
   p=Path(directory)/name
   if p.is_symlink():need(p.parent.name=='EventsLog'and p.name in ['NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR','NeuroModeler.FATAL']and p.resolve(strict=True).parent==p.parent,'unexpected_source_file_alias')
   files[prefix+'/'+p.relative_to(root).as_posix()]=p
need(file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists(),'fresh_Ns48_publication_required');need(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'archive_marker_changed');before=_source_snapshot(A,q['actor_commit']);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');start=time.monotonic()
while pool.inspect()['reserved']['slots']:
 need(time.monotonic()-start<7200 and not(C/'cancel.request').exists(),'Ns48_publication_real_slot_wait');time.sleep(5)
need(shutil.disk_usage(B).free>=32*1024**3+512*1024**2 and shutil.disk_usage(arc).free>=8*1024**3+128*1024**2,'Ns48_publication_disk_admission');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(C,'read'),(A,'read'),(S,'read'),(SC,'read'),(O,'write'),(arc,'read')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=512*1024**2));ap=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3');al=None;stop=threading.Event();errors=[]
try:
 al=ap.reserve(q['job_id']+'-archive',[dict(path=str(arc),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=128*1024**2));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 def watch():
  while not stop.wait(10):
   try:
    need(_allocated_output_bytes(O)<=512*1024**2 and shutil.disk_usage(B).free>=32*1024**3 and shutil.disk_usage(arc).free>=8*1024**3 and not(C/'cancel.request').exists(),'Ns48_publication_bound');pool.heartbeat(lease['token'],ttl_seconds=1200);ap.heartbeat(al['token'],ttl_seconds=1200)
   except BaseException as e:errors.append(repr(e));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();source=load(S/'terminal.json');need(source['execution']=='completed'and source['profiles']==2 and subprocess.check_output(['git','-C',str(SC),'rev-parse','HEAD'],text=True).strip()==q['source_control_commit'],'source_Ns_pair_completion_or_control_changed');dep=arc/q['training_catalogue']['relative_path'];need(file_record(dep)['sha256']==q['training_catalogue']['sha256'],'training_dependency_changed');d=load(dep);resolve(d['bundle'],arc);resolve(d['primary'],arc);result=load(S/'result.json');need({c['profile_id']for c in result['cases']}=={'asymrm_c1nf','tau_h0_cquarter'},'Ns_profile_set_changed');proofs=[];files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
 for case in result['cases']:
  need(case['original_training_outcome']=='budget_exhausted'and case['training_completed']is False,'source_training_outcome_changed');pid=case['profile_id'];phases=[]
  for phase in case['phases']:
   name=phase['phase']
   if name in ['baseline','confirmation','frozen-test']:
    P=Path(phase['run_manifest']['path']).parent;need(file_record(P/'run-manifest.json')==phase['run_manifest']and inspect(P/'process/contained')['all_processes_closed'],'source_eval_manifest_or_group');audit=audit_run_manifest(P/'run-manifest.json');m=load(P/'run-manifest.json');need(audit['run_evidence_consistent']and m['execution']=='completed'and m['validity']=='valid'and m['analysis']['frozen_model_verified']and len(m['analysis']['metrics']['trials'])==8 and m['analysis']['metrics']['pooled_counts']==phase['counts'],'source_Ns_full_evaluation_required');phases.append(dict(phase=name,audit=audit,manifest=phase['run_manifest'],counts=phase['counts'],threshold=phase['threshold'],model_revision=phase['model_revision'],native_member_prefix='source-pair/'+pid+'/'+name+'/native'))
   elif name in ['conversion','threshold']:
    P=Path(phase['native_terminal']['path']).parent;need(file_record(P/'terminal.json')==phase['native_terminal']and inspect(P/'process/contained')['all_processes_closed'],'source_edit_terminal_or_group');edit=load(P/'terminal.json');need(edit['physical_roundtrip_verified']and not edit['training_certificate_transferred']and file_record(Path(phase['physical_DATA']['path']))==phase['physical_DATA'],'source_physical_transfer_not_verified');tree(files,'native-edits/'+pid+'/'+name,P);key=P.name;tree(files,'edit-controls/'+key,B/'requests'/key)
   else:raise RuntimeError('unexpected_Ns_phase:'+name)
   for rec in load(P/'process/loaded-files.json'):
    p=Path(rec['path']);actual=file_record(p);need(all(actual[k]==rec[k]for k in ['size','sha256']),'captured_runtime_changed');files['captured-runtime/'+rec['sha256']+'/'+p.name]=p
  need({p['phase']for p in phases}=={'baseline','confirmation','frozen-test'},'all_three_Ns_phases_required');proofs.append(dict(profile_id=pid,source_training_outcome='budget_exhausted',phases=phases,complete_observations=24))
 write(O/'production-audits.json',dict(cases=proofs,source_training_catalogue=file_record(dep),new_Native_calls=0));tree(files,'source-pair',S);tree(files,'source-controls',SC);tree(files,'analysis-source',A)
 for prefix,root in [('source',SC),('publication',C)]:
  bundle=O/(prefix+'-controls.bundle');subprocess.run(['git','-C',str(root),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True,timeout=180);files['control-Git/'+bundle.name]=bundle
 for p in O.glob('*.json'):files['publication/'+p.name]=p
 need(sum(p.stat().st_size for p in files.values())<=3*1024**3,'Ns48_expanded_bound');body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);need((O/'bundle/bundle.json').stat().st_size+(O/'bundle/primary.tar.xz').stat().st_size<=128*1024**2 and not errors and _source_snapshot(A,q['actor_commit'])==before,'Ns48_publication_final_bound');receipt=dict(kind='timelearner_Classic_Ns_two_capacitance_48_primary',schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_training_catalogue=file_record(dep),cases=proofs,complete_observations=48,new_Native_calls=0,new_Train=False,new_threshold_selection=False,independent_reader_pending=True,visual_QA_pending=True,source_runtime_not_reattested=True);cr=write(arc/'experiments/2026-12-01'/(q['job_id']+'.json'),receipt,arc);write(O/'terminal.json',dict(execution='completed',catalogue=cr,receipt=receipt))
except BaseException as e:
 if O.exists():write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),source_primary_retained=True,new_Native_calls=0))
 raise
finally:
 stop.set()
 if 'thread'in globals():thread.join(15)
 if al:ap.release(al['token'],note='Classic Ns pair primary publication ended.')
 pool.release(lease['token'],note='Classic Ns pair primary publication ended; no Native launched.')
