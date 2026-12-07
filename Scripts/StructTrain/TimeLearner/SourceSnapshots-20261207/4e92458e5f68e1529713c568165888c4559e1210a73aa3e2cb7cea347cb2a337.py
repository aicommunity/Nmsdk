from pathlib import Path,PureWindowsPath
import ast,os,sys,json,hashlib,subprocess
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,pack_controls
job='win14-fast3-retained2-reader-20261203';B=PureWindowsPath('C:/Projects/TimeLearnerWorker');C=B/'controls'/job;D=T/(job+'-controls');assert not D.exists();D.mkdir()
origin=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();relative='Scripts/StructTrain/TimeLearner/windows_core_recognition_reader.py';raw=subprocess.check_output(['git','-C',str(R),'show',origin+':'+relative]);ast.parse(raw);(D/'worker.py').write_bytes(raw);tests=subprocess.check_output(['git','-C',str(R),'show',origin+':Scripts/StructTrain/TimeLearner/tests/test_closed_recognition_corpus.py']);ast.parse(tests);(D/'declaration-tests.py').write_bytes(tests)
primary=json.loads((R/'Docs/StructTrain/TimeLearner/RetainedFast3TwoRecognitionPrimary-20261203.json').read_bytes())['actual_archive_readback']['terminal']
q=dict(kind='timelearner_windows_core_recognition_reader',schema_version=2,corpus='retained-fast3-two-frequency2000-v1',expected_primary_members=393,worker_root=str(B),actor=str(B/'source-ps-r6-20261202-r2'),actor_commit='a888128ae2a84f72b89c063202cc3ad7bf1f9744',output_root=str(B/'jobs'/job),job_id=job,worker_sha256=hashlib.sha256(raw).hexdigest(),worker_origin_commit=origin,memory_bytes=8*1024**3,maximum_output_bytes=12*1024**3,minimum_free_bytes=32*1024**3,maximum_wall_seconds=21600,archive_root='//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive',data2_root='//10.245.1.15/E/Nmsdk-StructTrainExpData',archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',catalogue=primary['catalogue_object'],catalogue_relative_path='experiments/2026-12-03/Win8-Fast3-retained2-recognition-full-primary-20261203.json',new_Native_calls=0)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
bootstrap=r'''from pathlib import Path
import sys,json,traceback,importlib.util
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent
log=(C/'bootstrap.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
try:
 q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor'])
 import os,unittest,time
 os.environ['TIMELEARNER_CORE_RECOGNITION_READER']=str(C/'worker.py')
 ts=importlib.util.spec_from_file_location('declared_corpus_tests',C/'declaration-tests.py');test=importlib.util.module_from_spec(ts);ts.loader.exec_module(test)
 result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test))
 from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
 write_json_record(C/'declaration-tests.json',dict(testsRun=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),new_Native_calls=0),output_root=C)
 assert result.testsRun==7 and not result.skipped and result.wasSuccessful()
 spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.closed_core_reader_selected',C/'worker.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 module.run(C/'request.json')
except BaseException as e:
 (C/'bootstrap-failure.json').write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc()),indent=2)+chr(10),'utf8');raise
''';ast.parse(bootstrap);(D/'bootstrap.py').write_text(bootstrap,'utf8')
p=pack_controls(D,'Independently restore393 primary members and rescore6 phases/48 observations without mixing baseline and calibrated states');p.update(base=str(B),job=job,actor=q['actor'],python='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe',bootstrap_sha256=hashlib.sha256((D/'bootstrap.py').read_bytes()).hexdigest())
e=dict(kind='timelearner_retained_fast3_independent_reader_predeclaration',schema_version=1,request=q,control_commit=p['commit'],request_sha256=hashlib.sha256((D/'request.json').read_bytes()).hexdigest(),worker_origin_commit=origin,expected_cases=2,expected_phases=6,expected_observations=48,expected_primary_members=393,expected_distinct_state_packages=4,new_Native_calls=0,state='prepared',scientific_verdict=None,whole_plan_complete=False)
(R/'Docs/StructTrain/TimeLearner/RetainedFast3TwoIndependentReader-20261203.json').write_text(json.dumps(e,ensure_ascii=False,indent=2)+'\n','utf8')
s=r'''from pathlib import Path
import ast,base64,hashlib,json,subprocess
p=PAYLOAD;B=Path(p['base']);C=B/'controls'/p['job'];assert not C.exists();C.mkdir();raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['pack_sha256']
for args,data in [(['git','init','-q',str(C)],None),(['git','-C',str(C),'index-pack','--stdin'],raw),(['git','-C',str(C),'checkout','-qb','codex/declared-control',p['commit']],None)]:
 r=subprocess.run(args,input=data,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0,r.stderr[-1500:]
assert hashlib.sha256((C/'bootstrap.py').read_bytes()).hexdigest()==p['bootstrap_sha256']
for name in ['worker.py','bootstrap.py','declaration-tests.py']:ast.parse((C/name).read_text('utf8'))
task=dict(kind='timelearner_hidden_python_task',schema_version=1,task_name='TimeLearner-'+p['job'],python_executable=p['python'],worker_script=str(C/'bootstrap.py'),worker_sha256=p['bootstrap_sha256'],working_directory=str(B),controller_user='User',maximum_wall_seconds=21600)
(C/'hidden-task.json').write_text(json.dumps(task,indent=2)+chr(10),'utf8')
r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(Path(p['actor'])/'Scripts/StructTrain/TimeLearner/workers/windows-common/start-hidden-python-task.ps1'),'-RequestPath',str(C/'hidden-task.json')],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=40)
assert r.returncode==0,r.stderr.decode('utf8',errors='replace')[-1800:]
print(json.dumps(dict(control_commit=p['commit'],request_sha256=hashlib.sha256((C/'request.json').read_bytes()).hexdigest(),task=json.loads(r.stdout))))
'''.replace('PAYLOAD',repr(p));ast.parse(s)
launch=remote('fast3-retained2-Win14-independent-reader-dispatch-20261203','14',s,py=p['python']+' -X utf8',timeout=80);e.update(state='dispatched',dispatch=launch);(R/'Docs/StructTrain/TimeLearner/RetainedFast3TwoIndependentReader-20261203.json').write_text(json.dumps(e,ensure_ascii=False,indent=2)+'\n','utf8');(T/'tl-fast3-retained2-Win14-independent-reader-dispatch-20261203.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8');print(json.dumps(launch))
