from pathlib import Path
import datetime,gc,hashlib,json,os,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A));arc=Path(q['archive']);os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES,create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write(chr(10))
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists()
assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256']
assert shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_output_bytes']
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(arc,'read'),(O,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=q['maximum_output_bytes']));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);started=time.monotonic();stop=threading.Event();errors=[];lock=threading.Lock()
def guard():
 if errors:raise RuntimeError('reader_watchdog_previously_failed:'+repr(errors))
 if time.monotonic()-started>18000:raise RuntimeError('reader_wall_budget')
 if(C/'cancel.request').exists():raise RuntimeError('reader_cancel_requested')
 if shutil.disk_usage(B).free<q['minimum_free_bytes']:raise RuntimeError('reader_disk_floor')
 if _allocated_output_bytes(O)>q['maximum_output_bytes']:raise RuntimeError('reader_output_budget')
 with lock:pool.heartbeat(lease['token'],ttl_seconds=900)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:
   errors.append(dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc()));write(O/'watchdog-failure.json',errors[-1]);import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 restorations={};catalogues={}
 for role,item in q['catalogues'].items():
  p=arc/item['relative'];record=file_record(p);assert record['sha256']==item['sha256'];cat=load(p);catalogues[role]=dict(record=record,receipt=cat);packet=O/('packet-'+role);packet.mkdir();shutil.copyfile(resolve(cat['bundle'],arc),packet/'bundle.json');write(packet/'primary.tar.xz.archive.json',cat['primary']);proof=restore_native_bundle(packet/'bundle.json',O/('restored-'+role),compatibility=RETAIN_ALIASES);assert proof['archive_members_verified']==cat['members'];restorations[role]=proof;write(O/('restoration-'+role+'.json'),proof);guard()
 reports=[];observations=0;Git_sets=0
 for role in ['baseline','candidate']:
  R=O/('restored-'+role);bindings=load(R/'control-Git-bindings.json');assert len(bindings)==3;G=O/('verified-controls-'+role);G.mkdir()
  def git(*args):return subprocess.check_output(['git','-C',str(G),*args],stderr=subprocess.STDOUT,timeout=90)
  git('init','-q')
  for index,original_index in enumerate([1,4,7]):
   packet=R/'control-Git'/('control-'+str(index)+'.bundle');git('bundle','verify',str(packet));git('fetch','--no-recurse-submodules','--quiet',str(packet),'HEAD');head=git('rev-parse','FETCH_HEAD').decode().strip();assert head==bindings[index]['commit'];git('update-ref','refs/heads/verified-'+str(index),head);tracked=git('ls-tree','-r','--name-only',head).decode().splitlines();assert len(tracked)==bindings[index]['tracked_bytes_verified']
   for name in tracked:assert (R/('source-'+str(original_index))/name).read_bytes()==git('show',head+':'+name)
   Git_sets+=1
  model=None;cases=[];native_roots=[];all_obs=[]
  for phase,index in [('preserve_neuron_dynamics',2),('reset_per_trial',5)]:
   N=R/('source-'+str(index))/'native';native_roots.append(N);job=load(N/'job.json');source_model=job['source_model_data'];audit=audit_execution('physical-model-evaluate',N,job,(source_model,));assert audit['frozen_model_verified'];metrics=audit['metrics'];assert metrics['validity']=='valid'and [metrics['pooled_counts'][k]for k in ['TP','FP','FN','TN']]==[1,1,0,6]and len(metrics['trials'])==8
   if model is None:model=source_model
   else:assert model==source_model
   from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
   spec,obs=load_physical_model_data_evaluation(N/'evaluation.json');assert len(obs)==8;all_obs.append(obs);target=[o for o in obs if o['label']=='target'];assert len(target)==1;target=target[0];last=target['stimulus_times'][-1];cases.append(dict(policy=phase,counts=metrics['pooled_counts'],last_input=last,spike_times=target['spike_times'],spike_offsets_seconds=[s-last for s in target['spike_times']],spikes_before_last_input=[s for s in target['spike_times']if s<last-1e-12]));write(O/(role+'-'+phase+'-audit.json'),audit);observations+=8
   for rec in load(N.parent/'process/loaded-files.json'):
    actual=file_record(R/'actual-loaded-files'/rec['sha256']/Path(rec['path']).name);assert actual['size']==rec['size']and actual['sha256']==rec['sha256']
   del audit,job,source_model,spec;gc.collect();guard()
  with trial_response_comparison(model,physical_data=True)as compare:first=compare(load(native_roots[0]/'trial-0.json'),load(native_roots[1]/'trial-0.json'))
  assert first['response_preserved']and cases[0]['spikes_before_last_input']and not cases[1]['spikes_before_last_input']
  for left,right in zip(*all_obs):assert left['sample_id']==right['sample_id']and len(left['stimulus_times'])==len(right['stimulus_times'])and all(abs(a-b)<=1e-12 for a,b in zip(left['stimulus_times'],right['stimulus_times']))
  reports.append(dict(case=role,source_analysis=file_record(R/'source-6/report.json'),recomputed_target_timing=cases,first_trial_response_preserved=first['response_preserved'],all_actual_input_timestamps_match=True,frozen_model_unchanged=True,early_additional_target_spike_absent_with_reset=True));del model,all_obs;gc.collect();guard()
 assert observations==32 and Git_sets==6 and _source_snapshot(A,q['actor_commit'])==before
 for item in catalogues.values():assert file_record(Path(item['record']['path']))==item['record']
 report=dict(kind='timelearner_Classic_Rs_short_matched_reset_two_model_independent_reader',schema_version=1,source_catalogues=catalogues,restorations=restorations,control_Git_sets_verified=Git_sets,observations_reaudited=observations,comparisons=reports,all_actual_loaded_bytes_verified=True,original_native_ownership_reattested=False,temporal_figures_and_manual_QA_pending=True,new_native_model_calls=0,scientific_verdict=None);write(O/'report.json',report);files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
 for p in O.glob('*.json'):files['reader/'+p.name]=p
 body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);receipt=dict(kind=report['kind'],schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_catalogues={k:v['record']for k,v in catalogues.items()},archive_members_verified=sum(v['archive_members_verified']for v in restorations.values()),observations_reaudited=32,control_Git_sets_verified=6,matched_reset_conclusions_recomputed=True,temporal_figures_and_manual_QA_pending=True,new_native_model_calls=0,scientific_verdict=None);friendly=arc/'experiments/2026-11-30'/(q['job_id']+'.json');raw=(json.dumps(receipt,indent=2,allow_nan=False)+chr(10)).encode('utf8');friendly.write_bytes(raw);time.sleep(2);record=file_record(friendly);assert record['size']==len(raw)and record['sha256']==hashlib.sha256(raw).hexdigest();guard();write(O/'terminal.json',dict(execution='completed',catalogue=record,receipt=receipt,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),watchdog_errors=errors,no_Native_retry=True));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Independent closed archive/model response reader; no Native calls.')
