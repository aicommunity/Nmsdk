from pathlib import Path
import importlib.util,json,os,sys,traceback
c=Path(sys.argv[1]);q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.prepared_count_training import run
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
observer=Path(q['observer']);assert file_record(observer)['sha256']==q['observer_sha256'];name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';s=importlib.util.spec_from_file_location(name,observer);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
 _source_snapshot(source,q['source_root']);original=Path(q['original_control']);case=Path(q['case']);out=Path(load(case/'specification.json')['output']);assert not out.exists()
 for key in ['cap8_audit_terminal','cap8_full_audit','cap8_full_audit_process','original_conditions','original_declared_cases','original_tests','analysis_runtime','audit_source']:assert file_record(Path(q[key]['path']))==q[key]
 for name,record in q['case_files'].items():assert file_record(case/name)==record
 assert not live(api,k,load(original/'owner.json'));before=load(Path(q['cap8_audit_terminal']['path']));assert before['execution']=='completed'and before['all_processes_closed'];assert load(Path(q['cap8_full_audit_process']['path']))['all_processes_closed']and load(Path(q['cap8_full_audit_process']['path']))['runtime_provenance']=='loaded_files_captured'
 previous=Path(q['cap8_audit_terminal']['path']).parent;assert not live(api,k,load(previous/'owner.json'))and all(not live(api,k,load(p))for p in(previous/'audit-process').rglob('owned-process.json'))
 for n in ['audit.py','analysis-runtime.json']:
  old=q['audit_source'if n=='audit.py'else'analysis_runtime'];assert file_record(c/n)['sha256']==old['sha256']
 write(c/'cap24-starting.json',dict(job_sha256=q['case24_job_sha256'],condition_fingerprint=q['case24_condition_fingerprint'],cap8_full_primary_audit_passed=True,original_case24_declaration_unchanged=True,cap8_not_repeated=True,scientific_verdict=None));run(case)
 assert all(not live(api,k,load(p))for p in out.rglob('owned-process.json'))
 for name,record in q['case_files'].items():assert file_record(case/name)==record
 runtime=load(c/'analysis-runtime.json')
 with _environment({key:runtime['loader_environment'].get(key)for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(runtime,['-B',str(c/'audit.py'),str(c),str(c/'original-case')],c,c/'audit-process',memory_bytes=q['audit_memory_bytes'],maximum_processes=32,maximum_wall_seconds=q['audit_wall_seconds'],lock_file=c/'audit.lock',cooperative_capture=False)
 write(c/'audit-process-result.json',result);assert result['execution']=='completed'and result['returncode']==0 and result['all_processes_closed'],'cap24_complete_primary_audit_failed'
 proof=load(c/'original-case/full-primary-audit.json');write(c/'terminal.json',dict(execution='completed',validity='valid',case24_full_primary_audit=file_record(c/'original-case/full-primary-audit.json'),training_outcome=proof['training_outcome'],completed_boundary=proof['completed_boundary'],original_case24_declaration_unchanged=True,cap8_not_repeated=True,recognition_not_yet_evaluated=True,full_primary_archival_pending=True,scientific_verdict=None))
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),cap8_not_repeated=True,no_automatic_native_restart=True,scientific_verdict=None));raise
