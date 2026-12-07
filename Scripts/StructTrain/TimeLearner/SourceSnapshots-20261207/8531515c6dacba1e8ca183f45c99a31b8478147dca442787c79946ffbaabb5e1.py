from pathlib import Path
import ast,hashlib,importlib.util,json,os,shutil,subprocess,sys,traceback

def main():
 b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-candidate-cap-tools-win-dp6';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 from Scripts.StructTrain.TimeLearner.native_evidence import load
 observer=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';assert file_record(observer)['sha256']=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476'
 name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';s=importlib.util.spec_from_file_location(name,observer);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m)
 from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
 api,k=_kernel();old=b/'controls/Classic-candidate-cap-pair-dp17';case=b/'controls/classic-n0-length4-cap8-dp17';out=Path(load(case/'specification.json')['output'])
 assert not live(api,k,load(old/'owner.json')) and all(not live(api,k,load(p))for p in out.rglob('owned-process.json'))
 assert load(old/'exception.json')['reason']=='complete_primary_audit_failed'
 assert load(case/'audit-process-result.json')['all_processes_closed'] and 'MemoryError' in load(case/'full-primary-audit-exception.json')['traceback']
 assert not(b/'jobs/classic-n0-length4-cap24-dp17').exists()
 c=b/'controls/cap8-readonly-audit16-dx11';assert not c.exists();c.mkdir();(c/'original-case').mkdir()
 def write(p,v):
  with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
 for n in ['job.json','specification.json']:shutil.copyfile(case/n,c/'original-case'/n)
 shutil.copyfile(old/'audit.py',c/'audit.py');shutil.copyfile(old/'analysis-runtime.json',c/'analysis-runtime.json')
 q=dict(kind='timelearner_readonly_primary_audit_recovery',schema_version=1,source=str(source),source_root='177cc36df02caf33af859852bc7ef4e14fb7ddea',old_control=str(old),old_case=str(case),output=str(out),observer=str(observer),observer_sha256=file_record(observer)['sha256'],original_failure=file_record(case/'full-primary-audit-exception.json'),original_audit_result=file_record(case/'audit-process-result.json'),audit_source=file_record(old/'audit.py'),original_job=file_record(case/'job.json'),original_specification=file_record(case/'specification.json'),execution=file_record(out/'train/native/execution.json'),package=file_record(out/'train/native/train_stopped_state.json'),memory_bytes=16*1024**3,maximum_wall_seconds=7200,no_native_Train_or_Test=True,scientific_verdict=None)
 write(c/'request.json',q)
 worker=r'''from pathlib import Path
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
'''
 ast.parse(worker);(c/'worker.py').write_bytes(worker.encode())
 git=lambda *a:subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(c),*a],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 git('init','-q');git('add','request.json','audit.py','analysis-runtime.json','original-case','worker.py');git('-c','user.name=Codex','-c','user.email=codex@local','commit','-qm','Declare read-only audit recovery with 16 GiB and unchanged native primary');git('bundle','create',str(c/'controls.bundle'),'--all')
 runtime=load(c/'analysis-runtime.json');exe=runtime['executable']['path']
 with(c/'supervisor.stdout').open('wb')as stdout,(c/'supervisor.stderr').open('wb')as stderr:
  p=subprocess.Popen([exe,'-B',str(c/'worker.py'),str(c)],cwd=str(c),stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.DETACHED_PROCESS|subprocess.CREATE_NEW_PROCESS_GROUP,close_fds=True)
 print(json.dumps(dict(dispatched=True,control=str(c),supervisor_pid=p.pid,controls_commit=git('rev-parse','HEAD'),controls_bundle=file_record(c/'controls.bundle'),memory_bytes=q['memory_bytes'],no_native_Train_or_Test=True,original_failure_preserved=True,scientific_verdict=None)))

try:main()
except BaseException as e:print(json.dumps(dict(operation_error=str(e),traceback=traceback.format_exc())))
