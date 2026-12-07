from pathlib import Path
import os,sys,json,time,traceback,subprocess,shutil,hashlib,gc,importlib.util
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,D,AR=map(Path,[q[k]for k in('base','actor','data_root','archive_root')]);O=B/'readbacks'/q['job_id'];assert not O.exists();O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A));os.environ['MPLBACKEND']='Agg'
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record,_write_new_encoded_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store_data2
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
from Scripts.StructTrain.TimeLearner.report_cache import collect
def req(v,r):
 if not v:raise ValueError(r)
def load(p):return json.loads(Path(p).read_bytes())
def write(n,v):return write_json_record(O/n,v,output_root=O)
def byte_record(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for block in iter(lambda:f.read(1024**2),b''):h.update(block)
 h=h.hexdigest()
 return dict(size=p.stat().st_size,sha256=h)
p=d=l=dl=None
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'recovery_worker_changed');S=B/'readbacks'/q['original_reader'];W=D/'workspaces/closed-timelearner-readers'/q['original_reader'];G=D/'cache/timelearner'/q['original_reader'];req(subprocess.check_output(['systemctl','--user','show','tl-'+q['original_reader']+'.service','-p','MainPID'],text=True).strip()=='MainPID=0','recovery_reader_still_live')
 failure=load(S/'failure.json');req('file changed during provenance capture:'in failure['reason']and '/lt/manifest.json'in failure['reason'],'recovery_original_failure_changed')
 p=Reservations.open_existing(B/'resource-reservations.sqlite3');d=Reservations.open_existing(q['data_registry']);l=p.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in [(C,'read'),(A,'read'),(AR,'read'),(S,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=512*1024**2));smoke=D/'workspaces/renderer-manifest-gate'/q['job_id'];dl=d.reserve(q['job_id'],[dict(path=str(v),access=a)for v,a in [(W,'read'),(G,'read'),(smoke,'write'),(D/'archive','write')]],ttl_seconds=1200,demands=dict(disk_bytes=128*1024**2))
 req(shutil.disk_usage(B).free>=32*1024**3 and shutil.disk_usage(D).free>=32*1024**3,'recovery_disk_floor');before=_source_snapshot(A,q['actor_commit']);cat=load(resolve(q['catalogue'],AR,data_root=D));bundle=load(W/'packet/bundle.json');restored=W/'restored';verified=0
 for name,expected in bundle['members'].items():
  actual=file_record(restored/name);req(actual['size']==expected['bytes']and actual['sha256']==expected['sha256'],'recovery_restored_primary_changed:'+name);verified+=1
 req(verified==cat['members'],'recovery_all255_primary_required');write('strict-full-primary-readback.json',dict(members=verified,all_original_primary_members_strictly_rehashed=True,original_paths_required=False))
 controls=[]
 for job,head in cat['control_commits'].items():
  V=W/('verify-'+job);req(subprocess.check_output(['git','-C',str(V),'rev-parse','FETCH_HEAD'],text=True).strip()==head,'recovery_original_control_commit_changed');controls.append(dict(job=job,commit=head))
 closure=load(restored/'producer/source-closure.json');req(len(closure['groups'])==5 and all(v['state']['all_processes_closed']for v in closure['groups']),'recovery_source_host_closure_witness')
 negative=load(S/'negative-bindings.json');req(len(negative['controls'])==2 and all(v['rejected']for v in negative['controls']),'recovery_original_negative_controls')
 metrics={}
 for case in cat['cases']:
  N=restored/case['primary_prefix'];job=load(N/'job.json');model=job['source_model_data'];audit=audit_execution('physical-model-evaluate',N,job,(model,));spec,obs=load_physical_model_data_evaluation(N/'evaluation.json');timing=summarize_trial_timing(spec,obs,audit['metrics']);req(audit['frozen_model_verified']and len(audit['metrics']['trials'])==8 and audit['metrics']['pooled_counts']==case['counts']and timing==case['timing'],'recovery_actual24_metrics_changed');metrics[case['id']]=dict(counts=audit['metrics']['pooled_counts'],timing=timing,model_revision=model['model_revision'],threshold=case['threshold']);write(case['id']+'-audit.json',audit);del job,model,audit,spec,obs;gc.collect();p.heartbeat(l['token'],ttl_seconds=1200);d.heartbeat(dl['token'],ttl_seconds=1200)
 # Only this newly generated failed-reader cache is copied. Immutable primary
 # members above retain the unmodified strict provenance API.
 files=[x for x in G.rglob('*')if x.is_file()];req(sum(x.stat().st_size for x in files)<=256*1024**2 and not any(x.is_symlink()for x in files),'recovery_owned_derived_cache_byte_bound');local=O/'cache-validation';local.mkdir();copied={}
 for source in files:
  name=source.relative_to(G).as_posix();r1=byte_record(source);target=local/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target);r2=byte_record(source);dest=file_record(target);req(r1==r2 and dest['size']==r1['size']and dest['sha256']==r1['sha256'],'recovery_derived_copy_changed');copied[name]=dict(path=str(source),size=r1['size'],sha256=r1['sha256'])
 for folder in ('soma','lt'):
  manifest=load(local/folder/'manifest.json');req(len(manifest['figures'])==24,'recovery_48_figure_sets_required')
  for figure in manifest['figures']:
   for row in figure['files']:
    actual=file_record(local/folder/row['name']);req(actual['size']==row['bytes']and actual['sha256']==row['sha256'],'recovery_original_figure_bytes_changed')
 link_closure=collect(local,list(copied),['soma/index.html','lt/index.html']);write('cache-source-byte-records.json',dict(root=str(G),files=copied,local_byte_equal_validation_root=str(local),local_HTML_link_closure=link_closure,original_cache_files_modified=False))
 # Exercise the actual fixed renderer from the declared Git source on the same
 # CIFS volume, followed immediately by the production strict cache collector.
 raw=(C/'plot_algorithm_trials.py').read_bytes();req(hashlib.sha256(raw).hexdigest()==q['renderer_sha256'],'recovery_fixed_renderer_changed');name='Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials';spec=importlib.util.spec_from_file_location(name,C/'plot_algorithm_trials.py');mod=importlib.util.module_from_spec(spec);sys.modules[name]=mod;spec.loader.exec_module(mod)
 smoke.mkdir(parents=True);os.environ['MPLCONFIGDIR']=str(smoke/'mplconfig');s=load(G/'inputs/sources.json');selected=next(x for x in s['trials']if x['id']=='frozen-test-0');relative=Path(selected['observation']['path']);target=smoke/relative;target.parent.mkdir(parents=True);_write_new_encoded_json_record(target,(G/'inputs'/relative).read_bytes(),output_root=smoke);write_json_record(smoke/'sources.json',dict(s,trials=[selected]),output_root=smoke);source_before=file_record(target)
 for folder,channel,thresholds in [('soma','soma',None),('lt','lt_potential',{'classic-ns-fast3-frozen-test':0.02342413248481376})]:
  result=mod.render(smoke/'sources.json',smoke/folder,matplotlib_libs=q['matplotlib_libs'],channel_source=channel,decision_thresholds=thresholds);req(len(result['figures'])==1 and result['classification_recomputed']is False,'recovery_fixed_renderer_scope');collect(smoke,['sources.json',relative.as_posix(),folder+'/manifest.json',folder+'/index.html'],[folder+'/index.html']);req(file_record(target)==source_before,'recovery_fixed_renderer_source_changed')
 req(_source_snapshot(A,q['actor_commit'])==before,'recovery_actor_changed')
 result=dict(kind='timelearner_ClassicNsFast3_independent_diagnostic24_recovered_cache_receipt',schema_version=1,execution='completed',source_catalogue=q['catalogue'],primary_members_strictly_rehashed=verified,expanded_bytes=cat['expanded_bytes'],control_Git=controls,metrics=metrics,figure_sets=48,cache=str(G),cache_byte_inventory=file_record(O/'cache-source-byte-records.json'),all24_observations_recomputed=True,original_host_five_group_closure_witness_checked=True,original_host_live_inspect_attempted=False,negative_controls=negative,all_original_report_HTML_links_checked_in_byte_equal_local_copy=True,original_failed_reader=file_record(S/'failure.json'),original_failure_value=failure,preserved_previous_CIFS_copy_refusal=load(B/'readbacks/Worker4-final-ClassicNs-Fast3-direct-DATA4-independent24-gallery48-receipt-20261205-r3/failure.json'),preserved_previous_recovery_failure=load(B/'readbacks/Worker4-final-ClassicNs-Fast3-direct-DATA4-independent24-gallery48-receipt-20261205-r2/failure.json'),figures_rerendered_for_receipt=False,renderer_repair_Git=q['renderer_Git'],fixed_renderer_actual_CIFS_Soma_and_LT_collect_passed=True,source_Train_execution='timeout',source_Train_runtime_provenance='incomplete_loaded_files',training_outcome='budget_exhausted',full_final_training_history_audit_complete=False,training_certificate_created=False,selected_visual_QA_pending=True,independent_holdout=False,new_Train=False,new_Native_calls=0,scientific_verdict=None)
 write('receipt.json',result);rr=store_data2(O/'receipt.json',D);resolve(rr,data_root=D);write('terminal.json',dict(execution='completed',validity='independent24_and_existing48_figures_recovered_without_Native_or_gallery_repeat',receipt=rr,fixed_renderer_actual_CIFS_check_passed=True,new_Native_calls=0,new_Train=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
finally:
 if dl:d.release(dl['token'],note='Existing primary/gallery recovery and actual fixed-renderer CIFS gate ended.')
 if l:p.release(l['token'],note='No Native/Train or repeated gallery; original refusal retained.')
