from pathlib import Path,PureWindowsPath
import ast,os,sys,json,hashlib,subprocess
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,pack_controls
job='win14-core12-reader-20261203';B=PureWindowsPath('C:/Projects/TimeLearnerWorker');C=B/'controls'/job;D=T/(job+'-controls');assert not D.exists();D.mkdir()
origin=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();relative='Scripts/StructTrain/TimeLearner/windows_core_recognition_reader.py';raw=subprocess.check_output(['git','-C',str(R),'show',origin+':'+relative]);ast.parse(raw);(D/'worker.py').write_bytes(raw)
primary=json.loads((R/'Docs/StructTrain/TimeLearner/Core12RecognitionPrimary-20261203.json').read_bytes())['actual_readback']['terminal']
q=dict(kind='timelearner_windows_core_recognition_reader',schema_version=1,worker_root=str(B),actor=str(B/'source-ps-r6-20261202-r2'),actor_commit='a888128ae2a84f72b89c063202cc3ad7bf1f9744',output_root=str(B/'jobs'/job),job_id=job,worker_sha256=hashlib.sha256(raw).hexdigest(),worker_origin_commit=origin,memory_bytes=8*1024**3,maximum_output_bytes=12*1024**3,minimum_free_bytes=32*1024**3,maximum_wall_seconds=21600,archive_root='//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive',data2_root='//10.245.1.15/E/Nmsdk-StructTrainExpData',archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',catalogue=primary['catalogue_object'],catalogue_relative_path='experiments/2026-12-03/Win8-Core12-recognition-full-primary-20261203.json',new_Native_calls=0)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
bootstrap=r'''from pathlib import Path
import sys,json,traceback,importlib.util
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent
log=(C/'bootstrap.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
try:
 q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor'])
 spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.closed_core_reader_selected',C/'worker.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 module.run(C/'request.json')
except BaseException as e:
 (C/'bootstrap-failure.json').write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc()),indent=2)+chr(10),'utf8');raise
''';ast.parse(bootstrap);(D/'bootstrap.py').write_text(bootstrap,'utf8')
p=pack_controls(D,'Independently restore3380 primary members and rescore24 phases/192 actual observations');p.update(base=str(B),job=job,actor=q['actor'],python='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe',bootstrap_sha256=hashlib.sha256((D/'bootstrap.py').read_bytes()).hexdigest())
e=dict(kind='timelearner_core12_independent_reader_predeclaration',schema_version=1,request=q,control_commit=p['commit'],request_sha256=hashlib.sha256((D/'request.json').read_bytes()).hexdigest(),worker_origin_commit=origin,expected_cases=12,expected_phases=24,expected_observations=192,expected_primary_members=3380,new_Native_calls=0,state='prepared',scientific_verdict=None,whole_plan_complete=False)
(R/'Docs/StructTrain/TimeLearner/Core12IndependentReader-20261203.json').write_text(json.dumps(e,ensure_ascii=False,indent=2)+'\n','utf8')
s=r'''from pathlib import Path
import ast,base64,hashlib,json,subprocess
p=PAYLOAD;B=Path(p['base']);C=B/'controls'/p['job'];assert not C.exists();C.mkdir();raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['pack_sha256']
for args,data in [(['git','init','-q',str(C)],None),(['git','-C',str(C),'index-pack','--stdin'],raw),(['git','-C',str(C),'checkout','-qb','codex/declared-control',p['commit']],None)]:
 r=subprocess.run(args,input=data,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0,r.stderr[-1500:]
assert hashlib.sha256((C/'bootstrap.py').read_bytes()).hexdigest()==p['bootstrap_sha256']
for name in ['worker.py','bootstrap.py']:ast.parse((C/name).read_text('utf8'))
task=dict(kind='timelearner_hidden_python_task',schema_version=1,task_name='TimeLearner-'+p['job'],python_executable=p['python'],worker_script=str(C/'bootstrap.py'),worker_sha256=p['bootstrap_sha256'],working_directory=str(B),controller_user='User',maximum_wall_seconds=21600)
(C/'hidden-task.json').write_text(json.dumps(task,indent=2)+chr(10),'utf8')
r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(Path(p['actor'])/'Scripts/StructTrain/TimeLearner/workers/windows-common/start-hidden-python-task.ps1'),'-RequestPath',str(C/'hidden-task.json')],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=40)
assert r.returncode==0,r.stderr.decode('utf8',errors='replace')[-1800:]
print(json.dumps(dict(control_commit=p['commit'],request_sha256=hashlib.sha256((C/'request.json').read_bytes()).hexdigest(),task=json.loads(r.stdout))))
'''.replace('PAYLOAD',repr(p));ast.parse(s)
launch=remote('core12-Win14-independent-reader-dispatch-20261203','14',s,py=p['python']+' -X utf8',timeout=80);e.update(state='dispatched',dispatch=launch);(R/'Docs/StructTrain/TimeLearner/Core12IndependentReader-20261203.json').write_text(json.dumps(e,ensure_ascii=False,indent=2)+'\n','utf8');(T/'tl-core12-Win14-independent-reader-dispatch-20261203.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8');print(json.dumps(launch))
