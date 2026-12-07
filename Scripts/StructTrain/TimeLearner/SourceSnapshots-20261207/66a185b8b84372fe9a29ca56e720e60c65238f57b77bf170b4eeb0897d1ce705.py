from pathlib import Path
import os,sys,json,datetime
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(T),str(R)]
from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,datetime,shutil,hashlib,msvcrt
B=Path('C:/Projects/TimeLearnerWorker');C=B/'controls/console-parallel-1-2-4-7-win14-20261201';O=B/'jobs'/C.name;A=B/'source-generated-catalogue-20261130';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,task,live
from Scripts.StructTrain.TimeLearner.runtime import file_record
api,k=_kernel();owner=json.loads((C/'owner.json').read_bytes());terminal=json.loads((O/'terminal.json').read_bytes())if(O/'terminal.json').is_file()else None
levels={p.parent.name:json.loads(p.read_bytes())for p in O.glob('parallel-*/terminal.json')}
failures={str(p.relative_to(B)):json.loads(p.read_bytes())for p in [C/'failure.json',C/'startup-failure.json',O/'failure.json']+list(O.glob('*/*/failure.json'))if p.is_file()}
lock=(B/'locks/worker.lock').open('r+b');lock.seek(0);lock_excluded=None
try:
 try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
 except OSError:lock_excluded=True
 else:lock_excluded=False;lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
finally:lock.close()
cases=[]
for p in O.glob('parallel-*/*/terminal.json'):
 v=json.loads(p.read_bytes());cases.append(dict(attempt=str(p.parent.relative_to(O)),terminal=file_record(p),wall_seconds=v['Native_wall_seconds'],Native_peak_bytes=v['observed_Native_peak_bytes'],frozen_model_verified=v['frozen_model_verified']))
memory=api.Memory();import ctypes;memory.length=ctypes.sizeof(memory);api.check(api.memory_status(ctypes.byref(memory)))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),controls_commit=__import__('subprocess').check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True,creationflags=__import__('subprocess').CREATE_NO_WINDOW).strip(),request=file_record(C/'request.json'),worker=file_record(C/'worker.py'),owner=owner,owner_live=live(api,k,owner),task=task('TimeLearner-'+C.name),terminal=terminal,terminal_record=file_record(O/'terminal.json')if terminal else None,levels=levels,failures=failures,closed_cases=cases,global_host_lock_excludes_other_launcher=lock_excluded,output_bytes=sum(p.stat().st_size for p in O.rglob('*')if p.is_file()),available_RAM_bytes=memory.available_physical,disk_free_bytes=shutil.disk_usage(B).free)))
'''
v=remote('Win14-parallel-benchmark-result-20261201','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8',timeout=50)
print(json.dumps({k:v[k]for k in ['UTC','owner_live','terminal','levels','failures','global_host_lock_excludes_other_launcher','output_bytes','available_RAM_bytes','disk_free_bytes']},ensure_ascii=False))
if v['terminal'] is not None and not v['owner_live'] and not v['failures']:
 from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
 dest=R/'Docs/StructTrain/TimeLearner/ParallelConsoleBenchmark-20261201.json'
 print(json.dumps(write_json_record(dest,dict(kind='timelearner_actual_windows_parallel_benchmark',schema_version=1,result=v,not_a_new_scientific_matrix=True),output_root=dest.parent)['file']))
