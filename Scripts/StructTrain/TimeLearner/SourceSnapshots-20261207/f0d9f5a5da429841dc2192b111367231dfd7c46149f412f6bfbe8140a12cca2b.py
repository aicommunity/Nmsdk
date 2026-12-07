from pathlib import Path,PureWindowsPath
import ast,os,sys,json,hashlib,subprocess
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,pack_controls
job='win8-fast3-retained2-recognition-primary-20261203';B=PureWindowsPath('D:/Projects/TimeLearnerWorker');C=B/'controls'/job;D=T/(job+'-controls-r2');assert not D.exists();D.mkdir()
origin=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
for source,target in [('Scripts/StructTrain/TimeLearner/windows_closed_primary_archive.py','worker.py'),('Scripts/StructTrain/TimeLearner/tests/test_windows_closed_primary_archive.py','declaration_tests.py'),('Scripts/StructTrain/TimeLearner/external_archive.py','external_archive_selected.py')]:
 physical=(R/source).read_bytes();data=subprocess.check_output(['git','-C',str(R),'show',origin+':'+source]);assert physical.replace(bytes([13,10]),bytes([10]))==data.replace(bytes([13,10]),bytes([10]));ast.parse(data);(D/target).write_bytes(data)
inv=(T/'tl-fast3-retained2-closed-primary-inventory-20261203.json').read_bytes();(D/'source-inventory.json').write_bytes(inv)
markers=json.loads((T/'tl-core12-source-policy-marker-17-20261203.json').read_bytes())
def record(name):
 b=(D/name).read_bytes();return dict(path=str(C/name),size=len(b),sha256=hashlib.sha256(b).hexdigest())
archive=PureWindowsPath('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');data2=PureWindowsPath('//10.245.1.15/E/Nmsdk-StructTrainExpData')
q=dict(kind='timelearner_windows_closed_primary_archive',schema_version=1,job_id=job,worker_root=str(B),actor=str(B/'source-report-cache-timing-4188fa7749db-20261201'),actor_commit='4188fa7749dbce937ebaa18597cb5c1df4e27d3e',output_root=str(B/'jobs'/job),worker_sha256=record('worker.py')['sha256'],inventory=record('source-inventory.json'),archive_root=str(archive),archive_marker=dict(path=str(archive/'archive.root.json'),**markers['archive_marker']),data2_root=str(data2),data2_marker=dict(path=str(data2/'data.root.json'),**markers['data2_marker']),catalogue_relative_path='experiments/2026-12-03/Win8-Fast3-retained2-recognition-full-primary-20261203.json',memory_bytes=2*1024**3,maximum_output_bytes=1024**3,maximum_archive_bytes=512*1024**2,maximum_source_bytes=4*1024**3,minimum_free_bytes=32*1024**3,minimum_archive_free_bytes=8*1024**3,minimum_data2_free_bytes=32*1024**3,maximum_wall_seconds=7200,archive_policy=record('external_archive_selected.py'))
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
bootstrap=r'''from pathlib import Path
import sys,os,json,importlib.util,unittest,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent
log=(C/'bootstrap.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
try:
 q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor'])
 os.environ['TIMELEARNER_CLOSED_PRIMARY_WORKER']=str(C/'worker.py')
 spec=importlib.util.spec_from_file_location('closed_primary_declaration_tests',C/'declaration_tests.py');test=importlib.util.module_from_spec(spec);spec.loader.exec_module(test)
 begun=time.monotonic();result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test))
 report=dict(testsRun=result.testsRun,skipped=len(result.skipped),errors=len(result.errors),failures=len(result.failures),wall_seconds=time.monotonic()-begun,new_Native_calls=0)
 (C/'declaration-tests.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
 assert report['testsRun']==9 and not any(report[k]for k in ('skipped','errors','failures')),repr(report)
 spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.closed_primary_selected_worker',C/'worker.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 module.run(C/'request.json')
except BaseException as e:
 (C/'bootstrap-failure.json').write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc()),indent=2)+'\n','utf8');raise
'''
ast.parse(bootstrap);(D/'bootstrap.py').write_text(bootstrap,'utf8')
p=pack_controls(D,'Collect two closed retained Fast3 recognition models and six phases; no model execution')
source=json.loads(inv);e=dict(kind='timelearner_retained_fast3_two_recognition_primary_predeclaration',schema_version=1,worker_origin_commit=origin,job_id=job,source_cases=[r['ID']for r in source['source_cases']],source_files=len(source['files']),source_bytes=source['total_source_bytes'],source_roots=len(source['roots']),closed_Native_identities=len(source['owned_processes']),request=q,control_commit=p['commit'],request_sha256=hashlib.sha256((D/'request.json').read_bytes()).hexdigest(),state='prepared',new_Native_calls=0,source_Train_outcomes_preserved=True,full_global_multirole_admission=False,whole_plan_complete=False)
(R/'Docs/StructTrain/TimeLearner/RetainedFast3TwoRecognitionPrimary-20261203.json').write_text(json.dumps(e,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
p.update(base=str(B),job=job,actor=q['actor'],python='C:/Python313/python.exe',bootstrap_sha256=hashlib.sha256((D/'bootstrap.py').read_bytes()).hexdigest())
s=r'''from pathlib import Path
import ast,base64,hashlib,json,subprocess
p=PAYLOAD;B=Path(p['base']);C=B/'controls'/p['job'];assert not C.exists();C.mkdir();raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['pack_sha256']
for args,data in [(['git','init','-q',str(C)],None),(['git','-C',str(C),'index-pack','--stdin'],raw),(['git','-C',str(C),'checkout','-qb','codex/declared-control',p['commit']],None)]:
 r=subprocess.run(args,input=data,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0,r.stderr[-1500:]
assert hashlib.sha256((C/'bootstrap.py').read_bytes()).hexdigest()==p['bootstrap_sha256']
for name in ['worker.py','bootstrap.py','declaration_tests.py','external_archive_selected.py']:ast.parse((C/name).read_text('utf8'))
task=dict(kind='timelearner_hidden_python_task',schema_version=1,task_name='TimeLearner-'+p['job'],python_executable=p['python'],worker_script=str(C/'bootstrap.py'),worker_sha256=p['bootstrap_sha256'],working_directory=str(B),controller_user='User',maximum_wall_seconds=7200)
(C/'hidden-task.json').write_text(json.dumps(task,indent=2)+'\n','utf8')
r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(Path(p['actor'])/'Scripts/StructTrain/TimeLearner/workers/windows-common/start-hidden-python-task.ps1'),'-RequestPath',str(C/'hidden-task.json')],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=40)
assert r.returncode==0,r.stderr.decode('utf8',errors='replace')[-1800:]
print(json.dumps(dict(control_commit=p['commit'],request_sha256=hashlib.sha256((C/'request.json').read_bytes()).hexdigest(),task=json.loads(r.stdout))))
'''.replace('PAYLOAD',repr(p));ast.parse(s)
launch=remote('fast3-retained2-primary-archive-dispatch-20261203','8',s,py=p['python']+' -X utf8',timeout=80);e.update(state='dispatched',dispatch=launch);(R/'Docs/StructTrain/TimeLearner/RetainedFast3TwoRecognitionPrimary-20261203.json').write_text(json.dumps(e,ensure_ascii=False,indent=2)+'\n','utf8');(T/'tl-fast3-retained2-primary-archive-dispatch-20261203.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8');print(json.dumps(launch))
