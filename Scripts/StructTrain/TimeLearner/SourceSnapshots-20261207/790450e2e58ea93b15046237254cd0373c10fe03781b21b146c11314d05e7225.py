from pathlib import Path
import argparse,json,os,shutil,sys,traceback
sys.dont_write_bytecode=True
p=argparse.ArgumentParser();p.add_argument('--controls',required=True);c=Path(p.parse_args().controls).resolve(strict=True);q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir();sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,controller_runtime
from Scripts.StructTrain.TimeLearner.windows_process import execute
def write(name,value):(out/name).write_text(json.dumps(value,indent=2)+'\n',encoding='utf8')
try:
 api,k=_kernel();write('owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
 before=source_closure(Path(q['actor']));write('source-before.json',before)
 assert shutil.disk_usage(q['worker_root']).free>=q['minimum_free_bytes']+q['maximum_output_bytes']
 runtime=controller_runtime(dict(runtime=Path(q['runtime']),request_record=file_record(c/'request.json'),spec=dict(python_root=before['root']['head'])),'sdk-source-projection')
 write('controller-runtime.json',runtime)
 def monitor(state):
  assert shutil.disk_usage(q['worker_root']).free>=q['minimum_free_bytes']
  roots=[out,*[Path(v)for v in q['sources'].values()]];total=0
  for root in roots:
   if root.exists():
    for p in root.rglob('*'):
     try:
      if p.is_file():total+=p.stat().st_size
     except FileNotFoundError:pass
  assert total<=q['maximum_output_bytes']
 result=execute(runtime,['-B','-X','utf8',str(c/'source-worker.py'),str(c)],Path(q['worker_root']),out/'process',memory_bytes=2*1024**3,maximum_processes=64,maximum_wall_seconds=7200,lock_file=Path(q['worker_root'])/'locks/worker.lock',cooperative_capture=False,monitor=monitor)
 write('process-result.json',result)
 assert result['all_processes_closed']and result['execution']=='completed'and result['returncode']==0
 proof=json.loads((out/'source-proof/terminal.json').read_bytes());assert proof['validity']=='exact_Git_source_projections_materialized'
 assert source_closure(Path(q['actor']))==before;write('source-after.json',before)
 write('terminal.json',dict(**proof,all_owned_processes_closed=True,source_namespaces_unchanged=True,auxiliary_python_runtime_provenance=result.get('runtime_provenance'),build_next_step_requires_actual_Release_cache_profile=True))
except BaseException as e:write('failure.json',dict(error=str(e),traceback=traceback.format_exc(),new_Train=False));raise
