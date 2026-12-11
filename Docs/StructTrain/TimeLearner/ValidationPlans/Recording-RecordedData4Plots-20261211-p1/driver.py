import os,sys,json,hashlib
from pathlib import Path
control=Path(__file__).parent;q=json.loads((control/'request.json').read_bytes());source=Path(q['source']);out=Path(q['output']);assert not out.exists()
sys.path.insert(0,q['helper_source'])
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
import Scripts.StructTrain.TimeLearner.windows_process as backend
for name,sha in q['controls'].items():assert file_record(control/name)['sha256']==sha
before=source_closure(source);assert before['root']['head']==q['source_commit'];out.mkdir();accepted=False
manifest=dict(schema_version=2,windows_source_root=str(source),source_closure=before,executable=file_record(Path(sys.executable)),app_ini=file_record(control/'request.json'),compiler=None,resolved_libraries=[],loaded_process_files=None,windows_backend=file_record(Path(backend.__file__)),build_flags=dict(role='recorded_data4_windows_reanalysis',native_execution=False,windows_backend_sha256=file_record(Path(backend.__file__))['sha256']),loader_environment={k:os.environ.get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')})
manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
try:
 args=['-B',str(control/'stage.py'),q['helper_source'],str(out/'process/owned-process.json'),sys.executable,'-I','-B',str(control/'render.py')]
 result=execute(manifest,args,out,out/'process',memory_bytes=2*1024**3,maximum_processes=32,maximum_wall_seconds=1800,lock_file='C:/nmrec-windows/locks/recorded-reanalysis.lock')
 with (out/'process-result.json').open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2)
 assert result['execution']=='completed' and result['validity']=='valid' and result['all_processes_closed']
 assert source_closure(source)==before
 for name,sha in q['controls'].items():assert file_record(control/name)['sha256']==sha
 accepted=True
finally:
 with (out/'terminal.json').open('x',encoding='utf-8') as stream:json.dump(dict(execution='completed' if accepted else 'failed',native_execution=False,full_R1_R4_acceptance=False,scientific_verdict=None),stream,indent=2)
