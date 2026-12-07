from pathlib import Path
import json,os,subprocess,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-physical-DATA-tools-only-bb31';head='4f1f1ffe07114be669e5ef8cc7ba5e2fcfbc6993';name='windows-physical-projection-direct-bb33';control=b/'controls'/name;out=b/'jobs'/name
sys.dont_write_bytecode=True
try:
 assert source.is_dir()and not control.exists()and not out.exists();control.mkdir();out.mkdir()
 def git(*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(source),*args],stderr=subprocess.PIPE,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 assert git('rev-parse','HEAD')==head and not git('status','--porcelain','--ignore-submodules=all')
 for key in ['PYTHONPATH','PYTHONHOME']:os.environ.pop(key,None)
 sys.path.insert(0,str(source))
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import controller_runtime
 from Scripts.StructTrain.TimeLearner.windows_process import execute
 def write(p,v):
  with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
 original=b/'jobs/windows-two-sweep-recognition-at29-baseline-inputs/source/train_stopped_state.json';expected='3926588711da3de8766a60c60b070704b786776eb061ef63416b5f006098806e'
 request=dict(kind='timelearner_physical_projection_existing_runner',schema_version=1,python_source_root=head,source_file=str(original),expected_bytes=671057982,expected_sha256=expected,source_Train_restarted=False,task_registered=False,scientific_verdict=None);write(control/'request.json',request)
 plan=dict(runtime=b/'controls/windows-two-sweep-recognition-at29/baseline/runtime.json',request_record=file_record(control/'request.json'),spec=dict(python_root=head));runtime=controller_runtime(plan,'physical-data-projection');write(out/'runtime.json',runtime)
 args=['-B','-S','-m','Scripts.StructTrain.TimeLearner.physical_data_projection',str(original),str(out/'model-data.json'),'--expected-bytes','671057982','--expected-sha256',expected,'--receipt',str(out/'projection-receipt.json')]
 from Scripts.StructTrain.TimeLearner.native_gate import _environment
 with _environment({key:runtime['loader_environment'].get(key)for key in ['PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']}):
  result=execute(runtime,args,source,out/'process',memory_bytes=12*1024**3,maximum_processes=16,maximum_wall_seconds=3600.,lock_file=b/'locks/worker.lock',cooperative_capture=False)
 write(out/'process-result.json',result)
 if result.get('child_resumed')is False:raise RuntimeError('projection_admission_rejected:'+str(result.get('reason')))
 assert result['execution']=='completed'and result['all_processes_closed'],'projection_not_completed'
 receipt=json.loads((out/'projection-receipt.json').read_bytes());assert receipt['source_unchanged']and receipt['model_revision']=='61db0dff81019d4368e2918d59e05e0badf2b2157f25470c1fec3d8b59244235'
 assert git('rev-parse','HEAD')==head and not git('status','--porcelain','--ignore-submodules=all')
 terminal=dict(execution='completed',physical_DATA1_prepared=True,projection=receipt,source_Train_restarted=False,native_import_verified=False,training_certificate_transferred=False,scientific_verdict=None);write(out/'terminal.json',terminal);print(json.dumps(terminal))
except BaseException as e:
 value=dict(reason=str(e),traceback=traceback.format_exc(),source_Train_restarted=False,task_registered=False,scientific_verdict=None)
 if out.is_dir()and not(out/'exception.json').exists():(out/'exception.json').write_bytes((json.dumps(value,indent=2)+'\n').encode())
 print(json.dumps(value))
