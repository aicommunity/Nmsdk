from pathlib import Path
import os,subprocess,json,concurrent.futures,ast
T=Path(os.environ['TEMP'])
S=r"""
from pathlib import Path
import os,sys,subprocess,json,csv,io,hashlib
host=BOOT_HOST;B=Path(BOOT_BASE);A=B/'operators/data4-storage-a57b4700e581-20261206'
O=B/'maintenance/Data4Consolidation-20261206-a1/windows-result-pack-a1';O.mkdir()
worker=O/'worker.py'
code='''from pathlib import Path
import sys,os,json,subprocess,traceback,time,ctypes,msvcrt
B=Path(WORKER_BASE);A=B/'operators/data4-storage-a57b4700e581-20261206';O=B/'maintenance/Data4Consolidation-20261206-a1/windows-result-pack-a1'
with(O/'controller.log').open('x',encoding='utf8')as log:
 sys.stdout=log;sys.stderr=log
 lock=None
 try:
  sys.path.insert(0,str(A));sys.dont_write_bytecode=True
  from Scripts.StructTrain.TimeLearner.tree_primary_bundle import create
  from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
  k=ctypes.WinDLL('kernel32');k.GetCurrentProcess.restype=ctypes.c_void_p;k.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_uint32]
  priority_changed=bool(k.SetPriorityClass(k.GetCurrentProcess(),0x4000))
  lockpath=B/'locks/worker.lock';lockpath.parent.mkdir(exist_ok=True)
  lock=lockpath.open('a+b');lock.seek(0)
  if lockpath.stat().st_size==0:lock.write(b'0');lock.flush();lock.seek(0)
  msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
  # This is read-only maintenance, never a new native scientific experiment.
  ps="@(Get-CimInstance Win32_Process -Filter \\\"Name LIKE 'NeuroModeler%'\\\"|Select-Object ProcessId,Name,ExecutablePath)|ConvertTo-Json -Compress"
  p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,creationflags=0x08000000)
  assert p.returncode==0,p.stderr.decode(errors='replace')
  assert p.stdout.strip()in(b'',b'[]'),p.stdout.decode(errors='replace')
  tmp=O/'tmp';tmp.mkdir();env={**os.environ,'TEMP':str(tmp),'TMP':str(tmp),'PYTHONDONTWRITEBYTECODE':'1'}
  tests=subprocess.run([sys.executable,'-X','utf8','-B','-m','unittest','Scripts.StructTrain.TimeLearner.tests.test_storage_inventory','Scripts.StructTrain.TimeLearner.tests.test_tree_primary_bundle','-v'],cwd=A,env=env,capture_output=True,creationflags=0x08000000)
  (O/'tests.txt').write_bytes(tests.stdout+tests.stderr)
  assert tests.returncode==0 and b'Ran 5 tests'in tests.stderr and b'skipped=1'in tests.stderr,(tests.stdout+tests.stderr).decode(errors='replace')
  cases=[];loose=[];deferred=[]
  jobs=B/'jobs'
  if jobs.is_dir():
   for d in sorted(jobs.iterdir()):
    if d.is_dir()and not d.is_symlink():cases.append(dict(name='job-'+d.name,roots={'job':str(d)}))
    else:loose.append(str(d))
  for name in ['controls','readbacks']:
   d=B/name
   if d.is_dir():cases.append(dict(name=name,roots={name:str(d)}))
  runtimes={d.name:str(d)for d in sorted(B.iterdir())if d.is_dir()and d.name.startswith(('runtime-','pkg-'))and'axone'not in d.name.lower()and'arbor'not in d.name.lower()}
  if runtimes:cases.append(dict(name='frozen-runtimes',roots=runtimes))
  for d in B.iterdir():
   if d.is_dir()and d.name not in ['jobs','controls','readbacks','maintenance']and d.name not in runtimes:deferred.append(str(d))
  write_json_record(O/'plan.json',dict(kind='Windows_result_tree_consolidation_plan',cases=cases,loose_job_root_files=loose,deferred_source_build_and_other_directories=deferred,source_files_to_delete=0,below_normal_priority=priority_changed),output_root=O)
  done=[];unresolved=[]
  for i,case in enumerate(cases):
   part=O/('case-'+str(i));part.mkdir()
   try:
    result=create(case['roots'],part/'payload',maximum_files=250000,maximum_bytes=256*1024**3)
    done.append(dict(case=case['name'],output=str(part/'payload'),result=result))
   except ValueError as e:
    if 'explicit_migration'in str(e)or str(e)=='tree_bundle_empty_sources':
     unresolved.append(dict(case=case['name'],reason=str(e),source_roots=case['roots']));write_json_record(part/'deferred.json',unresolved[-1],output_root=part)
    else:raise
   progress=dict(kind='Windows_result_tree_consolidation_progress',cases_completed=len(done),cases_deferred=len(unresolved),cases_total=len(cases),source_bytes=sum(r['result']['source_expanded_bytes']for r in done),compressed_bytes=sum(r['result']['verification']['archive_bytes']for r in done),source_files_deleted=0,Data4_published=False)
   p=O/'progress.pending';p.write_text(json.dumps(progress));p.replace(O/'progress.json')
  write_json_record(O/'result.json',dict(kind='Windows_result_tree_consolidation_preparation',completed=done,deferred=unresolved,loose_job_root_files=loose,source_files_deleted=0,Data4_published=False,scientific_verdict=None),output_root=O)
 except BaseException as e:
  traceback.print_exc();log.flush()
  try:write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),source_files_deleted=0),output_root=O)
  except Exception:traceback.print_exc()
  raise
 finally:
  if lock is not None:
   try:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
   finally:lock.close()
'''.replace('WORKER_BASE',repr(str(B)))
compile(code,str(worker),'exec');worker.write_text(code,encoding='utf8')
sid=list(csv.reader(io.StringIO(subprocess.check_output(['whoami','/user','/fo','csv','/nh']).decode(errors='replace'))))[0][-1]
request=dict(kind='timelearner_hidden_python_task',schema_version=1,task_name='TimeLearner-Data4ClosedResultsPack-'+host+'-20261206-a1',maximum_wall_seconds=86400,python_executable=sys.executable,worker_script=str(worker),working_directory=str(A),worker_sha256=hashlib.sha256(worker.read_bytes()).hexdigest(),controller_user=sid)
rp=O/'task-request.json';rp.write_text(json.dumps(request),encoding='utf8')
q=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(A/'Scripts/StructTrain/TimeLearner/workers/windows-common/start-hidden-python-task.ps1'),'-RequestPath',str(rp)],capture_output=True,creationflags=0x08000000)
assert q.returncode==0,q.stderr.decode(errors='replace')
(O/'task-start-result.json').write_bytes(q.stdout)
print(json.dumps(dict(output=str(O),task=json.loads(q.stdout))))
"""
def one(h):
 b='D:/Projects/TimeLearnerWorker'if h=='8'else'C:/Projects/TimeLearnerWorker';py='C:/Python313/python.exe'if h=='8'else'C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'
 s=S.replace('host=BOOT_HOST;B=Path(BOOT_BASE);','host='+repr(h)+';B=Path('+repr(b)+');');compile(s,'bootstrap','exec')
 p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.'+h,'"'+py+'" -X utf8 -B -'],input=s,capture_output=True,text=True,timeout=60)
 (T/('tl-Windows-result-consolidation-launch-'+h+'-20261206.json')).write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)),encoding='utf8')
 print(h,p.returncode,p.stdout[-1200:],p.stderr[-1400:],flush=True)
with concurrent.futures.ThreadPoolExecutor(2)as pool:list(pool.map(one,['8','14']))
