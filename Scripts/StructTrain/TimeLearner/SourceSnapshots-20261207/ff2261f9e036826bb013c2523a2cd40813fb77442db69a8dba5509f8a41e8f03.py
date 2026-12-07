from pathlib import Path
from copy import deepcopy
import csv,datetime,gc,hashlib,json,math,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
from Scripts.StructTrain.TimeLearner.native_characterization import validate_job
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job
from Scripts.StructTrain.TimeLearner.contained_process import inspect

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def csv_rows(p):
 with p.open(newline='')as f:
  reader=csv.DictReader(f);names=reader.fieldnames;assert names[:2]==['time','stimulus']and len(names)>2 and names[2:]==['soma'+str(i)for i in range(len(names)-2)];rows=[{k:float(v)for k,v in r.items()}for r in reader]
 assert len(rows)==3601 and all(math.isfinite(v)for r in rows for v in r.values());return rows

pred=B/'readbacks/M40-three-GenNs-search-policies-original-Train-archive-20261130-r2';wait_started=time.monotonic()
while True:
 if(pred/'failure.json').exists():raise RuntimeError('exact_archive_predecessor_failed; no native launched')
 if(pred/'terminal.json').exists():
  assert load(pred/'terminal.json')['execution']=='completed';owner=load(pred/'owner.json');p=Path('/proc')/str(owner['pid'])/'stat'
  if not p.exists()or p.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks'])or p.read_text().rsplit(')',1)[1].split()[0]in ['Z','X']:break
 assert time.monotonic()-wait_started<3600 and not(C/'cancel.request').exists();time.sleep(10)

assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists()and shutil.disk_usage(B).free>=17*1024**3;pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(Path(q['sdk']),'read'),(Path(q['runtime']).parent,'read'),(B/'readbacks/stockgen-ns-classic-m40-20261130','read'),(B/'readbacks/stockgen-ns-branch-m40-20261130','read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=1024**3));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);stop=threading.Event();errors=[];begun=time.monotonic()
def guard(state=None):assert not errors and time.monotonic()-begun<14000 and not(C/'cancel.request').exists()and shutil.disk_usage(B).free>=16*1024**3 and _allocated_output_bytes(O)<=1024**3;pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 results=[]
 for topology,group_name in [('branch','000024')]:
  N=B/'readbacks'/('stockgen-ns-'+topology+'-m40-20261130')/'train/native';gp=N/('composite-measurements/group-'+group_name+'.json');gr=file_record(gp);g=load(gp);source_job=load(N/'job.json');parameters=g['candidate_binding']['physical_readback']['parameters'];index=g['logical_request']['input_index'];branch=topology=='branch';owners=[i for i,p in enumerate(parameters)if i==index or branch and p['length']==parameters[index]['length']];ref=g['raw_trials'][0]['primary_ref'];source_csv=N/ref['relative_path'];fr=file_record(source_csv);assert fr['sha256']==ref['sha256']and fr['size']==ref['bytes'];recorded=csv_rows(source_csv);channels=[c for c in recorded[0]if c.startswith('soma')];control_root=B/'readbacks'/('Gen-Ns-fixed-rejected-geometry-burst-mechanism-M40-20261130'if topology=='classic'else'Gen-Ns-fixed-Branch-geometry-burst-mechanism-M40-20261130-r2');control_file=control_root/(topology+'-Ns1')/'native/probe_trial_1.csv';old_result=load(control_root/(topology+'-Ns1-result.json'));assert file_record(control_file)['sha256']==old_result['trace']['sha256'];control=csv_rows(control_file);assert all(a['stimulus']==b['stimulus']for a,b in zip(control,recorded))and max(abs((a['time']-control[0]['time'])-(b['time']-recorded[0]['time']))for a,b in zip(control,recorded))<1e-9 and all(max(abs(a[ch]-b[ch])for a,b in zip(control,recorded))==0 for ch in channels);write(O/(topology+'-source-control-comparison.json'),dict(previous_actual_Ns1_trace=file_record(control_file),source_group=gr,source_csv=fr,maximum_absolute_soma_difference={ch:0. for ch in channels},new_Ns1_probe_not_repeated=True,original_absolute_time_origins_retained=dict(previous_probe=control[0]['time'],source_group=recorded[0]['time']),relative_grid_tolerance_seconds=1e-9));rows=[]
  for count in q['counts']:
   name=topology+'-Ns'+str(count);model=deepcopy(source_job['configuration']['model']);model['inputs']=[dict(attachment=p['length'],resistance=p['resistance'],synapses=(count if i in owners else p['synapses']))for i,p in enumerate(parameters)];model['allocated_cable_lengths']=[max(p['length']for p in parameters)]if branch else[p['length']for p in parameters];assert model['normalization']=='N0';probe=dict(run_id=q['job_id']+'/'+name,trial_id=q['job_id']+'/'+name+'/burst',sample_id='phasea-target',protocol_revision='fixed-source-geometry-Ns-burst-mechanism-v1',input_index=index,duration=1.8,maximum_sample_gap=.0005,minimum_amplitude=1e-6,maximum_samples=3605,record_spikes=False,peak_selection='isolated_window',window=dict(begin=0.,end=1.8));job=dict(kind='timelearner_native_probe_job',schema_version=1,owner_class='NNeuronTimeLearner'+('Branch'if branch else''),implementation_id='fixed-rejected-geometry-Ns-burst-characterization-v1',model=model,profile_archives=[],stimulus_profile=source_job['configuration']['stimulus_profile'],probe=probe,maximum_model_ticks=4000,maximum_wall_seconds=900);job['sha256']=sha(job);validate_job(job);jp=O/(name+'-job.json');write(jp,job);out=O/name;r=run_job('probe',jp,None,Path(q['runtime']),out,1020,process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=4*1024**3,tasks=64,cooperative_capture=True),monitor=guard);closed=inspect(out/'process/contained');assert closed['all_processes_closed']
   if r['execution']!='completed'or r['validity']!='valid':
    stderr=out/'process/stderr.log';message=stderr.read_text('utf8').strip();assert message=='TimeLearner probe job: channel_step_not_certified_strictly_stable'and not(out/'native/execution.json').exists();row=dict(name=name,Ns=count,execution=r['execution'],validity=r['validity'],native_measurement_available=False,original_native_refusal=message,run_manifest=file_record(out/'run-manifest.json'),stderr=file_record(stderr),larger_counts_not_attempted_after_refusal=[n for n in q['counts']if n>count],physical_infeasibility_not_claimed=True,new_Train=False,scientific_verdict=None);write(O/(name+'-refusal.json'),row);rows.append(row);break
   actual=load(out/'native/initial-state.json');assert all(p['length']==parameters[i]['length']and p['resistance']==parameters[i]['resistance']and p['synapses']==(count if i in owners else parameters[i]['synapses'])for i,p in enumerate(actual['parameters']));trace=csv_rows(out/'native/probe_trial_1.csv');assert list(trace[0])==list(recorded[0]);time_equal=max(abs((a['time']-trace[0]['time'])-(b['time']-recorded[0]['time']))for a,b in zip(trace,recorded))<1e-9;input_equal=all(a['stimulus']==b['stimulus']for a,b in zip(trace,recorded));assert time_equal and input_equal
   if count==1:
    deltas={c:max(abs(a[c]-b[c])for a,b in zip(trace,recorded))for c in channels};write(O/(topology+'-source-control-comparison.json'),dict(maximum_absolute_soma_difference=deltas,source_group=gr,source_csv=fr,controls_are_original_Ns1_geometry=True));assert all(v<=1e-10 for v in deltas.values()),'fresh_Ns1_burst_does_not_reproduce_original_rejected_group';control=trace
   assert control is not None;delta={c:max(abs(a[c]-b[c])for a,b in zip(trace,control))for c in channels};row=dict(name=name,Ns=count,physical_bank_owners=owners,actual_parameters=actual['parameters'],model_revision=actual['identity']['sha256'],global_diagnostic_maximum_by_channel={c:max(v[c]for v in trace)for c in channels},maximum_absolute_soma_difference_from_Ns1=delta,trace=file_record(out/'native/probe_trial_1.csv'),native_execution=file_record(out/'native/execution.json'),run_manifest=file_record(out/'run-manifest.json'),source_time_grid_and_full_input_unchanged=True,source_Ns1_control_response_verified=True,assigned_impulse_peak_not_inferred=True,new_Train=False,scientific_verdict=None);write(O/(name+'-result.json'),row);rows.append(row);gc.collect();guard()
  assert file_record(gp)==gr and file_record(source_csv)==fr;results.append(dict(topology=topology,source_group=gr,source_csv=fr,rows=rows,control_and_all_original_sources_unchanged=True))
 assert not errors and _source_snapshot(A,q['actor_commit'])==before;write(O/'result.json',dict(cases=results,interpretation='finite whole-burst physical intervention; not training convergence or recognition',assigned_impulse_peak_not_inferred=True,new_Train=False,scientific_verdict=None));write(O/'terminal.json',dict(execution='completed',completed_topologies=1,previous_source_Ns1_controls_verified=1,new_Ns1_probes=0,result=file_record(O/'result.json'),new_Train=False,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),original_sources_retained=True,no_automatic_native_retry=True,new_Train=False));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Closed finite fixed-geometry Ns physical burst study; no training convergence or classification claim.')
