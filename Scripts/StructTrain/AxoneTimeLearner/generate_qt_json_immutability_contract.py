"""Declare shared-JSON copy regressions without executing any model."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[3]

def main():
    cpp='Tests/Integration/Libraries/Test_PulseLib_CandidateWindowDeclarations.cpp'
    ids=['CandidateWindowRuntime2.'+name for name in re.findall(r'TEST\(CandidateWindowRuntime2,\s*(\w+)\)',(ROOT/cpp).read_text(encoding='utf-8'))]
    if len(ids)!=12:raise ValueError('runtime-codec regression inventory changed')
    ids.append('NativeImageRestSnapshot.LegacyNeutralPrivateFeedbackCacheHasCanonicalDefinition')
    paths=[cpp,'Tests/Integration/Libraries/Test_PulseLib_ModelArchive.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/CandidateWindowRuntimePlan.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelArchive.cpp',
        'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py']
    records=[]
    for path in paths:
        raw=(ROOT/path).read_bytes().replace(b'\r\n',b'\n')
        records.append({'workspace_path':path,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()})
    value={'kind':'axone_qt_json_immutability_contract','schema_version':1,'protocol_id':'P6-qt-json-immutability-v1',
        'status':'source_prepared','test_target':'Test_PulseLib_StorageComponents','expected_test_ids':ids,'source_records':records,
        'runtime_codec_regressions':12,'archive_immutability_regressions':1,'model_calculate_expected':False,
        'scope':'Runtime codec roundtrip/bounds/binding checks and exact immutable archive bytes under repeated symmetric and reflexive comparisons.',
        'maximum_wall_seconds':600,'maximum_memory_bytes':2147483648,'native_execution_performed':False,'scientific_result':None}
    target=ROOT/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-qt-json-immutability-v1.json'
    payload=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    if target.exists() and target.read_bytes()!=payload:raise FileExistsError('freeze a new JSON regression version')
    target.write_bytes(payload);print(json.dumps({'native_cases':13,'models_executed':False}))

if __name__=='__main__':main()
