"""Declare typed axonal/shared verification checks without executing models or tests."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3]
TESTS=("Tests/Integration/Libraries/Test_PulseLib_AxoneMeasuredVerification.cpp",
       "Tests/Integration/Libraries/Test_PulseLib_FinalVerification.cpp")
SOURCES=(*TESTS,*("Libraries/Nmsdk-PulseLib/Core/TimeLearner/"+name for name in (
    "FinalVerification.h","FinalVerification.cpp","BoundedTraining.cpp","NativeProbe.cpp","ProbeEvidenceJson.cpp","ProbeEvidenceDecode.cpp")))
DESTINATION=ROOT/"Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P2-measured-verification-v1.json"

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--overwrite',action='store_true');args=parser.parse_args()
    ids=[];records=[]
    for source in SOURCES:
        data=(ROOT/source).read_bytes().replace(b'\r\n',b'\n')
        records.append({'workspace_path':source,'canonical_lf_bytes':len(data),'canonical_lf_sha256':hashlib.sha256(data).hexdigest()})
        if source in TESTS:
            ids.extend(a+'.'+b for a,b in re.findall(r'TEST\(\s*(\w+)\s*,\s*(\w+)\s*\)',data.decode('utf-8')))
    if len(ids)!=len(set(ids)) or len([name for name in ids if name.startswith('AxoneMeasuredVerification.')])!=5:
        raise ValueError('measured_verification_inventory_changed')
    document={'kind':'axone_measured_verification_contract','schema_version':1,'protocol_id':'P2-measured-verification-v1',
              'status':'source_prepared','test_target':'Test_PulseLib_StorageComponents','expected_test_ids':ids,'source_records':records,
              'routing':'axone_full_burst','verification_protocol_schema':3,'wave_assignment':'ordered_whole_burst',
              'peak_selection':'assigned_burst_wave','physical_model_executed':False,'training_performed':False,
              'maximum_wall_seconds':1800,'maximum_memory_bytes':2*1024**3,'scientific_result':None,
              'claim_scope':'Reuse of shared measured peaks/references/fresh verification with a separate axonal routing discriminator; source fixtures only. Legacy owner-bound probe and dendritic search explicitly reject this routing.',
              'limitations':['No axonal native sampler, delay/normalizer search, neuron training or classifier is established by these synthetic traces.',
                             'All existing shared final-verification source cases are included as regressions. Native graph integration remains a separate requirement.',
                             'Ordered whole-burst validation deliberately rejects a merged/missing wave; global maxima cannot fill it.']}
    payload=(json.dumps(document,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8')
    if DESTINATION.exists() and DESTINATION.read_bytes()!=payload and not args.overwrite:raise FileExistsError('publish a new version or regenerate unpublished inputs')
    DESTINATION.parent.mkdir(parents=True,exist_ok=True);DESTINATION.write_bytes(payload)
    print(json.dumps({'source_test_cases':len(ids),'axone_source_cases':5,'model_execution_performed':False}))

if __name__=='__main__':main()
