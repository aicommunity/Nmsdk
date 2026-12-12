import sys,json,struct
from pathlib import Path
source=Path(sys.argv[1]);sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.recording_proofs import ProofSource
from Scripts.StructTrain.TimeLearner.recognition_content_identity import recognition_content_id
fixture=json.loads(Path(sys.argv[2]).read_bytes());root=Path(sys.argv[3]);output=Path(sys.argv[4])
assert fixture['kind']=='technical_session_proof_fixture' and fixture['scientific_verdict'] is None
with ProofSource(root,fixture['container'],fixture['index'],maximum_index_bytes=1048576) as context:
 observation=context.resolve(fixture['packet'],fixture['request_duration'])
 assert len(observation['samples'])==1
 for value in (observation['begin'],observation['pattern_isi'][0],observation['stimulus_times'][0],observation['samples'][0]['time'],observation['samples'][0]['soma'][0]):
  assert struct.pack('<d',value)==struct.pack('<d',-0.)
 assert recognition_content_id(observation,fixture['request_duration'])==fixture['content_reference']['content_id']
 assert observation['valid'] is False
with output.open('x',encoding='utf-8') as stream:
 json.dump(dict(kind='recording_cpp_python_session_proof_roundtrip',schema_version=1,passed=True,testsRun=1,skipped=[],
  samples=1,signed_zero_checked=True,lt_segments_checked=True,content_id=fixture['content_reference']['content_id'],
  scientific_verdict=None,native_physics_executed=False),stream,indent=2)
print('native writer -> explicit Python proof source: verified')
