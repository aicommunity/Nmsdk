from pathlib import Path
import os,sys,json,time,traceback,subprocess,shutil,threading,copy,gc,hashlib
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,D,AR=map(Path,[q[k]for k in('base','actor','data_root','archive_root')]);O=B/'readbacks'/q['job_id'];W=D/'workspaces/closed-timelearner-readers'/q['job_id'];G=D/'cache/timelearner'/q['job_id']
assert not O.exists()and not W.exists()and not G.exists();O.mkdir();W.mkdir(parents=True);G.mkdir(parents=True)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A));os.environ['MPLCONFIGDIR']=str(W/'mplconfig');os.environ['MPLBACKEND']='Agg'
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,resolve,materialize,store_data2
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
from Scripts.StructTrain.TimeLearner.report_cache import collect
p=d=l=dl=thread=None;stop=threading.Event();errors=[];begun=time.monotonic()
def req(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
 req(not errors and time.monotonic()-begun<7200 and not(C/'cancel.request').exists(),'final_reader_cancel_wall')
 req(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=64*1024**2,'final_reader_local_floor_or_bound')
 req(shutil.disk_usage(D).free>=32*1024**3 and _allocated_output_bytes(W)<=4*1024**3 and _allocated_output_bytes(G)<=1024**3,'final_reader_shared_floor_or_bound')
 if l:p.heartbeat(l['token'],ttl_seconds=1200)
 if dl:d.heartbeat(dl['token'],ttl_seconds=1200)
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'final_reader_worker_changed');_data_root(D);before=_source_snapshot(A,q['actor_commit'])
 p=Reservations.open_existing(B/'resource-reservations.sqlite3');d=Reservations.open_existing(q['data_registry'])
 l=p.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in [(A,'read'),(C,'read'),(AR,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=64*1024**2))
 dl=d.reserve(q['job_id'],[dict(path=str(v),access='write')for v in(W,G,D/'archive')],ttl_seconds=1200,demands=dict(disk_bytes=6*1024**3));write('reservations.json',dict(main=l,data2=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:errors.append(repr(e));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();guard()
 cat=json.loads(resolve(q['catalogue'],AR,data_root=D).read_bytes());req(cat['kind']=='timelearner_ClassicNsFast3_final_diagnostic24_primary'and cat['original_Train_execution']=='timeout'and cat['original_Train_runtime_provenance']=='incomplete_loaded_files'and not cat['training_certificate_created'],'final_reader_source_scope_changed')
 packet=W/'packet';packet.mkdir()
 for name in ('bundle.json','primary.tar.xz'):materialize(cat['objects'][name],packet/name,AR,data_root=D);guard()
 restored=W/'restored';restoration=restore_native_bundle(packet/'bundle.json',restored,compatibility='retain-regular-glog-aliases-v1');guard()
 req(restoration['archive_members_verified']==cat['members'],'final_reader_inventory_mismatch')
 controls=[]
 for job,head in cat['control_commits'].items():
  bundle=restored/'Git-controls'/(job+'.bundle');V=W/('verify-'+job);subprocess.run(['git','init','-q',str(V)],check=True,capture_output=True,timeout=60);subprocess.run(['git','-C',str(V),'bundle','verify',str(bundle)],check=True,capture_output=True,timeout=60);subprocess.run(['git','-C',str(V),'fetch','--no-tags','--no-recurse-submodules',str(bundle),head],check=True,capture_output=True,timeout=60);req(subprocess.check_output(['git','-C',str(V),'rev-parse','FETCH_HEAD'],text=True).strip()==head,'final_reader_controls_changed');controls.append(dict(job=job,commit=head))
 closure=json.loads((restored/'producer/source-closure.json').read_bytes());req(len(closure['groups'])==5 and all(x['state']['all_processes_closed']for x in closure['groups']),'final_reader_original_host_closure_witness')
 # Resolve every external storage reference in the bound original source/SDK evidence.
 references={}
 def deps(x):
  if isinstance(x,dict):
   if x.get('kind')=='nmsdk_structtrain_external_object':
    k=x['sha256']
    if k not in references:
     path=resolve(x,AR,data_root=D);references[k]=dict(bytes=x['bytes'],sha256=k)
   else:
    for z in x.values():deps(z)
  elif isinstance(x,list):
   for z in x:deps(z)
 deps(cat['source_dependencies']);deps(q['extra_dependencies']);guard()
 plan=dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=[dict(id=x['id'],scale_group='classic-ns-fast3-'+x['id'],title_mode='pattern',native_directory=str(restored/x['primary_prefix']),bundle=file_record(packet/'bundle.json'),primary=cat['objects']['primary.tar.xz'],primary_member_prefix=x['primary_prefix'],source_catalog=dict(relative_path=q['catalogue_relative_path'],bytes=q['catalogue']['bytes'],sha256=q['catalogue']['sha256']),context_title='Независимые дендриты · число синапсов · '+{'baseline':'исходный порог','confirmation':'подтверждение порога','frozen-test':'фиксированная проверка'}[x['id']])for x in cat['cases']])
 negatives=[]
 for name,change,reason in [('wrong-bundle',lambda c:c['bundle'].update(sha256='0'*64),'closed_gallery_bundle_changed'),('wrong-prefix',lambda c:c.update(primary_member_prefix='absent-prefix'),'closed_gallery_primary_member_changed:job.json')]:
  bad=copy.deepcopy(plan);bad['cases']=bad['cases'][:1];change(bad['cases'][0]);np=O/(name+'.json');write_json_record(np,bad,output_root=O)
  try:prepare(np,W/name)
  except ValueError as e:req(str(e)==reason,'final_reader_wrong_negative_reason:'+repr(e));negatives.append(dict(control=name,reason=str(e),rejected=True))
  else:raise ValueError('final_reader_negative_accepted:'+name)
 write('negative-bindings.json',dict(controls=negatives,new_Native_calls=0))
 pp=O/'gallery-plan.json';write_json_record(pp,plan,output_root=O);prep=prepare(pp,G/'inputs');req(prep['observations']==24,'final_reader_24_required');guard();metrics={};thresholds={}
 for case in cat['cases']:
  ident=case['id'];audit=json.loads((G/'inputs/audits'/(ident+'.json')).read_bytes());counts=audit['metrics']['pooled_counts'];req(counts==case['counts'],'final_reader_metrics_changed:'+ident);req(case['model_revision']==next(x for x in prep['cases']if x['id']==ident)['model_revision'],'final_reader_model_changed')
  spec,obs=load_physical_model_data_evaluation(restored/case['primary_prefix']/'evaluation.json');timing=summarize_trial_timing(spec,obs,audit['metrics']);req(timing==case['timing'],'final_reader_timing_changed:'+ident);metrics[ident]=dict(counts=counts,timing=timing,model_revision=case['model_revision'],threshold=case['threshold']);thresholds['classic-ns-fast3-'+ident]=case['threshold'];del audit,spec,obs;gc.collect();guard()
 soma=render(G/'inputs/sources.json',G/'soma',matplotlib_libs=q['matplotlib_libs'],channel_source='soma');guard()
 lt=render(G/'inputs/sources.json',G/'lt',matplotlib_libs=q['matplotlib_libs'],channel_source='lt_potential',decision_thresholds=thresholds);guard();req(len(soma['figures'])==len(lt['figures'])==24,'final_reader_48_figure_sets_required')
 entries=[x.relative_to(G).as_posix()for x in G.rglob('*')if x.is_file()];cache=collect(G,entries,['soma/index.html','lt/index.html']);write_json_record(G/'cache.json',dict(kind='timelearner_readonly_scientific_report_cache',schema_version=1,source_catalogue=q['catalogue'],closure=cache,metrics=metrics,figure_sets=48,manual_visual_review_complete=False,new_Native_calls=0),output_root=G)
 req(_source_snapshot(A,q['actor_commit'])==before,'final_reader_actor_changed');guard()
 receipt=dict(kind='timelearner_ClassicNsFast3_independent_diagnostic24_and_gallery',schema_version=1,source_catalogue=q['catalogue'],restoration=restoration,members=cat['members'],expanded_bytes=cat['expanded_bytes'],control_Git=controls,source_dependencies_rehashed=list(references.values()),metrics=metrics,figure_sets=48,cache=str(G),cache_manifest=file_record(G/'cache.json'),all24_observations_recomputed=True,original_host_five_group_closure_witness_checked=True,original_host_live_inspect_attempted=False,source_Train_execution='timeout',source_Train_runtime_provenance='incomplete_loaded_files',training_outcome='budget_exhausted',full_final_training_history_audit_complete=False,training_certificate_created=False,selected_visual_QA_pending=True,independent_holdout=False,new_Train=False,new_Native_calls=0,scientific_verdict=None)
 write('receipt.json',receipt);ref=store_data2(O/'receipt.json',D);resolve(ref,data_root=D);write('terminal.json',dict(execution='completed',validity='independent24_complete_diagnostic_observations_and_48_figure_sets',receipt=ref,new_Native_calls=0,new_Train=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True,new_Train=False));raise
finally:
 stop.set()
 if thread:thread.join(timeout=12)
 if dl:d.release(dl['token'],note='Independent diagnostic24 primary and gallery ended.')
 if l:p.release(l['token'],note='No new Native/Train; original stopped-source status preserved.')
