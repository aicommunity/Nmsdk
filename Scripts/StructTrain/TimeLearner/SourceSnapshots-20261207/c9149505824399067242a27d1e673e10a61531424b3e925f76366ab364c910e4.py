from tl_remote_api_20261130 import *
j='Matched-Ns-six-algorithm-residuals-analysis4-20261130';D=T/(j+'-controls');D.mkdir();w=r'''from pathlib import Path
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
  p=source/name/'train/native/train_stopped_summary.json';record=file_record(p);s=load(p);assert s['sha256']==canonical_model_sha256({k:v for k,v in s.items()if k!='sha256'});h=s['historical_summary'];search=h['runtime_plan']['search'];assert search['normalization']=='N0'and search['capacitance_search']is None and search['n0_candidate_repeats']==1;points=h['candidates'];assert type(points)is list and all(type(x)is dict for x in points);per=[]
  for i in range(3):
   rows=[x for x in points if x['input_index']==i];ready=[x for x in rows if x['within_timing']];families={};pairs=[]
   for x in ready:
    full=[dict(v)for v in x['full_parameters']];full[i]['synapses']=0;key=json.dumps(full,sort_keys=True);fam=families.setdefault(key,dict(geometry=full,counts={}));fam['counts'].setdefault(x['parameters']['synapses'],[]).append(x)
   tol=search['tolerances']['amplitude_absolute'];assert search['tolerances']['amplitude_relative']==0
   for f in families.values():
    for n,left in sorted(f['counts'].items()):
     right=f['counts'].get(n+1)
     if not right:continue
     lo=[x['amplitude_residual']for x in left];hi=[x['amplitude_residual']for x in right]
     if(max(lo)<-tol and min(hi)>tol)or(min(lo)>tol and max(hi)<-tol):pairs.append(dict(geometry=f['geometry'],lower_Ns=n,upper_Ns=n+1,lower_residuals=lo,upper_residuals=hi,trials=[x['trial_id']for x in left+right]))
   per.append(dict(input_index=i,accepted_scalar_candidates=len(rows),within_timing=len(ready),within_amplitude=sum(x['within_amplitude']for x in rows),jointly_within_original_tolerances=sum(x['within_timing']and x['within_amplitude']for x in rows),candidate_lengths=sorted({x['parameters']['length']for x in rows}),candidate_Ns=sorted({x['parameters']['synapses']for x in rows}),best_absolute_timing_residual_seconds=min((max(abs(x['timing_low']),abs(x['timing_high']))for x in rows),default=None),best_absolute_amplitude_residual_at_timing_ready=min((abs(x['amplitude_residual'])for x in ready),default=None),measured_adjacent_count_sign_brackets=pairs,scalar_points=[{k:x[k]for k in ['trial_id','parameters','amplitude_residual','timing_low','timing_high','within_timing','within_amplitude','model_epoch','model_revision','measurement_purpose']}for x in rows]))
  event=s['terminal_event'];result=dict(source_job=name,source_summary=record,model_revision=s['actual_model_revision'],actual_parameters=s['parameters'],accepted_parameters=h['accepted_parameters'],outcome=s['outcome'],reason=s['reason'],search=search,per_input=per,reference_input_index=3,reference_not_relabelled_as_learned=True,terminal_event=None if event is None else {k:event[k]for k in ['actual_model_epoch','search_terminal_epoch','actual_parameters','search_terminal_parameters','rollback_attempted','rollback_succeeded','fresh_all_input_verification']},new_model_calls=0,eligible_bracket_statistics_are_not_proof_of_policy_activation=True,scientific_verdict=None);assert file_record(p)==record;write(O/(name+'.json'),result);results.append(result);del s,h,points;gc.collect()
 assert not errors and _source_snapshot(A,q['actor_commit'])==before;write(O/'result.json',dict(kind='timelearner_measured_Ns_search_residual_inventory',schema_version=1,cases=results,complete_case_set=q['source_jobs'],source_unchanged=True,new_model_calls=0,summary_digest_verified=True,original_classifications_unchanged=True,scope='historical valid scalar candidates at their original model revisions; not fresh all-input verification',scientific_verdict=None));write(O/'terminal.json',dict(execution='completed',cases=6,result=file_record(O/'result.json'),new_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),source_retained=True,new_model_calls=0));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Closed measured search residual inventory; source observations and original verdicts unchanged.')
''';ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=dict(kind='timelearner_matched_Ns_search_diagnostics',schema_version=1,job_id=j,unit='timelearner-'+j,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),actor='/home/user/Nmsdk-experiments/operators/generated-catalogue-capture-20261130',actor_commit='7776d4a8a2e58e99725c81d5bd14d1cb97775cd3',source_jobs=['stock'+prefix+'-ns-'+topology+'-m40-20261130'for prefix in ['gen','psi25','psi10']for topology in ['classic','branch']],new_model_calls=0);(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(control_dispatch('4','/home/user/Nmsdk-experiments',j,D,memory=4*1024**3,wall=3600))
