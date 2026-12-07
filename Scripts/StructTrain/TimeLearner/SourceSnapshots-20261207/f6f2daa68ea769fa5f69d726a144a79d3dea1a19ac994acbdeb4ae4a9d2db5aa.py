from pathlib import Path
import json,os,shutil,sys,traceback
c=Path(sys.argv[1]);d=json.loads((c/'launch.json').read_bytes());sdk=Path(d['sdk']);b=Path(d['base']);sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.contained_process import inspect,stop
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity
from Scripts.StructTrain.TimeLearner.linux_count_training import launch
def read(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
registry=Reservations.open_existing(b/'resource-reservations.sqlite3');lease=None;admitted=False;errors=[];outer=c/'admission-process/contained';out=Path(d['output'])
try:
 write(c/'owner.json',_identity());assert registry.inspect()['reserved']['slots']==0 and shutil.disk_usage(b).free>24*1024**3
 assert all(file_record(Path(r['path']))==r for r in d['inputs'])
 lease=registry.reserve('classic-measured-count-admission-elder-i2',[dict(path=str(p),access=a)for p,a in ((sdk,'read'),(c,'write'),(out,'write'))],ttl_seconds=11000,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=1024**3))
 write(c/'admission-lease.json',lease)
 runtime=dict(schema_version=2,source_closure=dict(kind='matched_count_initial_admission',root=d['head']),executable=file_record(Path(sys.executable)),app_ini=file_record(c/'launch.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='same_case_initial_graph_and_waveform_admission'))
 runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity'])
 result=execute(runtime,['-B',str(c/'admission-worker.py'),str(c)],sdk,c/'admission-process',10000,memory_bytes=2*1024**3,tasks=128,cooperative_capture=False)
 write(c/'admission-process-result.json',result)
 admitted=result['execution']=='completed' and result['all_processes_closed'] and result['runtime_provenance']=='loaded_files_captured' and read(out/'terminal.json')['validity']=='valid'
except BaseException as e:write(c/'admission-exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None))
finally:
 groups=[]
 for p in [outer]+sorted(out.glob('*/process/contained')):
  if (p/'request.json').exists():
   try:
    assert (p/'owned-unit.json').exists(),'unbound_admission_child_intent'
    s=inspect(p)
    if not s['all_processes_closed']:stop(p,reason='matched_initial_admission_final_cleanup');s=inspect(p)
    assert s['all_processes_closed'];groups.append(dict(directory=str(p),closure=s))
   except BaseException as e:errors.append(str(e))
 if lease and not errors and groups:registry.recover_closed_worker(lease['token'],outer,note='Admission outer and all ten actual native groups closed')
 write(c/'admission-closure.json',dict(groups=groups,errors=errors,science_success_not_inferred=True))
if admitted and not errors:
 assert len(groups)==11 and registry.inspect()['reserved']['slots']==0
 result=launch(c/'request.json');write(c/'training-dispatch.json',result)
else:raise SystemExit(2)
