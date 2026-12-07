import sys,os,json,hashlib,ast
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
build=json.loads((T/'tl-legacy-growth-build-check-r2-20261204.json').read_bytes())['terminal.json'];old=json.loads((T/'M40-legacy-growth-routing-old-SDK-build-20261204-r2-controls/request.json').read_bytes())
w=r'''from pathlib import Path
import sys,os,json,time,traceback,threading,shutil,xml.etree.ElementTree as ET
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,S,W=map(Path,[q[k]for k in('base','actor','sdk_source','primary_output')]);O=B/'readbacks'/q['job_id'];assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.dont_write_bytecode=True;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification
from Scripts.StructTrain.TimeLearner.native_test_environment import ARTIFACT_ENVIRONMENT
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.contained_process import inspect
pool=disk=lease=dl=thread=None;stop=threading.Event();errors=[];groups=[];begun=time.monotonic()
def require(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
 require(not errors and time.monotonic()-begun<q['maximum_wall_seconds'] and not(C/'cancel.request').exists(),'legacy_growth_monitor_or_cancel')
 require(shutil.disk_usage(B).free>=8*1024**3 and _allocated_output_bytes(O)<=32*1024**2,'legacy_growth_metadata_limit')
 require(shutil.disk_usage(W).free>=32*1024**3 and _allocated_output_bytes(W)<=q['maximum_primary_bytes'],'legacy_growth_primary_limit')
 if lease:pool.heartbeat(lease['token'],ttl_seconds=1200)
 if dl:disk.heartbeat(dl['token'],ttl_seconds=1200)
try:
 require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'legacy_growth_control_changed')
 P=Path(q['runtime_manifest']['path']);require(file_record(P)==q['runtime_manifest'],'legacy_growth_manifest_changed');runtime=json.loads(P.read_bytes());verify_runtime(runtime)
 require(runtime['additional_fixture_Git']==q['fixture_Git'] and source_closure(S)==runtime['source_closure'],'legacy_growth_runtime_sources')
 before=_source_snapshot(S,q['sdk_root_commit']);actor_before=_source_snapshot(A,q['actor_commit'])
 require(shutil.disk_usage(W).free>=32*1024**3+q['maximum_primary_bytes'],'legacy_growth_disk_admission')
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-cadence-os.sqlite3')
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(S,'read'),(C,'read'),(Path(runtime['executable']['path']).parent,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=5*1024**3,disk_bytes=32*1024**2))
 dl=disk.reserve(q['job_id'],[dict(path=str(W),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_primary_bytes']))
 write('reservations.json',dict(main=lease,primary=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:
    errors.append(repr(e))
    for g in groups:
     p=g/'cancel.request'
     if g.exists()and not p.exists():p.write_text('owned regression monitor: '+repr(e),'utf8')
    return
 thread=threading.Thread(target=watch,daemon=True);thread.start();guard()
 spec=dict(kind='timelearner_native_test_gate',schema_version=6,runtime_manifest=str(P),source_root=str(S),expected_test_ids=q['test_ids'],maximum_wall_seconds=1500,asan_options='',cooperative_runtime_capture=True,process_limits=dict(memory_bytes=4*1024**3,tasks=64),data_inputs=[],artifact_directories={k:'artifact-'+str(i)for i,k in enumerate(sorted(ARTIFACT_ENVIRONMENT))})
 require(supported_specification(spec),'legacy_growth_gate_schema');write_json_record(W/'native-specification.json',spec,output_root=W)
 output=W/'regression';groups.append(output/'process/contained');gate=run_native_gate(W/'native-specification.json',output);write('native-result.json',gate)
 require(inspect(groups[0])['all_processes_closed'] and gate['validity']=='valid' and gate['inventory']['expected']==gate['inventory']['observed']==2,'legacy_growth_gate_incomplete')
 rows=[]
 for mode in ['Ns','Rs']:
  primary=output/'native/legacy-growth-routing'/mode;witnesses=[]
  for p in sorted(primary.glob('routing-*.json'),key=lambda p:int(p.stem.split('-')[-1])):
   v=json.loads(p.read_bytes());require(v['identity']['valid'],'legacy_growth_invalid_model')
   actual={x['target'][2:-6]for x in v['identity']['model']['links'] if x.get('source')=='burst' and '.ExcSynapse' in x['target'] and x['target'].endswith(':Input')}
   require(actual==set(v['actual']) and set(v['extra'])==actual-set(v['expected']) and set(v['missing'])==set(v['expected'])-actual,'legacy_growth_witness_graph_disagrees')
   witnesses.append(dict(record=file_record(p),model_time=v['model_time'],model_revision=v['identity']['sha256'],expected=len(v['expected']),actual=len(actual),extra=v['extra'],missing=v['missing']))
  require(witnesses,'legacy_growth_no_actual_witnesses')
  if q['expect_old_defect']:
   require(any(v['extra'] and not v['missing']for v in witnesses),'legacy_growth_expected_defect_not_observed')
   case=next(c for c in ET.parse(output/'native.xml').getroot().iter('testcase')if c.get('name')=='Classic'+mode)
   failure=case.find('failure');require(failure is not None and 'growth_routing_stale_or_missing_generator_input' in ''.join(failure.itertext()),'legacy_growth_unrelated_assertion_failure')
  else:
   require(all(not v['extra']and not v['missing']for v in witnesses)and (primary/'result.json').is_file(),'legacy_growth_corrected_observation_not_complete')
  rows.append(dict(normalization=mode,witnesses=witnesses))
 require(gate['assertion_status']==('failed'if q['expect_old_defect']else'passed'),'legacy_growth_assertions_disagree')
 require(_source_snapshot(S,q['sdk_root_commit'])==before and _source_snapshot(A,q['actor_commit'])==actor_before,'legacy_growth_sources_changed');guard()
 write('terminal.json',dict(execution='completed',validity='confirmed_old_legacy_growth_defect'if q['expect_old_defect']else'accepted_corrected_legacy_growth_routing',cases=rows,all_processes_closed=True,new_scientific_Train_credit=False,scientific_verdict=None))
except BaseException as e:write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True));raise
finally:
 stop.set()
 if thread:thread.join(timeout=15)
 closure=[]
 for g in groups:
  try:closure.append(dict(path=str(g),state=inspect(g)))
  except BaseException as e:closure.append(dict(path=str(g),error=repr(e)))
 closed=all(v.get('state',{}).get('all_processes_closed')is True for v in closure);write('final-closure.json',dict(groups=closure,all_processes_closed=closed))
 if closed:
  if dl:disk.release(dl['token'],note='Exact regression Native groups closed')
  if lease:pool.release(lease['token'],note='Exact regression Native groups closed; expected old failure not scientific success')
'''
ast.parse(w)
job='M40-legacy-growth-routing-original-reproduction-20261204-r2';D=T/(job+'-controls');assert not D.exists();D.mkdir();(D/'worker.py').write_text(w,'utf8')
q={k:old[k]for k in ['base','actor','actor_commit','sdk_source','sdk_root_commit','fixture_Git']};q.update(kind='timelearner_declared_legacy_growth_routing_regression',schema_version=1,job_id=job,unit='tl-'+job,primary_output='/home/user/TimeLearnerCadenceOutputs/'+job,runtime_manifest=build['runtime_manifest'],test_ids=['TimeLearnerLegacyGrowthRouting.ClassicNs','TimeLearnerLegacyGrowthRouting.ClassicRs'],expect_old_defect=True,maximum_wall_seconds=1800,maximum_primary_bytes=512*1024**2,purpose='Reproduce exact stale former-tip Dataset input defect through ordinary legacy Calculate/growth; valid JUnit failures must match the actual full-graph extra binding witness. This is diagnostic regression, not scientific Train or convergence.',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest())
(D/'request.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n','utf8')
r=control_dispatch('17',q['base'],job,D,memory=8*1024**3,wall=2100);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(dict(job=job,dispatch=r)))
