from pathlib import Path
import json,os,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'prepare-declaration.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json,applied_loader_environment
from Scripts.StructTrain.TimeLearner.native_evidence import require
runtime=json.loads((Path(d['old_controls'])/'runtime.json').read_bytes());runtime.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'prepare-declaration.json'),loaded_process_files=None,build_flags=dict(runtime['build_flags'],role='Finite Python complete-source threshold preparation; no native execution or scientific claim',preparer_root=d['preparer_root'],preparer_git_blob=d['preparer_git_blob'],preparer_sha256=d['preparer_sha256']))
runtime['resolved_libraries']=[] if os.name=='nt' else resolved_libraries(Path(sys.executable));runtime['loader_environment']={} if os.name!='nt' else runtime['loader_environment'];runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);(c/'prepare-runtime.json').write_text(json.dumps(runtime,indent=2)+'\n')
arguments=['-B',str(c/'prepare.py'),'--controls',d['old_controls'],'--destination',str(c),'--inputs',d['inputs'],'--output',d['output'],'--run-id',d['run_id']];registry=lease=None
try:
 if os.name=='nt':
  from Scripts.StructTrain.TimeLearner.windows_process import execute
  result=execute(runtime,arguments,c,c/'prepare-process',memory_bytes=16*1024**3,maximum_processes=64,maximum_wall_seconds=1800,lock_file=c/'prepare.lock',cooperative_capture=False)
 else:
  import shutil
  from Scripts.StructTrain.TimeLearner.contained_runner import execute
  from Scripts.StructTrain.TimeLearner.contained_process import inspect
  from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
  b=Path(d['base']);require(shutil.disk_usage(b).free>=3*1024**3,'threshold_preparation_disk_admission');registry=Reservations.open_existing(b/'resource-reservations.sqlite3');lease=registry.reserve(d['job']+'-prepare',[dict(path=str(p),access=a) for p,a in ((c,'write'),(Path(d['inputs']),'write'),(Path(d['old_controls']),'read'),(Path(d['old_inputs']),'read'),(Path(d['baseline']),'read'))],ttl_seconds=2100,demands=dict(slots=1,memory_bytes=16*1024**3,disk_bytes=64*1024**2))
  last=[0.]
  def monitor(state):
   if time.monotonic()-last[0]>10:registry.heartbeat(lease['token'],ttl_seconds=2100);last[0]=time.monotonic()
   require(shutil.disk_usage(b).free>=512*1024**2,'threshold_preparation_disk_floor')
  with applied_loader_environment(runtime):result=execute(runtime,arguments,c,c/'prepare-process',1800,memory_bytes=16*1024**3,tasks=128,cooperative_capture=False,monitor=monitor)
 (c/'prepare-result.json').write_text(json.dumps(result,indent=2)+'\n');require(result['execution']=='completed' and result['all_processes_closed'],'threshold_preparation_process_incomplete')
 proposal=json.loads((c/'proposal.json').read_bytes());require(proposal['source_inventory_unchanged'] and proposal['actual_threshold_confirmation_required'],'threshold_preparation_scope')
 (c/'prepared.json').write_text(json.dumps(dict(prepared=True,job=d['job'],threshold=proposal['threshold'],nonspiking_proxy=proposal['nonspiking_proxy'],original_resolved_job_digest_verified=True,complete_source_history_preserved=True,scientific_verdict=None),indent=2)+'\n')
except BaseException as error:
 (c/'prepare-exception.json').write_text(json.dumps(dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None),indent=2)+'\n');raise
finally:
 if lease is not None and (not (c/'prepare-process/contained/request.json').exists() or inspect(c/'prepare-process/contained')['all_processes_closed']):registry.release(lease['token'],note='Complete-source threshold preparation closed; native candidate not yet launched')
