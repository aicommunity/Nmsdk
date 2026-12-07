import sys,os,base64,concurrent.futures
sys.path.insert(0,os.environ['TEMP'])
from tl_data4_ops_20261206 import *
w=(T/'tl_postmigration_code_audit_worker_20261207.py').read_text(encoding='utf-8')
wrapper=r'''
from pathlib import Path
import sys,json,msvcrt,ctypes,os,traceback
B=Path(CFG['base']);O=Path(CFG['output']);A=Path(CFG['actor']);sys.path.insert(0,str(A));sys.dont_write_bytecode=True
log=(O/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=sys.stderr=log
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
lock=(B/'locks/worker.lock').open('a+b');lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
api,k=_kernel();job=api.create_job(None,'Local\\TimeLearner-PostMigrationCode-'+CFG['host']);api.check(job);limits=api.Limits();limits.basic.flags=0x2000|0x200|0x8|0x20;limits.basic.processes=1;limits.basic.priority=0x4000;limits.job_memory=2*1024**3;api.check(api.set_job(job,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(job,k.GetCurrentProcess()));write_json_record(O/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess()),limits=api.limits(job),children_forbidden_by_kernel=True),output_root=O)
try:exec(compile(INNER,str(O/'audit.py'),'exec'),globals())
finally:
 lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1);lock.close();log.flush()
'''
def one(h):
 A=BASE[h]+('/operators/data4-storage-c87b40a877f0-20261206'if h==8 else'/maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206');O=BASE[h]+'/maintenance/PostMigrationClosure-20261207-a1/source-code-audit-a2';cfg=dict(host=str(h),base=BASE[h],actor=A,output=O,archive='//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive',job='PostMigration-source-code-audit-'+str(h)+'-20261207-a2');program='CFG='+repr(cfg)+'\nINNER='+repr(w)+'\n'+wrapper;compile(program,'Windows-task','exec');taskname='TimeLearner-PostMigrationCodeAudit-'+str(h)+'-20261207-a2'
 boot=r'''
from pathlib import Path
import sys,json,base64,subprocess,csv,io,hashlib
A=Path(CFG['actor']);O=Path(CFG['output']);O.mkdir(parents=True,exist_ok=False);raw=base64.b64decode(CFG['program']);(O/'worker.py').write_bytes(raw);compile(raw,str(O/'worker.py'),'exec')
sid=list(csv.reader(io.StringIO(subprocess.check_output(['whoami','/user','/fo','csv','/nh'],creationflags=0x08000000).decode(errors='replace'))))[0][-1]
request=dict(kind='timelearner_hidden_python_task',schema_version=1,task_name=CFG['taskname'],maximum_wall_seconds=7200,python_executable=sys.executable,worker_script=str(O/'worker.py'),working_directory=str(A),worker_sha256=hashlib.sha256(raw).hexdigest(),controller_user=sid);p=O/'task-request.json';p.write_text(json.dumps(request),encoding='utf-8');q=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(A/'Scripts/StructTrain/TimeLearner/workers/windows-common/start-hidden-python-task.ps1'),'-RequestPath',str(p)],capture_output=True,creationflags=0x08000000);assert q.returncode==0,q.stderr.decode(errors='replace');print(json.dumps(dict(output=str(O),request=request,task=json.loads(q.stdout))))
''';b=dict(actor=A,output=O,program=base64.b64encode(program.encode()).decode(),taskname=taskname);x=remote(h,'CFG='+repr(b)+'\n'+boot,timeout=60);save('tl-postmigration-code-audit-'+str(h)+'-hidden-launch-20261207.json',x);return dict(host=h,output=O,task=taskname)
with concurrent.futures.ThreadPoolExecutor(2)as p:
 for x in p.map(one,[8,14]):print(json.dumps(x),flush=True)
