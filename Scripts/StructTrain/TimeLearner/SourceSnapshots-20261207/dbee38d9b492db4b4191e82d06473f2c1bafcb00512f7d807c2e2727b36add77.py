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
from Scripts.StructTrain.TimeLearner.frozen_fourth_reset_control import analyze_pair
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
need(file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists(),'fresh_pair_publication_required');need(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'],'archive_marker_changed');before=_source_snapshot(A,q['actor_commit']);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');start=time.monotonic()
while pool.inspect()['reserved']['slots']:
 need(time.monotonic()-start<7200 and not(C/'cancel.request').exists(),'pair_publication_real_slot_wait');time.sleep(5)
need(shutil.disk_usage(B).free>=32*1024**3+256*1024**2 and shutil.disk_usage(arc).free>=8*1024**3+64*1024**2,'pair_publication_disk_admission');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(C,'read'),(A,'read'),(S,'read'),(SC,'read'),(O,'write'),(arc,'read')]]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=256*1024**2));ap=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3');al=None;stop=threading.Event();errors=[]
try:
 al=ap.reserve(q['job_id']+'-archive',[dict(path=str(arc),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=64*1024**2));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 def watch():
  while not stop.wait(10):
   try:
    need(_allocated_output_bytes(O)<=256*1024**2 and shutil.disk_usage(B).free>=32*1024**3 and shutil.disk_usage(arc).free>=8*1024**3 and not(C/'cancel.request').exists(),'pair_publication_bound');pool.heartbeat(lease['token'],ttl_seconds=1200);ap.heartbeat(al['token'],ttl_seconds=1200)
   except BaseException as e:errors.append(repr(e));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();source=load(S/'terminal.json');need(source['execution']=='completed'and source['original_training_outcome']=='unknown_after_external_timeout'and subprocess.check_output(['git','-C',str(SC),'rev-parse','HEAD'],text=True).strip()==q['source_control_commit'],'source_pair_completion_or_control_changed');dep=arc/q['source_model_catalogue']['relative_path'];need(file_record(dep)['sha256']==q['source_model_catalogue']['sha256'],'source_dependency_changed');d=load(dep);resolve(d['bundle'],arc);resolve(d['primary'],arc);proofs=[];files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
 for order in ['target_first','foil_first']:
  P=S/order/'run';need(inspect(P/'process/contained')['all_processes_closed'],'source_pair_group_live');audit=audit_run_manifest(P/'run-manifest.json');m=load(P/'run-manifest.json');need(audit['run_evidence_consistent']and m['execution']=='completed'and m['validity']=='valid'and m['analysis']['frozen_model_verified']and len(m['analysis']['metrics']['trials'])==2,'source_pair_full_observations_required');proofs.append(dict(order=order,audit=audit,manifest=file_record(P/'run-manifest.json'),counts=m['analysis']['metrics']['pooled_counts']))
  for rec in load(P/'process/loaded-files.json'):
   p=Path(rec['path']);actual=file_record(p);need(all(actual[k]==rec[k]for k in ['size','sha256']),'captured_runtime_changed');files['captured-runtime/'+rec['sha256']+'/'+p.name]=p
 report=analyze_pair(S/'target_first/run/native',S/'foil_first/run/native');need(report==load(S/'causal-analysis.json'),'source_causal_analysis_changed');write(O/'production-audits.json',dict(cases=proofs,causal_analysis=report,original_training_outcome='unknown_after_external_timeout',source_model_catalogue=file_record(dep),new_Native_calls=0));tree(files,'source-pair',S);tree(files,'source-controls',SC);tree(files,'analysis-source',A)
 for prefix,root in [('source',SC),('publication',C)]:
  bundle=O/(prefix+'-controls.bundle');subprocess.run(['git','-C',str(root),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True,timeout=180);files['control-Git/'+bundle.name]=bundle
 for p in O.glob('*.json'):files['publication/'+p.name]=p
 need(sum(p.stat().st_size for p in files.values())<=2*1024**3,'pair_expanded_bound');body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);need((O/'bundle/bundle.json').stat().st_size+(O/'bundle/primary.tar.xz').stat().st_size<=64*1024**2 and not errors and _source_snapshot(A,q['actor_commit'])==before,'pair_publication_final_bound');receipt=dict(kind='timelearner_frozen_Branch_original_delayed_fourth_pair_primary',schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],model_revision=source['model_revision'],threshold=source['threshold'],original_training_outcome='unknown_after_external_timeout',source_model_catalogue=file_record(dep),cases=proofs,complete_observations=4,source_native_prefixes={order:'source-pair/'+order+'/run/native'for order in ['target_first','foil_first']},new_Native_calls=0,new_Train=False,new_threshold_selection=False,visual_QA_pending=True,source_runtime_not_reattested=True);cr=write(arc/'experiments/2026-12-01'/(q['job_id']+'.json'),receipt,arc);write(O/'terminal.json',dict(execution='completed',catalogue=cr,receipt=receipt))
except BaseException as e:
 if O.exists():write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),source_primary_retained=True,new_Native_calls=0))
 raise
finally:
 stop.set()
 if 'thread'in globals():thread.join(15)
 if al:ap.release(al['token'],note='Branch pair primary publication ended.')
 pool.release(lease['token'],note='Branch pair primary publication ended; no Native launched.')
