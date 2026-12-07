from pathlib import Path
import ctypes,json,os,sys,time,traceback
c=Path(sys.argv[1]);declaration=json.loads((c/'declaration.json').read_bytes());controls=Path(declaration['native_controls']);spec=json.loads((controls/'specification.json').read_bytes());output=Path(spec['output']);sys.path.insert(0,spec['python_source']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.native_evidence import require
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
try:
 deadline=time.monotonic()+5400
 while not (output/'process-result.json').exists():
  require(time.monotonic()<deadline,'threshold_audit_queue_deadline')
  (c/'waiting.json').write_text(json.dumps(dict(waiting_for=str(output/'process-result.json'),wall_time=time.time(),native_unchanged=True,scientific_verdict=None))+'\n');time.sleep(20)
 process=json.loads((output/'process-result.json').read_bytes());require(process['execution']=='completed' and process['all_processes_closed'],'threshold_native_not_completed_for_audit')
 while not (output/'terminal.json').exists():
  require(time.monotonic()<deadline,'threshold_audit_terminal_deadline');time.sleep(2)
 require(json.loads((output/'terminal.json').read_bytes())['native_process_completed'],'threshold_native_terminal_incomplete')
 class Memory(ctypes.Structure):
  _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(x,ctypes.c_ulonglong) for x in ('total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','extended')]
 m=Memory();m.length=ctypes.sizeof(m);require(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)) and m.available_physical>=14*1024**3,'threshold_audit_host_memory_admission')
 runtime=json.loads((controls/'runtime.json').read_bytes());require(file_record(c/'audit.py')['sha256']==declaration['auditor_sha256'],'threshold_auditor_changed');runtime.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'declaration.json'),resolved_libraries=[],loaded_process_files=None,build_flags=dict(runtime['build_flags'],role='Independent complete-source prepared diagnostic audit after native whole group closure',auditor_root=declaration['auditor_root'],auditor_git_blob=declaration['auditor_git_blob']));runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);(c/'runtime.json').write_text(json.dumps(runtime,indent=2)+'\n')
 result=execute(runtime,['-B',str(c/'audit.py'),'--controls',str(controls),'--output',str(c/'audit-result.json')],c,c/'process',memory_bytes=12*1024**3,maximum_processes=64,maximum_wall_seconds=7200,lock_file=c/'audit.lock',cooperative_capture=False);(c/'process-result.json').write_text(json.dumps(result,indent=2)+'\n');require(result['execution']=='completed' and result['all_processes_closed'],'threshold_audit_process_incomplete');audit=json.loads((c/'audit-result.json').read_bytes());require(audit['complete_source_history_audited'] and audit['native_evidence']['metrics']['validity']=='valid','threshold_full_audit_invalid');(c/'terminal.json').write_text(json.dumps(dict(audit_completed=True,counts=audit['native_evidence']['metrics']['pooled_counts'],report_family_response_requirement_met=audit['report_family_response_requirement_met'],training_completed=False,independently_heldout_evaluation=False,scientific_verdict=None),indent=2)+'\n')
except BaseException as e:
 (c/'exception.json').write_text(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None),indent=2)+'\n');raise
