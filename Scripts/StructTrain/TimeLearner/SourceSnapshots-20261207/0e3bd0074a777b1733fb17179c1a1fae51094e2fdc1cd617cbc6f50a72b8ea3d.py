from pathlib import Path
import importlib.util,json,os,subprocess,sys,traceback
c=Path(sys.argv[1]);q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.native_gate import _environment
from Scripts.StructTrain.TimeLearner.windows_process import execute
observer=Path(q['observer']);assert file_record(observer)['sha256']==q['observer_sha256'];name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';s=importlib.util.spec_from_file_location(name,observer);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
 assert subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()==q['source_root']
 assert not live(api,k,load(Path(q['old_control'])/'owner.json')) and all(not live(api,k,load(p))for p in Path(q['output']).rglob('owned-process.json'))
 for n,key in [('audit.py','audit_source'),('original-case/job.json','original_job'),('original-case/specification.json','original_specification')]:
  record=file_record(c/n);assert record['sha256']==q[key]['sha256'] and record['size']==q[key]['size']
 for key in ['execution','package','original_failure','original_audit_result']:assert file_record(Path(q[key]['path']))==q[key]
 runtime=load(c/'analysis-runtime.json')
 with _environment({key:runtime['loader_environment'].get(key)for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  result=execute(runtime,['-B',str(c/'audit.py'),str(c),str(c/'original-case')],c,c/'audit-process',memory_bytes=q['memory_bytes'],maximum_processes=32,maximum_wall_seconds=q['maximum_wall_seconds'],lock_file=c/'audit.lock',cooperative_capture=False)
 write(c/'audit-process-result.json',result)
 for key in ['execution','package','original_failure','original_audit_result']:assert file_record(Path(q[key]['path']))==q[key]
 assert result['execution']=='completed' and result['returncode']==0 and result['all_processes_closed'],'read_only_full_primary_audit_did_not_pass'
 proof=load(c/'original-case/full-primary-audit.json');write(c/'terminal.json',dict(execution='completed',validity='valid',full_primary_audit=file_record(c/'original-case/full-primary-audit.json'),training_outcome=proof['training_outcome'],completed_boundary=proof['completed_boundary'],original_failure_preserved=True,no_native_Train_or_Test=True,all_processes_closed=True,scientific_verdict=None))
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),original_failure_preserved=True,no_native_Train_or_Test=True,scientific_verdict=None));raise
