from pathlib import Path
import json,os,shutil,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'declaration.json').read_bytes());controls=Path(d['native_controls']);spec=json.loads((controls/'specification.json').read_bytes());output=Path(spec['output']);b=Path(spec['execution_root']);sys.path.insert(0,spec['python_source']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.native_evidence import require
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json,applied_loader_environment
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
registry=lease=None
try:
 deadline=time.monotonic()+5400
 while not (output/'terminal.json').exists():
  require(not (output/'exception.json').exists(),'threshold_native_prepared_worker_failed');require(time.monotonic()<deadline,'threshold_audit_queue_deadline');(c/'waiting.json').write_text(json.dumps(dict(waiting_for=str(output/'terminal.json'),wall_time=time.time(),native_unchanged=True,scientific_verdict=None))+'\n');time.sleep(20)
 process=json.loads((output/'process-result.json').read_bytes());require(process['execution']=='completed' and process['all_processes_closed'] and inspect(output/'process/contained')['all_processes_closed'],'threshold_native_not_closed_for_audit')
 registry=Reservations.open_existing(b/'resource-reservations.sqlite3');require(shutil.disk_usage(b).free>=576*1024**2,'threshold_audit_disk_admission');available=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024;require(available>=16*1024**3+256*1024**2,'threshold_audit_memory_admission');lease=registry.reserve(d['name'],[dict(path=str(p),access=a) for p,a in ((c,'write'),(controls,'read'),(Path(spec['inputs']),'read'),(output,'read'),(Path(spec['sdk_source']),'read'))],ttl_seconds=7500,demands=dict(slots=1,memory_bytes=16*1024**3,disk_bytes=64*1024**2))
 runtime=json.loads((controls/'runtime.json').read_bytes());require(file_record(c/'audit.py')['sha256']==d['auditor_sha256'],'threshold_auditor_changed');runtime.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'declaration.json'),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='Independent complete-source production diagnostic audit after native closure',auditor_root=d['auditor_root'],auditor_git_blob=d['auditor_git_blob']));runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);(c/'runtime.json').write_text(json.dumps(runtime,indent=2)+'\n');last=[0.]
 def monitor(state):
  if time.monotonic()-last[0]>10:registry.heartbeat(lease['token'],ttl_seconds=7500);last[0]=time.monotonic()
  require(shutil.disk_usage(b).free>=512*1024**2,'threshold_audit_disk_floor')
 with applied_loader_environment(runtime):result=execute(runtime,['-B',str(c/'audit.py'),'--controls',str(controls),'--output',str(c/'audit-result.json')],c,c/'process',7200,memory_bytes=16*1024**3,tasks=128,cooperative_capture=False,monitor=monitor)
 (c/'process-result.json').write_text(json.dumps(result,indent=2)+'\n');require(result['execution']=='completed' and result['all_processes_closed'],'threshold_audit_process_incomplete');audit=json.loads((c/'audit-result.json').read_bytes());require(audit['complete_source_history_audited'] and audit['native_evidence']['metrics']['validity']=='valid','threshold_full_audit_invalid');(c/'terminal.json').write_text(json.dumps(dict(audit_completed=True,counts=audit['native_evidence']['metrics']['pooled_counts'],report_family_response_requirement_met=audit['report_family_response_requirement_met'],training_completed=False,independently_heldout_evaluation=False,scientific_verdict=None),indent=2)+'\n')
except BaseException as e:
 (c/'exception.json').write_text(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None),indent=2)+'\n');raise
finally:
 if lease is not None and (not (c/'process/contained/request.json').exists() or inspect(c/'process/contained')['all_processes_closed']):registry.release(lease['token'],note='Complete-source diagnostic audit closed; no training/convergence authority granted')
