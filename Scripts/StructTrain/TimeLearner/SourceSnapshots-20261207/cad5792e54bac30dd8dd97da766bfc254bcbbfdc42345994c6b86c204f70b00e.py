from pathlib import Path
import os,sys,json,hashlib,datetime,shutil,subprocess,time,threading,traceback,html,gc
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,S,R,arc,data=map(Path,[q[k]for k in ['base','actor','source_followup','source_recognition','archive','data']]);O=B/'readbacks'/q['job_id'];P=O/'report';cache=data/'cache/timelearner'/q['job_id'];sys.path.insert(0,str(A));sys.path.insert(0,q['plotting_site']);os.environ.update(NMSDK_STRUCTTRAIN_ARCHIVE_ROOT=str(arc),MPLCONFIGDIR=str(O/'mpl-config'),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution,audit_run_manifest
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing,timing_html
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.lt_decision_reports import render_lt_decisions
from Scripts.StructTrain.TimeLearner.report_cache import publish as publish_cache
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime
def load(p):return json.loads(Path(p).read_bytes())
def require(v,why):
 if not v:raise RuntimeError(why)
def write(p,v,root=None):return write_json_record(p,v,output_root=O if root is None else root)['file']
def tree(files,prefix,root):
 root=Path(root).resolve(strict=True)
 for directory,dirs,names in os.walk(root,followlinks=False):
  dirs[:]=sorted(d for d in dirs if d!='.git');require(not any((Path(directory)/d).is_symlink()for d in dirs),'publication_source_directory_alias')
  for name in sorted(names):
   if name=='.git':continue
   p=Path(directory)/name
   if p.is_symlink():require(p.parent.name=='EventsLog'and p.name in ['NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR','NeuroModeler.FATAL']and p.resolve(strict=True).parent==p.parent,'unexpected_source_alias')
   files[prefix+'/'+p.relative_to(root).as_posix()]=p
require(file_record(C/'publication-worker.py')['sha256']==q['publication_worker_sha256']and not O.exists()and not cache.exists(),'fresh_publication_required');require(hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256']and load(data/'data.root.json')['storage_id']==q['data_storage_id'],'publication_storage_identity');before=_source_snapshot(A,q['actor_commit']);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');begun=time.monotonic()
while pool.inspect()['reserved']['slots']:
 require(time.monotonic()-begun<q['maximum_wait_seconds']and not(C/'cancel.request').exists(),'publication_slot_wait');time.sleep(5)
require(B.stat().st_dev==arc.stat().st_dev and shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_local_new_bytes']and shutil.disk_usage(data).free>=32*1024**3+q['maximum_cache_bytes'],'publication_disk_admission');require(load(S/'terminal.json')['execution']=='completed'and inspect(S/'frozen-test/process/contained')['all_processes_closed'],'new_Test_not_closed');resources=coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(S,'read'),(R,'read'),(Path(q['bootstrap_actor']),'read'),(Path(q['source_controls']),'read'),(Path(q['source_followup_controls']),'read'),(arc,'write'),(O,'write')]]);lease=pool.reserve(q['job_id'],resources,ttl_seconds=1200,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=q['maximum_local_new_bytes']));vl=None;O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));stop=threading.Event();errors=[];started=time.monotonic();lock=threading.Lock()
def guard():
 require(not errors,'publication_watchdog_failed:'+repr(errors));require(time.monotonic()-started<18000 and not(C/'cancel.request').exists(),'publication_wall_or_cancel');require(shutil.disk_usage(B).free>=q['minimum_free_bytes']and _allocated_output_bytes(O)<=q['maximum_local_new_bytes']-q['maximum_archive_new_bytes'],'publication_local_bound');require(shutil.disk_usage(data).free>=32*1024**3 and(not cache.exists()or _allocated_output_bytes(cache)<=q['maximum_cache_bytes']),'publication_cache_bound')
 with lock:
  pool.heartbeat(lease['token'],ttl_seconds=1200)
  if vl:volume.heartbeat(vl['token'],ttl_seconds=1200)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(dict(reason=repr(e),traceback=traceback.format_exc()));import _thread;_thread.interrupt_main();return
t=threading.Thread(target=watch,daemon=True);t.start()
try:
 dependency=arc/q['source_Train_catalogue']['relative_path'];dr=file_record(dependency);require(dr['sha256']==q['source_Train_catalogue']['sha256'],'Train_catalogue_changed');dc=load(dependency);resolve(dc['bundle'],arc);resolve(dc['primary'],arc);source_case=next(c for c in dc['cases']if c['profile_id']=='tau_h0_cquarter');require(source_case['training_outcome']=='budget_exhausted'and source_case['completed_boundary']is False and dc['full_native_Train_audit_passed'],'original_Train_status_changed');write(O/'Train-source-dependency.json',dict(catalogue=dr,receipt=dc,full_Train_not_recompressed=True,source_training_outcome='budget_exhausted',completed_boundary=False));phases=[('baseline',R/'tau_h0_cquarter/baseline','baseline'),('recorded-confirmation',R/'tau_h0_cquarter/confirmation','recorded-confirmation'),('frozen-test',S/'frozen-test','source-followup/frozen-test')];cases=[];timings={}
 for phase,root,prefix in phases:
  require(inspect(root/'process/contained')['all_processes_closed'],'source_group_live:'+phase);N=root/'native';job=load(N/'job.json');model=job['source_model_data'];audit=audit_execution('physical-model-evaluate',N,job,(model,));require(audit['frozen_model_verified']and len(audit['metrics']['trials'])==8 and audit['metrics']['validity']=='valid','complete_primary_required');effective=audit_physical_model_data(model,frozen=True);nodes=model['neuron']['graph']['identity']['model']['nodes'];ltmem=[n['path']for n in nodes if'LTMembrane'in n['path'].split('.')];require(not ltmem and all(trial['reset_policy']=='reset_per_trial'for trial in job['trials']),'declared_no_LT_reset_scope_changed');require(model['source_boundary']==source_case['physical_DATA']['source_boundary'],'actual_Train_model_boundary_changed');spec,observations=load_physical_model_data_evaluation(N/'evaluation.json');timing=summarize_trial_timing(spec,observations,audit['metrics']);timings[phase]=timing;write(O/(phase+'-production-audit.json'),audit);write(O/(phase+'-timing.json'),timing)
  if phase=='frozen-test':
   manifest_proof=audit_run_manifest(root/'run-manifest.json');require(manifest_proof['run_evidence_consistent']and load(root/'run-manifest.json')['execution']=='completed','valid_new_Test_manifest_required');write(O/'new-Test-manifest-audit.json',manifest_proof)
  cases.append(dict(phase=phase,counts=audit['metrics']['pooled_counts'],threshold=effective['effective_threshold'],model_revision=model['model_revision'],primary_prefix=prefix+'/native',native_directory=str(N),original_execution_role='recorded_primary_after_observer_error'if phase=='recorded-confirmation'else'completed_owned_native_process',observations=8,additional_LTMembrane_paths=ltmem));del job,model,audit,spec,observations;gc.collect();guard()
 require(cases[1]['threshold']==cases[2]['threshold']==.018309197125642718 and cases[1]['model_revision']==cases[2]['model_revision']=='a11da524b3c6284392c8c4094420ba6827210c2866b8f831938551b20ce18b1c','fixed_model_or_threshold_changed');write(O/'cases.json',dict(cases=cases,new_Train=False,new_threshold_selection=False,Same_Matrix=True,independent_holdout=False,original_confirmation_error_retained=True));files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py','producer/publication-worker.py':C/'publication-worker.py','producer/actor.pack':C/'actor.pack'}
 for prefix,root in [('source-followup',S),('baseline',phases[0][1]),('recorded-confirmation',phases[1][1]),('followup-controls',q['source_followup_controls']),('source-recognition-controls',q['source_controls']),('render-source',A),('run-analysis-source',q['bootstrap_actor'])]:tree(files,prefix,root)
 source_proposal=R/'tau_h0_cquarter/threshold-proposal.json';files['calibration/threshold-proposal.json']=source_proposal
 for prefix,root in [('followup',Path(q['source_followup_controls'])),('publication',C)]:
  bundle=O/(prefix+'-controls.bundle');subprocess.run(['git','-C',str(root),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True,timeout=180);files['control-Git/'+bundle.name]=bundle
 for phase,root,_ in phases:
  p=root/'process/loaded-files.json'
  if p.is_file():
   for rec in load(p):
    actual=file_record(Path(rec['path']));require(all(actual[k]==rec[k]for k in ['size','sha256']),'loaded_file_bytes_changed');files['retained-loaded-files/'+rec['sha256']+'/'+Path(rec['path']).name]=Path(rec['path'])
 for p in O.glob('*.json'):files['audits/'+p.name]=p
 require(sum(p.stat().st_size for p in files.values())<=4*1024**3,'primary_expanded_bound');body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);require((O/'bundle/bundle.json').stat().st_size+(O/'bundle/primary.tar.xz').stat().st_size<=q['maximum_archive_new_bytes'],'archive_new_byte_bound');receipt=dict(kind='timelearner_Classic_Rs_TauCquarter_actual24_primary',schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_Train_catalogue=q['source_Train_catalogue'],source_training_outcome='budget_exhausted',training_completed=False,cases=cases,original_confirmation_process_error_retained=True,new_Test_completed_owned_process=True,source_baseline_and_original_confirmation_retained=True,new_model_calls=0,new_Train=False,new_threshold_selection=False,Same_Matrix=True,independent_holdout=False,working_algorithm_criterion_met=cases[2]['counts']['TP']>=1 and cases[2]['counts']['TN']>=2,all_Tests_are_not_training_certificates=True,independent_restore_pending=True,scientific_verdict=None);cat=write(arc/'experiments/2026-12-01'/(q['job_id']+'.json'),receipt,arc);write(O/'primary-terminal.json',dict(execution='completed',catalogue=cat,receipt=receipt,visual_QA_complete=False));guard()
 # Figure generation cannot invalidate or delete the already closed primary.
 vl=volume.reserve(q['job_id']+'-cache',[dict(path=str(cache),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_cache_bytes']));require(Path(q['plotting_site']).is_dir(),'declared_plotting_site_missing');write(O/'plotting-runtime.json',plotting_runtime());P.mkdir();plans=[]
 for phase,root,prefix in phases:plans.append(dict(id=phase,scale_group='tau-quarter-'+('high-threshold'if phase=='baseline'else'fixed-threshold'),title_mode='pattern',context_title='Classic · Rs · C=0,25 нФ · '+('высокий порог'if phase=='baseline'else'записанное подтверждение'if phase=='recorded-confirmation'else'фиксированная проверка'),native_directory=str((root/'native').resolve(strict=True)),bundle=file_record(O/'bundle/bundle.json'),primary=receipt['primary'],primary_member_prefix=prefix+'/native',source_catalog=dict(relative_path=Path(cat['path']).relative_to(arc).as_posix(),bytes=cat['size'],sha256=cat['sha256'])))
 write(O/'gallery-plan.json',dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=plans));prepared=prepare(O/'gallery-plan.json',P/'prepared');require(prepared['observations']==24,'all24_primary_observations_required');rendered=render(P/'prepared/sources.json',P/'figures');require(len(rendered['figures'])==24,'all24_Soma_figures_required');sections=[]
 for phase,root,prefix in phases:
  spec,observations=load_physical_model_data_evaluation(root/'native/evaluation.json');threshold=next(v['threshold']for v in cases if v['phase']==phase);dest=P/phase;dest.mkdir();lt=render_lt_decisions(spec,observations,threshold,dest,include_native_tiles=False,context_label='Classic Rs C=0.25nF '+phase+'; actual LT signal; Same-Matrix');require(lt['all_declared_trials_rendered']and lt['all_observations_complete']and not lt['native_observations_changed'],'all24_LT_observations_required');write(P/(phase+'-LT.json'),lt,P);views=[]
  for trial in lt['trials']:
   for view in trial['views']:
    png=next(n for n in view['files']if n.endswith('.png'));link=phase+'/'+trial['folder']+'/'+png;views.append('<figure><div class="canvas"><img loading="lazy" src="'+html.escape(link,quote=True)+'"></div><figcaption>'+html.escape(trial['sample_id']+' · '+view['view'])+'</figcaption></figure>')
  sections.append('<section><h2>'+html.escape(phase+' '+str(next(v['counts']for v in cases if v['phase']==phase)))+'</h2>'+timing_html(timings[phase])+''.join(views)+'</section>');del spec,observations,lt;gc.collect();guard()
 (P/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><title>Classic Rs C=0.25nF</title><style>body{margin:24px;font:16px system-ui}.canvas{overflow-x:auto}img{max-width:none}section{border-top:1px solid #ccd}</style><h1>Classic Rs: реакции всех восьми паттернов</h1><p>24 полных наблюдения: высокий порог, записанное подтверждение и отдельный Test при прежнем пороге. Предыдущее завершение процесса ограничителем объёма сохранено как ошибка. Same-Matrix не является независимой выборкой. Показаны фактический сигнал LT, порог, входные импульсы и выходные события. Масштаб сохранён; широкие виды прокручиваются.</p><a href="figures/index.html">Потенциалы участков сомы и все входные импульсы</a>'+''.join(sections)+'</html>',encoding='utf8');write(P/'summary.json',dict(cases=cases,primary_catalogue=cat,observations=24,new_model_calls=0,visual_QA_complete=False),P);entries=[p.relative_to(P).as_posix()for p in P.rglob('*')if p.is_file()];cache_record=publish_cache(P,cache,data,entries=entries,indexes=['index.html','figures/index.html'],maximum_bytes=q['maximum_cache_bytes']);require(_source_snapshot(A,q['actor_commit'])==before,'report_actor_changed');guard();write(O/'terminal.json',dict(execution='completed',catalogue=cat,receipt=receipt,cache=cache_record,shared_viewer=str(cache/'index.html'),Soma_observations=24,LT_observations=24,new_Native_calls=0,visual_QA_complete=False,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0,primary_already_published=(O/'primary-terminal.json').is_file(),source_data_retained=True));raise
finally:
 stop.set();t.join(15)
 if vl:volume.release(vl['token'],note='Derived 24-observation gallery operation ended; primary and failure status retained.')
 pool.release(lease['token'],note='Primary publication and derived report operation ended. No simulator executed; source errors and all primary retained.')
