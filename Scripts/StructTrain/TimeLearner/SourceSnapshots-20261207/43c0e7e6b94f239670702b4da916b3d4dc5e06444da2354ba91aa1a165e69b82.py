from pathlib import Path
import os,subprocess,json,base64
T=Path(os.environ['TEMP'])
W=r'''
from pathlib import Path
import sys,os,json,threading,sqlite3,time
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-6f9663cfbcb8-20261206';D=B/'maintenance/Data4Consolidation-20261206-a1/discovery-a2/payload';O=D.parent/'summary-a1'
os.environ['SQLITE_TMPDIR']=str(O/'tmp')
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.storage_inventory import summarize_completed_discovery
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=reg.reserve('M40-complete-Data4-discovery-sequential-summary-20261206-a1',[dict(path=str(O),access='write'),dict(path=str(D),access='read'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=2*1024**3))
stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 started=time.time();result=summarize_completed_discovery(D);result['summary_elapsed_seconds']=time.time()-started
 write_json_record(O/'summary.json',result,output_root=O)
 c=sqlite3.connect((D/'inventory.sqlite3').as_uri()+'?mode=ro',uri=True)
 raw={}
 raw['top_level_allocations']=c.execute("select substr(path,1,instr(path||'/','/')-1),count(*),sum(size),sum(allocated)from entries NOT INDEXED group by 1 order by sum(allocated)desc").fetchall()
 raw['largest_files']=c.execute("select path,size,allocated,dev,ino,nlink from entries where kind='file'order by size desc limit 100").fetchall()
 raw['duplicate_large_sizes']=c.execute("select size,count(*)from entries where kind='file'and size>=67108864 group by size having count(*)>1 order by size*(count(*)-1)desc limit 100").fetchall()
 raw['source_snapshot_is_interval_not_delete_proof']=True
 c.close();write_json_record(O/'profile.json',raw,output_root=O)
 print(json.dumps({k:v for k,v in result.items()if k!='file_types'}),flush=True)
finally:stop.set();t.join(15);reg.release(lease['token'],note='Full Data4 namespace summarized; historical data files untouched')
'''
compile(W,'worker','exec')
S=r'''
from pathlib import Path
import sys,base64,json
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-6f9663cfbcb8-20261206';O=B/'maintenance/Data4Consolidation-20261206-a1/discovery-a2/summary-a1';O.mkdir();(O/'tmp').mkdir()
code=base64.b64decode(CODE).decode();(O/'worker.py').write_text(code,encoding='utf8')
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.contained_process import start
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
runtime=dict(schema_version=2,source_closure=dict(kind='Data4_completed_metadata_summary',commit='6f9663cfbcb81134be37e6c271a84dfd9915249c'),executable=file_record(Path(sys.executable)),app_ini=file_record(O/'worker.py'),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='sequential-Data4-summary',native_experiments=False))
runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity'])
binding=start(runtime,['-B',str(O/'worker.py')],str(A),O/'contained',memory_bytes=2*1024**3,tasks=32,maximum_wall_seconds=7200)
print(json.dumps(dict(output=str(O),binding=binding)))
'''.replace('CODE',repr(base64.b64encode(W.encode()).decode()))
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=S,capture_output=True,text=True,timeout=60)
(T/'tl-Data4-complete-discovery-summary-launch-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)),encoding='utf8')
print(p.returncode,p.stdout[-1800:],p.stderr[-1400:])
