from pathlib import Path
import json,os,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
from Scripts.StructTrain.TimeLearner.native_evidence import require
try:
 runtime=json.loads(Path(d['native_runtime']).read_bytes());backend=file_record(Path(d['actor'])/'Scripts/StructTrain/TimeLearner/windows_process.py');runtime.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'specification.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(runtime['build_flags'],role='Complete recognition physical DATA preparation; retain all source fields/history',windows_backend_sha256=backend['sha256'],python_source_root=d['source_root']));runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);(c/'runtime.json').write_text(json.dumps(runtime,indent=2)+'\n');last=[0.]
 def monitor(state):
  if time.monotonic()-last[0]<1:return
  last[0]=time.monotonic();import shutil;require(shutil.disk_usage(c).free>=d['minimum_free_bytes'],'physical_preparation_disk_floor');total=0
  for folder in [Path(d['destination']),Path(d['inputs'])]:
   if folder.exists():
    for p in folder.rglob('*'):
     try:
      if p.is_file():total+=p.stat().st_size
     except FileNotFoundError:pass
  require(total<=d['maximum_new_bytes'],'physical_preparation_output_budget')
 args=['-B',str(Path(d['actor'])/'Scripts/StructTrain/TimeLearner/prepared_physical_export.py'),'--controls',d['source_controls'],'--destination',d['destination'],'--inputs',d['inputs'],'--output',d['output'],'--run-id','actual-windows-branch-recognition-physical-export/a1','--python-source',d['actor']]
 with _environment({k:runtime['loader_environment'].get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):result=execute(runtime,args,c,c/'process',memory_bytes=12*1024**3,maximum_processes=64,maximum_wall_seconds=3600,lock_file=c/'prepare.lock',cooperative_capture=False,monitor=monitor)
 (c/'process-result.json').write_text(json.dumps(result,indent=2)+'\n');require(result['execution']=='completed' and result['all_processes_closed'],'physical_preparation_incomplete');dest=Path(d['destination']);proposal=json.loads((dest/'proposal.json').read_bytes());spec=json.loads((dest/'specification.json').read_bytes());require(proposal['source_history_preserved'] and spec['source_model_revision']==d['source_model_revision'],'physical_preparation_source_changed');(c/'terminal.json').write_text(json.dumps(dict(preparation_completed=True,destination=d['destination'],source_model_revision=d['source_model_revision'],source_package_sha256=spec['source_package_sha256'],source_history_preserved=True,all_processes_closed=True,native_export_started=False,scientific_verdict=None),indent=2)+'\n')
except BaseException as e:
 (c/'exception.json').write_text(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None),indent=2)+'\n');raise
