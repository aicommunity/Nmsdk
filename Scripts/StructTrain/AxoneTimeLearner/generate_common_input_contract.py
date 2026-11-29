"""Freeze the ten native source-readback conditions; generate source declarations only."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'

def main():
    manifest=json.loads((ROOT/BASE/'P6/common-inputs-v1/manifest.json').read_bytes())
    files=[r['workspace_path'] for r in manifest['files']]
    files += [BASE+'/P6/common-inputs-v1/manifest.json',
        'Tests/Integration/Libraries/Test_PulseLib_AxoneCommonInputCorpus.cpp',
        'Tests/Integration/Libraries/CMakeLists.txt','Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',
        'Scripts/StructTrain/AxoneTimeLearner/generate_common_input_corpus.py',
        'Scripts/StructTrain/AxoneTimeLearner/generate_common_input_contract.py',
        'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CommonInputCorpus.py',
        'Scripts/StructTrain/AxoneTimeLearner/Validate-Server15CommonInputCorpus.ps1',
        'Docs/StructTrain/AxoneTimeLearner/CommonInputCorpusProtocol.ru.md',
        'Libraries/Nmsdk-PulseLib/Core/NDatasetMatrix.cpp','Libraries/Nmsdk-PulseLib/Core/NDatasetBase.cpp',
        'Libraries/Nmsdk-PulseLib/Core/NPulseGenerator.cpp',
        'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py']
    records=[]
    for name in files:
        raw=(ROOT/name).read_bytes().replace(b'\r\n',b'\n');records.append({'workspace_path':name,
            'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()})
    value={'kind':'axone_common_input_corpus_contract','schema_version':1,'protocol_id':'P4-P6-common-inputs-v1',
        'status':'source_prepared','test_target':'Test_PulseLib_StorageComponents','source_records':records,
        'expected_test_ids':[f'P4P6Input/AxoneCommonInputSource.ReadsEveryDeclaredFrontWithResetAndMonotonicClocks/span{span}_{policy}'
            for span in (25,50,100,200,480) for policy in ('rewind','monotonic')],
        'declared_windows':2800,'unique_test_foils':1280,'unique_calibration_foils':80,
        'source_only':True,'training':False,'receiver_present':False,'scientific_result':None,
        'native_execution_performed':False,'maximum_wall_seconds':3600,'maximum_memory_bytes':2147483648,
        'maximum_expected_primary_bytes':1073741824,'actual_source_identity_required':True}
    path=ROOT/BASE/'protocols/P4-P6-common-inputs-v1.json';raw=(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()
    if path.exists() and path.read_bytes().replace(b'\r\n',b'\n')!=raw:raise FileExistsError('freeze a new source contract version')
    path.write_bytes(raw);print(json.dumps({'native_cases':10,'declared_windows':2800,'models_executed':False}))

if __name__=='__main__':main()
