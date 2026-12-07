from pathlib import Path
import collections,datetime,gc,hashlib,json,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();source=Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks');assert shutil.disk_usage(B).free>=32*1024**3
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(source,'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=128*1024**2));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);stop=threading.Event();errors=[]
def watch():
 while not stop.wait(10):
  try:assert shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=128*1024**2;pool.heartbeat(lease['token'],ttl_seconds=600)
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 results=[]
 for name in q['source_jobs']:
  p=source/name/'train/native/train_stopped_summary.json';record=file_record(p);s=load(p);assert s['sha256']==canonical_model_sha256({k:v for k,v in s.items()if k!='sha256'});h=s['historical_summary'];ledger=h['recovery_ledger'];assert ledger['sha256']==canonical_model_sha256({k:v for k,v in ledger.items()if k!='sha256'})and ledger['producer_log_intact'];deliveries=ledger['deliveries'];events={v['event']['transition']['trial_id']:v['event']for v in deliveries};assert len(events)==len(deliveries);rejections=h['rejections'];rows=[]
  for r in rejections:
   e=events.get(r['trial_id']);rows.append(dict(trial_id=r['trial_id'],reason=r['reason'],recorded_candidate_window_recovery=e is not None,event=e,parameters_at_rejection=(e['transition']['full_parameters']if e else None),parameters_scope=('current full candidate in RejectCandidateWindow before recovery, not a later accepted optimum'if e else 'not supplied by recovery ledger; terminal parameters reported separately')))
  valid=h['candidates'];per=[]
  for i in range(3):
   ev=[v['event']['transition']for v in deliveries if v['event']['transition']['candidate_input_index']==i];per.append(dict(input_index=i,accepted_scalar_candidates=sum(x['input_index']==i for x in valid),rejected_candidate_window_events=len(ev),rejected_validities=dict(collections.Counter(x['validity']for x in ev)),rejected_active_lengths=sorted({x['full_parameters'][i]['length']for x in ev}),rejected_active_Ns=sorted({x['full_parameters'][i]['synapses']for x in ev}),rejected_anchor_probe_events=sum(x['phase']=='anchor'for x in ev),rejected_input_probe_events=sum(x['phase']=='input'for x in ev)))
  result=dict(source_job=name,source_summary=record,outcome=s['outcome'],reason=s['reason'],actual_parameters=s['parameters'],terminal_event=s['terminal_event'],rejections=rows,per_input=per,complete_rejection_list=True,recovery_ledger_digest_and_producer_log_verified=True,independent_delivery_completeness_verified=ledger['independent_delivery_completeness_verified'],accepted_scalar_candidates_are_not_all_proposed_geometries=True,unattributed_final_rejections_not_inferred=True,new_model_calls=0,scientific_verdict=None);assert file_record(p)==record;write(O/(name+'.json'),result);results.append(result);del s,h,ledger;gc.collect()
 assert not errors and _source_snapshot(A,q['actor_commit'])==before;write(O/'result.json',dict(kind='timelearner_measured_Ns_rejected_candidate_inventory',schema_version=1,cases=results,complete_case_set=q['source_jobs'],source_unchanged=True,new_model_calls=0,summary_digest_verified=True,original_classifications_unchanged=True,scope='complete recorded rejections and typed recovery events; not waveform causal attribution or fresh all-input verification',scientific_verdict=None));write(O/'terminal.json',dict(execution='completed',cases=6,result=file_record(O/'result.json'),new_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),source_retained=True,new_model_calls=0));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Closed measured search residual inventory; source observations and original verdicts unchanged.')
