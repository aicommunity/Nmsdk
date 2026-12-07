from pathlib import Path
import os,subprocess,json,base64
T=Path(os.environ['TEMP'])
W=r'''
from pathlib import Path
import os,sys,json,threading,shutil,_thread,time,traceback
B=Path('/home/user/timelearner-refactor');A=B/'operators/data4-storage-6f9663cfbcb8-20261206';O=B/'maintenance/Data4Consolidation-20261206-a1/legacy-large-recording-a1'
R=Path('/mnt/disk4tb/NmsdkRuntime/TimeLearnerAudit-20261016/branch-w04-480-n0-step1g-t1200/runs/W04_BR480_N0_PSIoff_20261016T145214Z_1363354_3839e416_work')
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.tree_primary_bundle import create
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=reg.reserve('Elder-lossless-legacy-24GB-recording-20261206-a1',[dict(path=str(O),access='write'),dict(path=str(A),access='read'),dict(path=str(R),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=2*1024**3))
stop=threading.Event();errors=[]
def monitor():
 while not stop.wait(2):
  try:
   reg.heartbeat(lease['token'],ttl_seconds=1200)
   size=sum(p.stat().st_size for p in O.rglob('*')if p.is_file())
   if shutil.disk_usage(O).free<4*1024**3 or size>2*1024**3:
    errors.append('declared_disk_or_free_floor');_thread.interrupt_main();return
  except Exception as e:errors.append(repr(e));_thread.interrupt_main();return
t=threading.Thread(target=monitor,daemon=True);t.start()
try:
 assert shutil.disk_usage(O).free>=6*1024**3
 os.nice(10);started=time.time()
 result=create({'case':R},O/'payload',allow_internal_file_aliases=True,maximum_files=250000,maximum_bytes=64*1024**3)
 write_json_record(O/'acceptance.json',dict(kind='legacy_actual_recording_lossless_conversion',source_tree=str(R),result=result,elapsed_seconds=time.time()-started,source_files_deleted=0,all_source_bytes_verified=True,old_scientific_verdict_reclassified=False),output_root=O)
 print(json.dumps(result),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),budget_errors=errors,source_files_deleted=0),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Whole historical recording copied losslessly or failed; no thinning and no source changes')
'''
compile(W,'worker','exec')
S=r'''
from pathlib import Path
import sys,base64,json
B=Path('/home/user/timelearner-refactor');A=B/'operators/data4-storage-6f9663cfbcb8-20261206';O=B/'maintenance/Data4Consolidation-20261206-a1/legacy-large-recording-a1';O.mkdir()
code=base64.b64decode(CODE).decode();(O/'worker.py').write_text(code,encoding='utf8')
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.contained_process import start
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
runtime=dict(schema_version=2,source_closure=dict(kind='legacy_recording_lossless_consolidation',commit='6f9663cfbcb81134be37e6c271a84dfd9915249c'),executable=file_record(Path(sys.executable)),app_ini=file_record(O/'worker.py'),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='historical-recording-archive',native_experiments=False))
runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity'])
binding=start(runtime,['-B',str(O/'worker.py')],str(A),O/'contained',memory_bytes=2*1024**3,tasks=32,maximum_wall_seconds=86400)
print(json.dumps(dict(output=str(O),binding=binding)))
'''.replace('CODE',repr(base64.b64encode(W.encode()).decode()))
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.11','python3 -B -'],input=S,capture_output=True,text=True,timeout=60)
(T/'tl-legacy-large-recording-pack-launch-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)),encoding='utf8')
print(p.returncode,p.stdout[-1800:],p.stderr[-1400:])
