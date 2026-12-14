"""Freeze a compiled recorder replay against already captured cal16 payloads; no dynamics."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
def main():
    condition=BASE+'/P6/canonical-metadata-replay-v1.json'
    files=[condition,'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp',
        'Tests/Integration/Libraries/CMakeLists.txt','Tests/Integration/Support/AxoneStudyArtifacts.h',
        'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',
        'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalMetadata.py',
        'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py',
        'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15NativeProbeCost.py',
        'Scripts/StructTrain/AxoneTimeLearner/Validate-Server15CanonicalMetadata.ps1',
        'Scripts/StructTrain/AxoneTimeLearner/generate_canonical_metadata_contract.py',
        'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py',
        'Docs/StructTrain/AxoneTimeLearner/CanonicalThresholdBoundary-20261130.ru.md']
    records=[]
    for name in files:
        raw=(ROOT/name).read_bytes().replace(b'\r\n',b'\n');records.append({'workspace_path':name,
            'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()})
    value={'kind':'axone_canonical_metadata_contract','schema_version':1,'protocol_id':'P4-P6-canonical-metadata-replay-v1',
        'status':'declared_before_compiled_recorder_replay','condition_workspace_path':condition,'source_records':records,
        'test_target':'Test_PulseLib_StorageComponents','expected_test_ids':[
            'AxoneCanonicalStudy.ReplaysClosedBoundaryPayloadsWithTheSamplingThresholdWithoutCalculatingModel'],
        'native_model_executed':False,'training_performed':False,'classification_evaluated':False,
        'primary_payloads_replayed':3,'primary_payloads_must_be_byte_equal':True,'known_index_label_corrected':'cal16.threshold',
        'input_native_manifest_sha256':'e12032f69ae1e2f8a599e0691344b63d16ca91bb4ad9fcaee5f4d9850234ee02',
        'maximum_wall_seconds':600,'maximum_memory_bytes':2147483648,'maximum_expected_primary_bytes':67108864,
        'scientific_result':None,'models_executed_by_generator':False}
    path=ROOT/BASE/'protocols/P4-P6-canonical-metadata-replay-v1.json';raw=(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()
    if path.exists() and path.read_bytes().replace(b'\r\n',b'\n')!=raw:raise FileExistsError('freeze a new metadata replay protocol')
    path.write_bytes(raw);print(json.dumps({'compiled_control_cases':1,'new_model_executions':0}))
if __name__=='__main__':main()
