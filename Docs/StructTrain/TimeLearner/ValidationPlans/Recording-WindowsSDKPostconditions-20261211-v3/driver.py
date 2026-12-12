import sys,json,hashlib
from pathlib import Path
control=Path(__file__).parent;q=json.loads((control/'request.json').read_bytes());sdk=Path(q['sdk_root']);source=sdk/'source';out=Path(q['output']);assert not out.exists()
sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
import Scripts.StructTrain.TimeLearner.windows_process as backend
for name,sha in q['controls'].items():assert file_record(control/name)['sha256']==sha
build_q=json.loads(Path(q['build_request']).read_bytes())
for stage in ('configure','build'):assert json.loads((sdk/'readback'/(stage+'-result.json')).read_bytes())['all_processes_closed']
out.mkdir();accepted=False
manifest=json.loads((sdk/'readback/build-wrapper-runtime.json').read_bytes());manifest['app_ini']=file_record(control/'request.json');manifest['source_closure']=source_closure(source)
manifest['build_flags']=dict(role='recording_windows_read_only_sdk_postconditions',windows_backend_sha256=file_record(Path(backend.__file__))['sha256'])
manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
try:
 result=execute(manifest,['-B',str(control/'stage.py'),str(source),str(out/'process/owned-process.json'),manifest['executable']['path'],'-B',str(control/'verify.py')],out,out/'process',memory_bytes=1024**3,maximum_processes=q['maximum_processes'],maximum_wall_seconds=900,lock_file='C:/nmrec-windows/locks/sdk-verification.lock')
 with (out/'process-result.json').open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2)
 assert result['execution']=='completed' and result['validity']=='valid' and result['all_processes_closed']
 for name,sha in q['controls'].items():assert file_record(control/name)['sha256']==sha
 accepted=True
finally:
 with (out/'terminal.json').open('x',encoding='utf-8') as stream:json.dump(dict(execution='completed' if accepted else 'failed',full_sdk_built=accepted,testsRun=0,full_R1_R4_acceptance=False,scientific_verdict=None),stream,indent=2)
